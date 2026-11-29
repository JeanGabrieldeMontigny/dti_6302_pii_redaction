"""Web app server: the redaction page, the exported model, and the telemetry collector.

The model runs in the user's browser (TF.js); this server never sees a prompt. It serves:

- ``/``                  the web app (``web/index.html``, ``web/src/``)
- ``/vendor/tfjs/``      TensorFlow.js from ``web/node_modules`` (``make web-setup``)
- ``/model/``            the deployed model bundle (``make export-web``): ``model.json``,
                         weights, ``preprocessing.json``, ``model_card.json``
- ``GET /api/health``    ``{"status": "ok", "model_version": ...}``
- ``POST /api/telemetry`` privacy-safe statistics per redaction, validated against a closed schema
                         (``src/monitoring/telemetry.py``) and appended to a JSON Lines file

    uv run python -m src.serving.server --model e2 [--port 8000]
"""

from __future__ import annotations

import argparse
import json
import logging
import mimetypes
import os
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from src.monitoring.telemetry import MAX_EVENT_BYTES, TelemetryError, TelemetryStore, parse_event

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "web"
TFJS_DIR = WEB_DIR / "node_modules" / "@tensorflow" / "tfjs" / "dist"
MODEL_FILES = {"model.json", "group1-shard1of1.bin", "preprocessing.json", "model_card.json"}
STATIC_TOP = {"index.html", "app.css"}
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")


class App:
    def __init__(self, model_dir: Path, telemetry: TelemetryStore, tfjs_dir: Path = TFJS_DIR):
        self.model_dir = model_dir
        self.telemetry = telemetry
        self.tfjs_dir = tfjs_dir
        card = model_dir / "model_card.json"
        self.model_version = (
            json.loads(card.read_text())["model_version"] if card.exists() else model_dir.name
        )

    def resolve(self, url_path: str) -> Path | None:
        """Map a GET path to a file, or None. Only known directories, no traversal."""
        path = url_path.split("?", 1)[0]
        if path in ("/", ""):
            return WEB_DIR / "index.html"
        parts = [p for p in path.split("/") if p]
        if any(p in ("..", ".") or p.startswith(".") for p in parts):
            return None
        if len(parts) == 1 and parts[0] in STATIC_TOP:
            return WEB_DIR / parts[0]
        if parts[0] == "src" and len(parts) == 2 and parts[1].endswith(".js"):
            return WEB_DIR / "src" / parts[1]
        if parts[0] == "model" and len(parts) == 2 and parts[1] in MODEL_FILES:
            return self.model_dir / parts[1]
        if parts[:2] == ["vendor", "tfjs"] and len(parts) == 3:
            return self.tfjs_dir / parts[2]
        return None


class Handler(BaseHTTPRequestHandler):
    server_version = "pii-redaction"

    def __init__(self, *args, app: App, **kwargs):
        self.app = app
        super().__init__(*args, **kwargs)

    def log_message(self, fmt, *args):  # route through logging, never log request bodies
        log.info("%s %s", self.address_string(), fmt % args)

    def _send(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: HTTPStatus, payload: dict) -> None:
        self._send(status, json.dumps(payload).encode(), "application/json")

    def do_GET(self):  # noqa: N802 (http.server API)
        if self.path.split("?", 1)[0] == "/api/health":
            return self._json(
                HTTPStatus.OK, {"status": "ok", "model_version": self.app.model_version}
            )
        file = self.app.resolve(self.path)
        if file is None or not file.is_file():
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        ctype = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        self._send(HTTPStatus.OK, file.read_bytes(), ctype)

    def do_POST(self):  # noqa: N802
        if self.path != "/api/telemetry":
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        if "application/json" not in self.headers.get("Content-Type", ""):
            return self._json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "expected JSON"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if not 0 < length <= MAX_EVENT_BYTES:
            return self._json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "bad length"})
        try:
            event = parse_event(self.rfile.read(length))
        except TelemetryError as exc:
            # The rejected body is not logged: it could contain whatever a buggy client sent.
            log.warning("telemetry rejected: %s", exc)
            return self._json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": str(exc)})
        self.app.telemetry.append(event)
        self._json(HTTPStatus.ACCEPTED, {"status": "accepted"})


def make_server(
    model_dir: Path, telemetry_path: Path, host: str, port: int, tfjs_dir: Path = TFJS_DIR
) -> ThreadingHTTPServer:
    for name in ("model.json", "preprocessing.json"):
        if not (model_dir / name).exists():
            raise FileNotFoundError(f"{model_dir / name} missing: run `make export-web` first")
    if not tfjs_dir.exists():
        raise FileNotFoundError(f"{tfjs_dir} missing: run `make web-setup` first")
    app = App(model_dir, TelemetryStore(telemetry_path), tfjs_dir)
    return ThreadingHTTPServer((host, port), partial(Handler, app=app))


def find_web_model(root: Path, ref: str | None) -> Path:
    """An exported bundle in ``root`` (``artifacts/web_models``): version, prefix or newest."""
    if ref and (Path(ref) / "model.json").exists():
        return Path(ref)
    candidates = [d for d in root.glob("*") if (d / "model.json").exists()]
    if ref:
        candidates = [d for d in candidates if d.name.startswith(ref)]
    if not candidates:
        what = f"matching {ref!r}" if ref else "at all"
        raise FileNotFoundError(f"no exported model {what} in {root}; run `make export-web`")
    return max(candidates, key=lambda d: (d / "model.json").stat().st_mtime)


def main(argv: list[str] | None = None) -> None:
    """Paths default to the project config; the Docker image passes them explicitly (and env
    vars ``PII_WEB_MODELS``, ``PII_TELEMETRY``, ``PII_MODEL``), so it needs no third-party
    Python packages: the server and the telemetry schema use only the standard library."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--model", default=os.environ.get("PII_MODEL"), help="exported model version or prefix"
    )
    parser.add_argument("--host", default=os.environ.get("PII_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PII_PORT", "8000")))
    parser.add_argument(
        "--models-root",
        default=os.environ.get("PII_WEB_MODELS"),
        help="folder of exported bundles (default: <artifacts>/web_models)",
    )
    parser.add_argument(
        "--telemetry",
        default=os.environ.get("PII_TELEMETRY"),
        help="telemetry JSON Lines file (default: monitoring.telemetry_path)",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if args.models_root and args.telemetry:
        models_root, telemetry = Path(args.models_root), Path(args.telemetry)
    else:
        from src.config import load_config, resolve_path

        cfg = load_config()
        models_root = Path(args.models_root or resolve_path(cfg["artifacts"]["dir"]) / "web_models")
        telemetry = Path(
            args.telemetry
            or resolve_path(
                cfg.get("monitoring", {}).get("telemetry_path", "artifacts/telemetry/events.jsonl")
            )
        )
    model_dir = find_web_model(models_root, args.model)
    server = make_server(model_dir, telemetry, args.host, args.port)
    log.info("Model %s, telemetry -> %s", model_dir.name, telemetry)
    log.info("Open http://%s:%d", "localhost" if args.host == "0.0.0.0" else args.host, args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
