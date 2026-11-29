"""Export a tiny (untrained, deterministic) model bundle, for the Docker smoke test in CI.

    uv run python -m tests.make_tiny_web_model artifacts/web_models

CI has no trained model: this gives the web image something to serve. It checks the
deployment (image, mounts, health, browser, telemetry), not model quality.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from src.serving.export_tfjs import export_model
from tests.test_export_tfjs import TEXTS, _saved_model


def main(out_root: str) -> Path:
    with tempfile.TemporaryDirectory() as tmp:
        out = export_model(_saved_model(Path(tmp), "cnn_small"), Path(out_root), TEXTS)
    print(out)
    return out


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "artifacts/web_models")
