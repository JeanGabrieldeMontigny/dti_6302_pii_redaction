"""TF.js export: format, weights, unsupported layers, and (with Node.js) parity with Keras."""

import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

from src.data.schema import LABELS
from src.features.vocab import CharVocab
from src.models.keras_tagger import build_model
from src.models.predict import KerasTagger, preprocessing_spec
from src.serving.export_tfjs import (
    MODEL_JSON,
    PARITY_FILE,
    WEIGHTS_FILE,
    UnsupportedLayerError,
    export_model,
    keras_to_tfjs,
)
from tests.web_tools import web_test

ROOT = Path(__file__).resolve().parents[1]
TEXTS = ["Hi, I'm Maria. Email maria@example.com or call 201-555-1001.", "Server 10.0.0.1 🙂"]
SMALL = {
    "cnn_small": {"embed_dim": 8, "filters": 8, "n_layers": 2},
    "dilated_cnn": {"embed_dim": 8, "filters": 8, "dilations": [1, 2]},
    "dilated_birnn": {"embed_dim": 8, "filters": 8, "dilations": [1, 2], "rnn_units": 4},
    "dilated_bilstm": {
        "embed_dim": 8,
        "filters": 8,
        "dilations": [1, 2],
        "rnn_units": 4,
        "rnn_cell": "lstm",
    },
}
ARCHS = list(SMALL)


def _saved_model(tmp_path: Path, arch: str) -> Path:
    vocab = CharVocab.fit(TEXTS)
    build_arch = "dilated_birnn" if arch == "dilated_bilstm" else arch
    model = build_model(build_arch, vocab.size, 1 + 2 * len(LABELS), **SMALL[arch])
    # Untrained outputs are near-uniform, so near-ties would flip between runtimes; scaled-up
    # random weights give decisive predictions, like a trained model's.
    for w in model.weights:
        w.assign(w.numpy() * 4)
    spec = preprocessing_spec(vocab, LABELS, 32, 24, {"threshold": 0.5, "word_snap": False})
    model_dir = tmp_path / f"{arch}-00000000"
    KerasTagger(model, spec, name=arch).save(model_dir)
    (model_dir / "model_card.json").write_text(json.dumps({"model_version": model_dir.name}))
    return model_dir


def test_export_can_deploy_the_decode_sweep_recommendation(tmp_path):
    model_dir = _saved_model(tmp_path, "cnn_small")
    configured = export_model(model_dir, tmp_path / "configured", TEXTS)
    assert json.loads((configured / "preprocessing.json").read_text())["decode"] == {
        "threshold": 0.5,
        "word_snap": False,
    }
    with pytest.raises(RuntimeError, match="decode-sweep"):  # card without a recommendation
        export_model(model_dir, tmp_path / "best", TEXTS, decode="best")

    best = {"threshold": 0.05, "word_snap": True, "detection_recall": 0.98, "char_precision": 0.9}
    card = json.loads((model_dir / "model_card.json").read_text()) | {"decode_sweep_best": best}
    (model_dir / "model_card.json").write_text(json.dumps(card))
    out = export_model(model_dir, tmp_path / "best", TEXTS, decode="best")
    decode = json.loads((out / "preprocessing.json").read_text())["decode"]
    assert decode["threshold"] == 0.05 and decode["word_snap"] is True
    assert decode["source"] == "decode_sweep"
    # the trained model's own settings are untouched
    assert json.loads((model_dir / "preprocessing.json").read_text())["decode"]["threshold"] == 0.5


