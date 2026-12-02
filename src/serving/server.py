"""Web app server: the redaction page, the exported model, and the telemetry collector.

The model runs in the user's browser (TF.js); this server never sees a prompt. It serves:

- ``/``                  the web app (``web/index.html``, ``web/src/``)
- ``/chat``              the chat demo (``web/chat.html``): a real LLM conversation where only
                         redacted text, with numbered placeholders, reaches the provider
- ``/monitor``           the live monitoring dashboard (``web/monitor.html``)
- ``/vendor/tfjs/``      TensorFlow.js from ``web/node_modules`` (``make web-setup``)
- ``/model/``            the deployed model bundle (``make export-web``): ``model.json``,
                         weights, ``preprocessing.json``, ``model_card.json``
- ``GET /api/health``    ``{"status": "ok", "model_version": ...}``
- ``GET /api/monitor``   the monitoring report over the collected telemetry, per window
                         (``src/monitoring/report.py``: the same signals, calibrated limits and
                         actions as ``make monitor``). Statistics only. With
                         ``PII_MONITOR_TOKEN`` set, it needs ``Authorization: Bearer <token>``
- ``POST /api/telemetry`` privacy-safe statistics per redaction, validated against a closed schema
                         (``src/monitoring/telemetry.py``) and appended to a JSON Lines file
- ``POST /api/chat``     the chat demo's LLM proxy (``src/serving/llm.py``): forwards the
                         redacted conversation to OpenRouter and streams the reply (SSE). Needs
                         ``OPENROUTER_API_KEY`` (environment or ``.env``), else 503

Both POST endpoints are rate limited per client (``src/serving/limits.py``): the app is open
to anyone with the URL, so one client must not exhaust the LLM budget or the telemetry disk.

    uv run python -m src.serving.server --model e2 [--port 8000]
"""

from __future__ import annotations

import argparse
import hmac
import json
import logging
import mimetypes
import os
import threading
import time
from collections import Counter
from datetime import UTC, datetime, timedelta
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from src.monitoring.profile import REFERENCE_FILE, js_distance
from src.monitoring.report import build_report
from src.monitoring.telemetry import MAX_EVENT_BYTES, TelemetryError, TelemetryStore, parse_event
from src.serving import llm
from src.serving.limits import Limits

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "web"
TFJS_DIR = WEB_DIR / "node_modules" / "@tensorflow" / "tfjs" / "dist"
MODEL_FILES = {"model.json", "group1-shard1of1.bin", "preprocessing.json", "model_card.json"}
STATIC_TOP = {"index.html", "app.css", "chat.html", "chat.css", "monitor.html", "monitor.css"}
# Dashboard windows (minutes) -> how far back to look (minutes).
MONITOR_WINDOWS = {5: 3 * 60, 15: 12 * 60, 60: 3 * 24 * 60, 24 * 60: 30 * 24 * 60}
MONITOR_CACHE_SECONDS = 5
SIGNALS = (
    "unk_rate",
    "label_js_distance",
    "spans_per_1k_chars",
    "low_conf_share",
    "latency_p95_ms",
    "error_rate",
)
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")


