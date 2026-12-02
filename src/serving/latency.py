"""Browser latency of the deployed redactor (the operational success metric: p95).

Serves an exported model, then times the web app's redactor (``web/src/redactor.js`` + TF.js) in
headless Chromium on a seeded sample of validation prompts, twice:

- **gpu**: Chromium on the machine's GPU (Metal on macOS), a typical laptop/desktop;
- **software**: WebGL on SwiftShader (no GPU), a pessimistic stand-in for a low-end device.

    uv run python -m src.serving.latency --model e2 [--prompts 200]

Writes ``reports/deployment/latency_<model_version>.{json,md}``. Needs Node.js, ``npm ci`` and
``npx playwright install chromium`` in ``web/``.
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import tempfile
import threading
from pathlib import Path

from src.serving.server import ROOT, find_web_model, make_server

TARGET_P95_MS = 500  # proposal: redaction must not noticeably delay sending


def run_bench(url: str, prompts_file: Path, gpu: bool) -> dict:
    cmd = ["node", str(ROOT / "web" / "scripts" / "latency_bench.mjs"), url, str(prompts_file)]
    proc = subprocess.run(
        cmd + (["--gpu"] if gpu else []), capture_output=True, text=True, timeout=1800
    )
    if proc.returncode:
        raise RuntimeError(proc.stdout + proc.stderr)
    return json.loads(proc.stdout.strip().splitlines()[-1])


def render_markdown(result: dict) -> str:
    lines = [
        f"# Browser latency: {result['model_version']}",
        "",
        f"{result['prompts']} validation prompts (median {result['chars_median']} characters), "
        f"timed with the web app's redactor in headless Chromium on {result['machine']}. "
        f"Target: p95 below {TARGET_P95_MS} ms.",
        "",
        "| Setting | Renderer | p50 ms | p95 ms | max ms | Load + warm-up ms | Meets target |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for name, r in result["settings"].items():
        ok = "yes" if r["p95_ms"] <= TARGET_P95_MS else "no"
        lines.append(
            f"| {name} | {r['renderer']} | {r['p50_ms']} | {r['p95_ms']} | {r['max_ms']} "
            f"| {r['load_and_warmup_ms']} | {ok} |"
        )
    lines += [
        "",
        "The rare maximum is TF.js compiling GPU shaders the first time a new batch shape (number",
        "of 512-character windows) appears; p95 excludes it.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    from src.config import load_config, resolve_path
    from src.serving.export_tfjs import validation_texts

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--model", default=None, help="exported model version or prefix")
    parser.add_argument("--prompts", type=int, default=200)
    args = parser.parse_args(argv)
    cfg = load_config()
    model_dir = find_web_model(resolve_path(cfg["artifacts"]["dir"]) / "web_models", args.model)

    with tempfile.TemporaryDirectory() as tmp:
        prompts = Path(tmp) / "prompts.json"
        prompts.write_text(
            json.dumps(validation_texts(cfg, args.prompts, seed=2, include_longest=False))
        )
        srv = make_server(model_dir, Path(tmp) / "telemetry.jsonl", "127.0.0.1", 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_address[1]}"
        try:
            settings = {
                "gpu": run_bench(url, prompts, gpu=True),
                "software": run_bench(url, prompts, gpu=False),
            }
        finally:
            srv.shutdown()
            srv.server_close()

    first = settings["gpu"]
    result = {
        "model_version": first["model_version"],
        "prompts": first["prompts"],
        "chars_median": first["chars_median"],
        "machine": f"{platform.system()} {platform.machine()}",
        "target_p95_ms": TARGET_P95_MS,
        "settings": settings,
    }
    out = resolve_path("reports/deployment")
    out.mkdir(parents=True, exist_ok=True)
    stem = f"latency_{result['model_version']}"
    (out / f"{stem}.json").write_text(json.dumps(result, indent=2))
    (out / f"{stem}.md").write_text(render_markdown(result))
    print(json.dumps({k: (v["p50_ms"], v["p95_ms"]) for k, v in settings.items()}))


if __name__ == "__main__":
    main()