@pytest.mark.parametrize("arch", ARCHS)
def test_export_writes_a_complete_layers_model(tmp_path, arch):
    model_dir = _saved_model(tmp_path, arch)
    out = export_model(model_dir, tmp_path / "web", TEXTS)

    model_json = json.loads((out / MODEL_JSON).read_text())
    assert model_json["format"] == "layers-model"
    topology = model_json["modelTopology"]["config"]
    assert topology["input_layers"] == [["char_ids", 0, 0]]
    assert topology["output_layers"] == [["tags", 0, 0]]
    # every non-input layer is wired to existing layers
    names = {layer["name"] for layer in topology["layers"]}
    for layer in topology["layers"]:
        for node in layer["inbound_nodes"]:
            assert all(src[0] in names for src in node)

    # weights: manifest sizes add up to the binary, names are unique "layer/weight"
    specs = model_json["weightsManifest"][0]["weights"]
    n_floats = sum(int(np.prod(s["shape"])) for s in specs)
    assert (out / WEIGHTS_FILE).stat().st_size == 4 * n_floats
    assert len({s["name"] for s in specs}) == len(specs)
    assert all("/" in s["name"] for s in specs)

    # inference settings travel with the model, unchanged
    assert (out / "preprocessing.json").read_bytes() == (
        model_dir / "preprocessing.json"
    ).read_bytes()
    fixture = json.loads((out / PARITY_FILE).read_text())
    assert np.asarray(fixture["probs"]).shape[:2] == np.asarray(fixture["ids"]).shape


def test_weights_round_trip_in_manifest_order(tmp_path):
    import keras

    model_dir = _saved_model(tmp_path, "dilated_cnn")
    model = keras.models.load_model(model_dir / "model.keras")
    model_json, blob = keras_to_tfjs(model)
    flat = np.frombuffer(blob, dtype="<f4")
    offset = 0
    expected = {
        f"{layer.name}/{w.name}": w.numpy() for layer in model.layers for w in layer.weights
    }
    for spec in model_json["weightsManifest"][0]["weights"]:
        n = int(np.prod(spec["shape"]))
        np.testing.assert_array_equal(
            flat[offset : offset + n].reshape(spec["shape"]), expected[spec["name"]]
        )
        offset += n
    assert offset == flat.size


def test_gru_with_reset_after_is_rejected():
    """Keras' default GRU (reset_after=True) has no TF.js implementation."""
    import keras
    from keras import layers

    inputs = keras.Input(shape=(None,), dtype="int32", name="char_ids")
    x = layers.Embedding(10, 4, name="embed")(inputs)
    x = layers.Bidirectional(layers.GRU(4, return_sequences=True), name="bigru")(x)
    model = keras.Model(inputs, layers.Dense(3, activation="softmax", name="tags")(x))
    with pytest.raises(UnsupportedLayerError, match="reset_after"):
        keras_to_tfjs(model)


def test_unsupported_layer_is_rejected():
    import keras
    from keras import layers

    inputs = keras.Input(shape=(None,), dtype="int32", name="char_ids")
    x = layers.Embedding(10, 4, name="embed")(inputs)
    x = layers.Attention(name="attn")([x, x])
    model = keras.Model(inputs, layers.Dense(3, activation="softmax", name="tags")(x))
    with pytest.raises(UnsupportedLayerError, match="attn"):
        keras_to_tfjs(model)


needs_node = web_test()


def _node(script: str, out: Path) -> dict:
    proc = subprocess.run(
        ["node", str(ROOT / "web" / "scripts" / script), str(out)],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


@needs_node
@pytest.mark.parametrize("arch", ARCHS)
def test_tfjs_reproduces_keras_probabilities(tmp_path, arch):
    """Training-serving parity: the browser runtime gives the same per-character probabilities."""
    out = export_model(_saved_model(tmp_path, arch), tmp_path / "web", TEXTS)
    result = _node("parity.mjs", out)
    assert result["pass"] and result["argmax_mismatches"] == 0


@needs_node
@pytest.mark.parametrize("arch", ["cnn_small", "dilated_birnn"])
def test_browser_redactor_matches_python(tmp_path, arch):
    """End-to-end parity: web/src/redactor.js (what the web app runs) returns the same spans and
    redacted text as src/serving/redactor.py, including multi-window and non-BMP inputs."""
    texts = [
        *TEXTS,
        "Patient:\u00a0José 👩🏽\u200d⚕️ 1987-04-12\ufeff tel 555-0199\x1c 𝔘𝔫𝔦 " * 3,  # > 1 window
        "short",
    ]
    out = export_model(_saved_model(tmp_path, arch), tmp_path / "web", TEXTS, texts)
    fixture = json.loads((out / PARITY_FILE).read_text())
    assert len(fixture["e2e"]) == len(texts)
    assert any(case["spans"] for case in fixture["e2e"])  # the comparison is not vacuous
    result = _node("e2e_parity.mjs", out)
    assert result["pass"] and result["identical"] == len(texts)
