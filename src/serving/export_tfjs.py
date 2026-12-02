"""Export a trained Keras tagger to the TensorFlow.js *layers* format, for in-browser inference.

Why not the official ``tensorflowjs`` converter: its Python package cannot be installed next to
TensorFlow 2.21 (its TensorFlow Decision Forests dependency needs an incompatible protobuf), and
it targets Keras 2 models. Our taggers use six layer types that TF.js implements natively, so the
exporter writes the format directly:

- ``model.json``: ``format: layers-model``, the graph as a Keras-2-style functional config (what
  ``tf.loadLayersModel`` reads), and a weights manifest.
- ``group1-shard1of1.bin``: every weight as little-endian float32, in manifest order.
- ``preprocessing.json`` and ``model_card.json``: the browser encodes text, windows it and
  decodes spans with exactly the settings training used. With ``--decode best``, the decoding
  settings are the decode sweep's recommendation from the model card (the deployed operating
  point), recorded with ``source: decode_sweep``. The parity fixtures and the monitoring
  reference use the same settings.

An unsupported layer raises ``UnsupportedLayerError``: a new architecture (e.g. a recurrent one)
must add its mapping here and pass the parity check before it can be deployed.

    uv run python -m src.serving.export_tfjs --model e2 [--decode best] [--out artifacts/web_models]
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np

from src.models.predict import MODEL_FILE, PREPROCESSING_FILE

WEIGHTS_FILE = "group1-shard1of1.bin"
MODEL_JSON = "model.json"
CARD_FILE = "model_card.json"
PARITY_FILE = "parity_fixture.json"

# Keras 3 config keys kept per layer class (TF.js reads the Keras 2 names, snake_case).
_LAYER_KEYS = {
    "Embedding": ("input_dim", "output_dim", "mask_zero"),
    "Conv1D": (
        "filters",
        "kernel_size",
        "strides",
        "padding",
        "dilation_rate",
        "activation",
        "use_bias",
        "data_format",
    ),
    "Dropout": ("rate",),
    "LayerNormalization": ("axis", "epsilon", "center", "scale"),
    "Add": (),
    "Dense": ("units", "activation", "use_bias"),
    # Recurrent layers, only inside Bidirectional or as-is. Activations are always written out:
    # TF.js' default recurrent activation (hard sigmoid) differs from Keras' (sigmoid).
    "GRU": (
        "units",
        "activation",
        "recurrent_activation",
        "use_bias",
        "return_sequences",
        "go_backwards",
        "reset_after",
    ),
    "LSTM": (
        "units",
        "activation",
        "recurrent_activation",
        "use_bias",
        "return_sequences",
        "go_backwards",
        "unit_forget_bias",
    ),
    "Bidirectional": ("merge_mode",),
}
SUPPORTED_LAYERS = ("InputLayer", *_LAYER_KEYS)


class UnsupportedLayerError(ValueError):
    pass


def _inbound(node_args) -> list[list]:
    """Keras 3 node arguments -> Keras 2 inbound list ``[[layer, node, tensor, {}], ...]``."""
    found: list[list] = []

    def walk(x):
        if isinstance(x, dict) and x.get("class_name") == "__keras_tensor__":
            layer, node, tensor = x["config"]["keras_history"]
            found.append([layer, node, tensor, {}])
        elif isinstance(x, list | tuple):
            for item in x:
                walk(item)

    walk(node_args)
    return found


def _layer_config(layer: dict) -> dict:
    cls, src = layer["class_name"], layer["config"]
    if cls == "InputLayer":
        shape = src.get("batch_shape") or src.get("batch_input_shape")
        return {
            "batch_input_shape": list(shape),
            "dtype": src.get("dtype", "float32"),
            "sparse": False,
            "name": src["name"],
        }
    if cls not in _LAYER_KEYS:
        raise UnsupportedLayerError(
            f"layer {layer['name']!r} ({cls}) has no TF.js export mapping; supported: "
            f"{', '.join(SUPPORTED_LAYERS)}"
        )
    if cls == "GRU" and src.get("reset_after", True):
        raise UnsupportedLayerError(
            f"layer {layer['name']!r}: TF.js only supports GRU(reset_after=False)"
        )
    out = {"name": src["name"], "trainable": src.get("trainable", True), "dtype": "float32"}
    for key in _LAYER_KEYS[cls]:
        if key in src:
            value = src[key]
            out[key] = list(value) if isinstance(value, tuple) else value
    if cls == "Dropout":
        out["noise_shape"] = None
        out["seed"] = None
    if cls == "Bidirectional":
        inner = src["layer"]
        if src.get("backward_layer") and src["backward_layer"]["class_name"] != inner["class_name"]:
            raise UnsupportedLayerError(f"layer {layer['name']!r}: custom backward layer")
        # TF.js derives the backward layer from the forward one (go_backwards flipped) and names
        # them forward_<name> / backward_<name> itself, so the inner layer keeps its base name.
        base = inner["config"]["name"].removeprefix("forward_")
        out["layer"] = {
            "class_name": inner["class_name"],
            "config": _layer_config(
                {**inner, "name": base, "config": {**inner["config"], "name": base}}
            ),
        }
    return out


def _weight_names(layer) -> list[str]:
    """TF.js names of ``layer.weights``, in order: ``<layer>/<weight>``, or, inside Bidirectional,
    ``<layer>/forward_<x>/<weight>`` and ``<layer>/backward_<x>/<weight>`` (TF.js' scheme; Keras 3
    paths differ, e.g. an extra ``gru_cell`` level, and depend on how the model was loaded)."""
    if layer.__class__.__name__ != "Bidirectional":
        return [f"{layer.name}/{w.name}" for w in layer.weights]
    base = layer.forward_layer.name.removeprefix("forward_")
    direction = {id(w): "forward" for w in layer.forward_layer.weights}
    direction |= {id(w): "backward" for w in layer.backward_layer.weights}
    return [f"{layer.name}/{direction[id(w)]}_{base}/{w.name}" for w in layer.weights]


def keras_to_tfjs(model) -> tuple[dict, bytes]:
    """Return the ``model.json`` dict and the weight bytes for a functional Keras model."""
    import keras

    cfg = model.get_config()
    layers = []
    for layer in cfg["layers"]:
        inbound = []
        for node in layer.get("inbound_nodes", []):
            inbound.append(_inbound(node["args"] if isinstance(node, dict) else node))
        layers.append(
            {
                "class_name": layer["class_name"],
                "name": layer["name"],
                "config": _layer_config(layer),
                "inbound_nodes": inbound,
            }
        )

    specs, chunks = [], []
    for layer in model.layers:
        for name, w in zip(_weight_names(layer), layer.weights, strict=True):
            value = np.asarray(w.numpy(), dtype="<f4")
            specs.append({"name": name, "shape": list(value.shape), "dtype": "float32"})
            chunks.append(value.tobytes(order="C"))

    model_json = {
        "format": "layers-model",
        "generatedBy": f"keras {keras.__version__}",
        "convertedBy": "pii-redaction src.serving.export_tfjs",
        "modelTopology": {
            "class_name": "Model",
            "config": {
                "name": cfg["name"],
                "layers": layers,
                "input_layers": [cfg["input_layers"]]
                if isinstance(cfg["input_layers"][0], str)
                else cfg["input_layers"],
                "output_layers": [cfg["output_layers"]]
                if isinstance(cfg["output_layers"][0], str)
                else cfg["output_layers"],
            },
            "keras_version": "2.15.0",  # the config dialect TF.js reads, not the training version
            "backend": "tensorflow",
        },
        "weightsManifest": [{"paths": [WEIGHTS_FILE], "weights": specs}],
    }
    return model_json, b"".join(chunks)


def parity_fixture(model, spec: dict, texts: list[str], n_windows: int = 4) -> dict:
    """Inputs and Keras outputs that the JavaScript parity check must reproduce."""
    from src.features.encode import make_windows
    from src.features.vocab import PAD_ID, CharVocab

    vocab = CharVocab.from_dict(spec["vocab"])
    windows = np.concatenate(
        [make_windows(vocab.encode(t), spec["window"], spec["stride"], PAD_ID) for t in texts]
    )[:n_windows]
    probs = np.asarray(model.predict_on_batch(windows))
    return {
        "window": spec["window"],
        "ids": windows.astype(int).tolist(),
        "probs": probs.astype(float).round(6).tolist(),
    }


def e2e_fixture(model, spec: dict, model_version: str, texts: list[str]) -> list[dict]:
    """What the Python reference redactor returns for ``texts``: the JavaScript redactor
    (``web/src/redactor.js``) must return the same spans and redacted text."""
    from src.models.predict import KerasTagger
    from src.monitoring.profile import redaction_stats
    from src.serving.redactor import Redactor

    tagger = KerasTagger(model, spec)
    redactor = Redactor(tagger, model_version)
    cases = []
    for text in texts:
        out = redactor.redact(text)
        stats = redaction_stats(text, out["spans"], tagger.vocab, tagger.window, tagger.stride)
        cases.append(
            {
                "text": text,
                "spans": out["spans"],
                "redacted_text": out["redacted_text"],
                "stats": stats,  # what the browser's telemetry must report (monitoring parity)
            }
        )
    return cases


def export_model(
    model_dir: Path,
    out_root: Path,
    parity_texts: list[str] | None = None,
    e2e_texts: list[str] | None = None,
    reference_texts: list[str] | None = None,
    decode: str = "configured",
) -> Path:
    """Write the TF.js bundle for ``model_dir`` to ``out_root/<model_version>/``.

    ``parity_texts``: windows for the model-level check (probabilities); ``e2e_texts``: texts for
    the end-to-end check (spans and redacted text), both stored in ``parity_fixture.json``.
    ``decode``: ``configured`` (training config) or ``best`` (the model card's decode-sweep
    recommendation) decoding settings in the bundle.
    """
    import keras

    model = keras.models.load_model(model_dir / MODEL_FILE)
    model_json, weights = keras_to_tfjs(model)
    out = out_root / model_dir.name
    out.mkdir(parents=True, exist_ok=True)
    (out / MODEL_JSON).write_text(json.dumps(model_json))
    (out / WEIGHTS_FILE).write_bytes(weights)
    if (model_dir / CARD_FILE).exists():
        shutil.copy2(model_dir / CARD_FILE, out / CARD_FILE)
    spec = deployed_spec(model_dir, decode)
    if decode == "configured":  # byte-identical to what training wrote
        shutil.copy2(model_dir / PREPROCESSING_FILE, out / PREPROCESSING_FILE)
    else:
        (out / PREPROCESSING_FILE).write_text(json.dumps(spec))
    if parity_texts:
        fixture = parity_fixture(model, spec, parity_texts)
        fixture["e2e"] = e2e_fixture(model, spec, model_dir.name, e2e_texts or parity_texts)
        (out / PARITY_FILE).write_text(json.dumps(fixture, ensure_ascii=False))
    if reference_texts:
        from src.models.predict import KerasTagger
        from src.monitoring.profile import REFERENCE_FILE
        from src.monitoring.simulate import build_reference

        ref = build_reference(KerasTagger(model, spec), reference_texts, model_dir.name)
        (out / REFERENCE_FILE).write_text(json.dumps(ref, indent=1))
    return out


def deployed_spec(model_dir: Path, decode: str = "configured") -> dict:
    """The model's ``preprocessing.json``, with the decode sweep's recommended decoding settings
    when ``decode == "best"``."""
    spec = json.loads((model_dir / PREPROCESSING_FILE).read_text())
    if decode == "configured":
        return spec
    if decode != "best":
        raise ValueError(f"decode must be 'configured' or 'best', not {decode!r}")
    card = json.loads((model_dir / CARD_FILE).read_text())
    best = card.get("decode_sweep_best")
    if not best:
        raise RuntimeError(f"{model_dir.name} has no decode-sweep recommendation; run decode-sweep")
    spec["decode"] = {
        "threshold": float(best["threshold"]),
        "word_snap": bool(best["word_snap"]),
        "source": "decode_sweep",
        "validation": {
            "detection_recall": round(best["detection_recall"], 4),
            "char_precision": round(best["char_precision"], 4),
        },
    }
    return spec


PARITY_TEXTS = [
    "Hi, I'm Joseph Zarecki. Text me at 727-360-0442 or email josephzarecki55@yahoo.com",
    "The user name is daxaben_coder. The password is G9t$fR2mXk5. The VPN server is 12.34.56.78.",
    "Bonjour, je m'appelle Marie Tremblay, NAS 046 454 286, code postal H2X 1Y4. 🙂 Merci!",
    # Unicode edge cases for the JS port: characters outside the BMP (UTF-16 surrogate pairs),
    # no-break space, BOM, and U+001C (whitespace in Python, not in JS regex).
    "Patient:\u00a0José Ålvarez 👩🏽\u200d⚕️ DOB 1987-04-12\ufeff, tel. +1 (514) 555-0199"
    "\x1c MRN 88213-B. 𝔘𝔫𝔦",
]
E2E_DOCS = 40  # validation documents added to the end-to-end check by `export-web`


def validation_texts(
    cfg: dict, n: int = E2E_DOCS, seed: int = 0, include_longest: bool = True
) -> list[str]:
    """A seeded sample of validation documents, optionally starting with the 5 longest (most
    windows, for the parity check)."""
    from src.config import resolve_path
    from src.data.io import read_split

    path = resolve_path(cfg["data"]["processed_dir"]) / "validation.parquet"
    if not path.exists():
        return []
    df = read_split(path)
    longest = (
        df.loc[df["text"].str.len().nlargest(5).index, "text"].tolist() if include_longest else []
    )
    sample = df["text"].sample(n=max(n - len(longest), 0), random_state=seed).tolist()
    return longest + sample


def main(argv: list[str] | None = None) -> None:
    from src.config import load_config, resolve_path
    from src.models.predict import find_model_dir

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--model", default=None, help="model version, experiment prefix or path")
    parser.add_argument("--out", default=None, help="output root (default: artifacts/web_models)")
    parser.add_argument(
        "--check", action="store_true", help="then run the TF.js parity check (needs Node.js)"
    )
    parser.add_argument(
        "--decode",
        choices=["configured", "best"],
        default="configured",
        help="decoding settings to deploy: training config or the decode sweep's best",
    )
    args = parser.parse_args(argv)
    cfg = load_config()
    root = resolve_path(cfg["artifacts"]["dir"])
    model_dir = find_model_dir(root / "models", args.model)
    out = export_model(
        model_dir,
        Path(args.out) if args.out else root / "web_models",
        PARITY_TEXTS,
        PARITY_TEXTS + validation_texts(cfg),
        validation_texts(
            cfg, cfg.get("monitoring", {}).get("reference_docs", 1000), include_longest=False
        ),
        decode=args.decode,
    )
    size = (out / WEIGHTS_FILE).stat().st_size
    decoding = json.loads((out / PREPROCESSING_FILE).read_text())["decode"]
    print(
        json.dumps(
            {
                "model_version": model_dir.name,
                "out": str(out),
                "weights_bytes": size,
                "decode": {k: decoding[k] for k in ("threshold", "word_snap")},
            }
        )
    )
    if args.check:
        raise SystemExit(check_parity(out))


def check_parity(out: Path) -> int:
    """Run ``web/scripts/parity.mjs`` on an exported bundle; returns its exit code."""
    import subprocess

    scripts = Path(__file__).resolve().parents[2] / "web" / "scripts"
    if shutil.which("node") is None:
        print("Node.js not found: install Node 20+, then `make web-setup`", flush=True)
        return 2
    for name in ("parity.mjs", "e2e_parity.mjs"):
        code = subprocess.run(["node", str(scripts / name), str(out)]).returncode
        if code:
            return code
    return 0


if __name__ == "__main__":
    main()