class App:
    def __init__(
        self,
        model_dir: Path,
        telemetry: TelemetryStore,
        tfjs_dir: Path = TFJS_DIR,
        chat: llm.ChatConfig | None = None,
        limits: Limits | None = None,
        monitor_token: str | None = None,
    ):
        self.model_dir = model_dir
        self.telemetry = telemetry
        self.tfjs_dir = tfjs_dir
        self.chat = chat
        self.limits = limits or Limits()
        self.monitor_token = monitor_token or None
        card = model_dir / "model_card.json"
        self.model_version = (
            json.loads(card.read_text())["model_version"] if card.exists() else model_dir.name
        )
        ref = model_dir / REFERENCE_FILE  # written by export-web, baked into the deploy image
        self.reference = json.loads(ref.read_text()) if ref.exists() else None
        self._monitor_cache: dict = {}
        self._monitor_lock = threading.Lock()

    def monitor(self, window_minutes: int, min_events: int) -> dict:
        """The dashboard's data: the monitoring report over recent telemetry. Cached for a few
        seconds, since every open dashboard polls it."""
        key = (window_minutes, min_events)
        with self._monitor_lock:
            hit = self._monitor_cache.get(key)
            if hit and hit[0] > time.monotonic():
                return hit[1]
            payload = self._monitor_payload(window_minutes, min_events)
            self._monitor_cache[key] = (time.monotonic() + MONITOR_CACHE_SECONDS, payload)
            return payload

    def _monitor_payload(self, window_minutes: int, min_events: int) -> dict:
        lookback = MONITOR_WINDOWS[window_minutes]
        now = datetime.now(UTC)
        cutoff = (now - timedelta(minutes=lookback)).isoformat(timespec="milliseconds")
        events = [e for e in self.telemetry.read() if e.get("received_at", "") >= cutoff]
        refs = {self.model_version: self.reference} if self.reference else {}
        report = build_report(events, refs, {"min_events": min_events}, window_minutes)
        ref_share = self.reference["label_share"] if self.reference else None
        windows = []
        for w in report["windows"]:
            p = w["profile"]
            if ref_share is not None and "label_js_distance" not in p and p.get("label_share"):
                p["label_js_distance"] = js_distance(p["label_share"], ref_share)  # display only
            top = sorted(p.get("label_share", {}).items(), key=lambda kv: -kv[1])[:5]
            windows.append(
                {
                    "window": w["window"],
                    "n_events": p["n_events"],
                    "n_redactions": p["n_redactions"],
                    "evaluated": "limits" in p,
                    "signals": {k: p.get(k) for k in SIGNALS},
                    "limits": p.get("limits"),
                    "alerts": w["alerts"],
                    "top_labels": [[k, round(v, 4)] for k, v in top],
                    "backends": p.get("backends", {}),
                }
            )
        reference = report["references"].get(self.model_version)
        return {
            "model_version": self.model_version,
            "generated_at": now.isoformat(timespec="seconds"),
            "window_minutes": window_minutes,
            "lookback_minutes": lookback,
            "min_events": min_events,
            "has_reference": reference is not None,
            "reference": {
                k: reference.get(k)
                for k in ("n_redactions", "unk_rate", "spans_per_1k_chars", "low_conf_share")
            }
            if reference
            else None,
            "totals": {
                "events": len(events),
                "last_event_at": max((e["received_at"] for e in events), default=None),
                "backends": dict(Counter(e.get("backend", "-") for e in events if "backend" in e)),
                "model_versions": sorted({e.get("model_version", "-") for e in events}),
            },
            "windows": windows,
        }

    def resolve(self, url_path: str) -> Path | None:
        """Map a GET path to a file, or None. Only known directories, no traversal."""
        path = url_path.split("?", 1)[0]
        if path in ("/", ""):
            return WEB_DIR / "index.html"
        if path in ("/chat", "/chat/"):
            return WEB_DIR / "chat.html"
        if path in ("/monitor", "/monitor/"):
            return WEB_DIR / "monitor.html"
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
    timeout = 60  # socket timeout: a client that stalls mid-request cannot hold a thread forever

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
        self._security_headers()
        self.end_headers()
        self.wfile.write(body)

    def _security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")

    def _json(self, status: HTTPStatus, payload: dict, headers: dict | None = None) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self._security_headers()
        self.end_headers()
        self.wfile.write(body)

    def _client(self) -> str:
        return self.app.limits.client(self.client_address[0], self.headers.get("X-Forwarded-For"))

    def _too_many(self, wait: float, what: str) -> None:
        seconds = max(1, round(wait + 0.5))
        log.warning("rate limited: %s", what)  # no client address in the logs
        self._json(
            HTTPStatus.TOO_MANY_REQUESTS,
            {"error": f"too many requests: try again in {seconds} s", "retry_after": seconds},
            {"Retry-After": str(seconds)},
        )

    def do_GET(self):  # noqa: N802 (http.server API)
        if self.path.split("?", 1)[0] == "/api/health":
            return self._json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "model_version": self.app.model_version,
                    "chat": self.app.chat is not None,
                    "models": list(self.app.chat.choices) if self.app.chat else [],
                },
            )
        if self.path.split("?", 1)[0] == "/api/monitor":
            return self._monitor()
        file = self.app.resolve(self.path)
        if file is None or not file.is_file():
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        ctype = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        self._send(HTTPStatus.OK, file.read_bytes(), ctype)

    def _monitor(self) -> None:
        token = self.app.monitor_token
        if token:
            given = self.headers.get("Authorization", "").removeprefix("Bearer ").strip()
            if not hmac.compare_digest(given.encode(), token.encode()):
                return self._json(HTTPStatus.UNAUTHORIZED, {"error": "monitor token required"})
        query = dict(p.split("=", 1) for p in self.path.partition("?")[2].split("&") if "=" in p)
        try:
            window = int(query.get("window", "60"))
            min_events = int(query.get("min_events", "20"))
        except ValueError:
            window = min_events = -1
        if window not in MONITOR_WINDOWS or not 1 <= min_events <= 1000:
            return self._json(
                HTTPStatus.BAD_REQUEST,
                {"error": f"window in {sorted(MONITOR_WINDOWS)} minutes, min_events 1-1000"},
            )
        self._json(HTTPStatus.OK, self.app.monitor(window, min_events))

    def _body_length(self, limit: int) -> int | None:
        """Content-Length if the request is JSON within ``limit`` bytes; else answers and None."""
        if "application/json" not in self.headers.get("Content-Type", ""):
            self._json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "expected JSON"})
            return None
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if not 0 < length <= limit:
            self._json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "bad length"})
            return None
        return length

    def do_POST(self):  # noqa: N802
        if self.path == "/api/chat":
            return self._chat()
        if self.path != "/api/telemetry":
            return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        wait = self.app.limits.telemetry.acquire(self._client())
        if wait:
            return self._too_many(wait, "telemetry")
        length = self._body_length(MAX_EVENT_BYTES)
        if length is None:
            return
        try:
            event = parse_event(self.rfile.read(length))
        except TelemetryError as exc:
            # The rejected body is not logged: it could contain whatever a buggy client sent.
            log.warning("telemetry rejected: %s", exc)
            return self._json(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": str(exc)})
        self.app.telemetry.append(event)
        self._json(HTTPStatus.ACCEPTED, {"status": "accepted"})

    def _chat(self) -> None:
        """Proxy a redacted conversation to the LLM and stream the reply as SSE. Message text
        is never logged (it is redacted, but placeholders still sit in personal context)."""
        if self.app.chat is None:
            return self._json(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {"error": "chat disabled: set OPENROUTER_API_KEY (environment or .env)"},
            )
        limits = self.app.limits
        wait = limits.chat.acquire(self._client()) or limits.chat_global.acquire()
        if wait:
            return self._too_many(wait, "chat")
        if not limits.streams.acquire(blocking=False):
            return self._too_many(5, "chat concurrency")
        try:
            self._stream_chat()
        finally:
            limits.streams.release()

    def _stream_chat(self) -> None:
        length = self._body_length(llm.MAX_CHAT_BYTES)
        if length is None:
            return
        try:
            messages, model = llm.parse_chat(self.rfile.read(length), self.app.chat.choices)
            upstream = llm.open_stream(self.app.chat, messages, model=model)
        except llm.ChatError as exc:
            log.warning("chat request failed: %s", exc.log_line)
            return self._json(HTTPStatus(exc.status), {"error": str(exc)})
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream")
        # no-transform + X-Accel-Buffering: proxies (Azure ingress) must not buffer or compress.
        self.send_header("Cache-Control", "no-store, no-transform")
        self.send_header("X-Accel-Buffering", "no")
        self._security_headers()
        self.end_headers()  # HTTP/1.0: the stream ends when the connection closes
        try:
            with upstream:
                for event in llm.iter_events(upstream):  # ends with "done" or "error"
                    if "error" in event:
                        log.warning("chat stream failed: provider_stream_error")
                    self.wfile.write(llm.sse(event))
                    self.wfile.flush()
        except Exception as exc:  # noqa: BLE001 (IncompleteRead, timeouts, browser gone: end cleanly)
            log.warning("chat stream interrupted: %s", type(exc).__name__)
            try:
                self.wfile.write(llm.sse({"error": "the reply stream was interrupted"}))
            except OSError:
                pass


def make_server(
    model_dir: Path,
    telemetry_path: Path,
    host: str,
    port: int,
    tfjs_dir: Path = TFJS_DIR,
    chat: llm.ChatConfig | None = None,
    limits: Limits | None = None,
    monitor_token: str | None = None,
) -> ThreadingHTTPServer:
    for name in ("model.json", "preprocessing.json"):
        if not (model_dir / name).exists():
            raise FileNotFoundError(f"{model_dir / name} missing: run `make export-web` first")
    if not tfjs_dir.exists():
        raise FileNotFoundError(f"{tfjs_dir} missing: run `make web-setup` first")
    app = App(
        model_dir, TelemetryStore.from_env(telemetry_path), tfjs_dir, chat, limits, monitor_token
    )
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
    Python packages: the server and the telemetry schema use only the standard library.
    The chat demo reads ``OPENROUTER_*`` from the environment or the repository's ``.env``."""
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
    llm.load_dotenv(ROOT / ".env")
    chat = llm.ChatConfig.from_env()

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
    token = os.environ.get("PII_MONITOR_TOKEN", "").strip() or None
    server = make_server(
        model_dir,
        telemetry,
        args.host,
        args.port,
        chat=chat,
        limits=Limits.from_env(),
        monitor_token=token,
    )
    log.info("Model %s, telemetry -> %s", model_dir.name, telemetry)
    host = "localhost" if args.host == "0.0.0.0" else args.host
    log.info("Open http://%s:%d", host, args.port)
    if chat:
        log.info("Chat demo: http://%s:%d/chat (LLM %s)", host, args.port, chat.describe())
    else:
        log.info("Chat demo disabled: set OPENROUTER_API_KEY in the environment or .env")
    log.info(
        "Monitoring dashboard: http://%s:%d/monitor%s",
        host,
        args.port,
        " (needs PII_MONITOR_TOKEN)" if token else "",
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
