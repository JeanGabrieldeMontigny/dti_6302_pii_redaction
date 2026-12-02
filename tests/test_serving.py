"""Web app server and privacy-safe telemetry: contract, rejection of text, static-file safety."""

import json
import shutil
import subprocess
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from src.monitoring.telemetry import TelemetryError, TelemetryStore, validate_event
from src.serving.server import ROOT, make_server
from tests.web_tools import web_test

EVENT = {
    "schema_version": 1,
    "event": "redaction",
    "model_version": "e2_dilated_cnn-9f3e9df7",
    "backend": "webgl",
    "latency_ms": 41.2,
    "n_chars": 162,
    "n_windows": 1,
    "unk_rate": 0.0,
    "n_spans": 2,
    "redacted_char_rate": 0.2,
    "mean_score": 0.97,
    "low_conf_spans": 0,
    "label_counts": {"first_name": 1, "email": 1},
    "threshold": 0.5,
    "word_snap": False,
}
ERROR_EVENT = {
    "schema_version": 1,
    "event": "error",
    "model_version": "e2_dilated_cnn-9f3e9df7",
    "backend": "cpu",
    "n_chars": 25000,
    "error_code": "INPUT_TOO_LONG",
}


def test_valid_events_are_accepted():
    assert validate_event(dict(EVENT)) == EVENT
    assert validate_event(dict(ERROR_EVENT)) == ERROR_EVENT
    assert validate_event(EVENT | {"n_spans": 0, "label_counts": {}, "mean_score": None})


@pytest.mark.parametrize(
    "change, message",
    [
        ({"prompt": "Hi, I'm Joseph"}, "unknown fields"),  # text can never be added
        ({"spans": [{"start": 0, "end": 5}]}, "unknown fields"),
        ({"label_counts": {"Joseph Zarecki": 1, "email": 1}}, "unknown labels"),
        ({"model_version": "Joseph Zarecki <j@x.com>"}, "model_version"),
        ({"backend": "my laptop"}, "backend"),
        ({"unk_rate": 1.5}, "outside"),
        ({"latency_ms": float("nan")}, "expected float"),
        ({"n_spans": True}, "expected int"),
        ({"n_spans": 3}, "add up"),
        ({"low_conf_spans": 5}, "exceed"),
        ({"schema_version": 2}, "outside"),
        ({"event": "keystroke"}, "event must be"),
    ],
)
def test_invalid_events_are_rejected(change, message):
    with pytest.raises(TelemetryError, match=message):
        validate_event(EVENT | change)


def test_missing_field_and_bad_error_code_are_rejected():
    with pytest.raises(TelemetryError, match="missing"):
        validate_event({k: v for k, v in EVENT.items() if k != "latency_ms"})
    with pytest.raises(TelemetryError, match="error_code"):
        validate_event(ERROR_EVENT | {"error_code": "Joseph"})


@pytest.fixture
def server(tmp_path):
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    (model_dir / "model.json").write_text("{}")
    (model_dir / "preprocessing.json").write_text("{}")
    (model_dir / "parity_fixture.json").write_text('{"e2e": "validation text"}')
    (model_dir / "model_card.json").write_text(json.dumps({"model_version": "e2-1234abcd"}))
    tfjs = tmp_path / "tfjs"
    tfjs.mkdir()
    (tfjs / "tf.fesm.min.js").write_text("export {};")
    (tmp_path / "secret.txt").write_text("do not serve")
    srv = make_server(model_dir, tmp_path / "events.jsonl", "127.0.0.1", 0, tfjs_dir=tfjs)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", tmp_path
    srv.shutdown()
    srv.server_close()


def _get(url):
    try:
        with urllib.request.urlopen(url) as r:
            return r.status, r.headers.get("Content-Type"), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type"), e.read()


def _post(url, body: bytes, ctype="application/json"):
    req = urllib.request.Request(url, data=body, headers={"Content-Type": ctype}, method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_server_serves_app_model_and_health(server):
    url, _ = server
    status, ctype, body = _get(url + "/")
    assert status == 200 and ctype == "text/html" and b"PII Redaction" in body
    assert _get(url + "/src/redactor.js")[1] == "text/javascript"
    assert _get(url + "/vendor/tfjs/tf.fesm.min.js")[0] == 200
    assert _get(url + "/model/model.json")[0] == 200
    status, _, body = _get(url + "/api/health")
    assert json.loads(body) == {
        "status": "ok",
        "model_version": "e2-1234abcd",
        "chat": False,
        "models": [],
    }


@pytest.mark.parametrize(
    "path",
    [
        "/model/parity_fixture.json",  # contains validation text: not part of the bundle
        "/model/../secret.txt",
        "/src/../../pyproject.toml",
        "/vendor/tfjs/../../secret.txt",
        "/.git/config",
        "/pyproject.toml",
    ],
)
def test_server_only_serves_known_files(server, path):
    url, _ = server
    assert _get(url + path)[0] == 404  # urllib sends '..' segments as-is


def test_telemetry_is_validated_and_stored_without_text(server):
    url, tmp = server
    assert _post(url + "/api/telemetry", json.dumps(EVENT).encode())[0] == 202
    status, body = _post(url + "/api/telemetry", json.dumps(EVENT | {"prompt": "Joseph"}).encode())
    assert status == 422 and "unknown fields" in body["error"]
    assert _post(url + "/api/telemetry", b"not json")[0] == 422
    assert _post(url + "/api/telemetry", json.dumps(EVENT).encode(), "text/plain")[0] == 415
    assert _post(url + "/api/telemetry", b"x" * 5000)[0] == 413
    assert _post(url + "/api/other", b"{}")[0] == 404

    events = TelemetryStore(tmp / "events.jsonl").read()
    assert len(events) == 1 and "received_at" in events[0]
    assert "Joseph" not in (tmp / "events.jsonl").read_text()


REFERENCE = {
    "model_version": "e2-1234abcd",
    "n_redactions": 4,
    "unk_rate": 0.0,
    "spans_per_1k_chars": 12.3,
    "low_conf_share": 0.05,
    "mean_score": 0.95,
    "label_share": {"email": 0.5, "first_name": 0.5},
    "docs": [
        {
            "n_chars": 162,
            "n_spans": 2,
            "low_conf_spans": 0,
            "label_counts": {"email": 1, "first_name": 1},
        }
    ]
    * 4,
}


def test_monitor_dashboard_reports_windows_behind_a_token(tmp_path):
    """/api/monitor runs the monitoring report over the collected telemetry; with a token set,
    it answers only to that token. The page itself holds no data."""
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    for name in ("model.json", "preprocessing.json"):
        (model_dir / name).write_text("{}")
    (model_dir / "model_card.json").write_text(json.dumps({"model_version": "e2-1234abcd"}))
    (model_dir / "monitoring_reference.json").write_text(json.dumps(REFERENCE))
    tfjs = tmp_path / "tfjs"
    tfjs.mkdir()
    (tfjs / "tf.fesm.min.js").write_text("export {};")
    srv = make_server(
        model_dir, tmp_path / "e.jsonl", "127.0.0.1", 0, tfjs_dir=tfjs, monitor_token="s3cret"
    )
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"

    def monitor(query, token="s3cret"):
        req = urllib.request.Request(url + "/api/monitor" + query)
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    try:
        for _ in range(6):
            event = EVENT | {"model_version": "e2-1234abcd"}
            assert _post(url + "/api/telemetry", json.dumps(event).encode())[0] == 202
        assert monitor("?window=5&min_events=5", token=None)[0] == 401
        assert monitor("?window=5&min_events=5", token="wrong")[0] == 401
        assert monitor("?window=7")[0] == 400
        status, data = monitor("?window=5&min_events=5")
        assert status == 200 and data["has_reference"] and data["totals"]["events"] == 6
        latest = data["windows"][-1]
        assert latest["n_redactions"] == 6 and latest["evaluated"]
        assert set(latest["limits"]) >= {"label_js_distance", "spans_per_1k_low"}
        assert "Joseph" not in json.dumps(data)
        _, data = monitor("?window=15&min_events=20")  # cached per settings, not shared
        assert not data["windows"][-1]["evaluated"] and data["window_minutes"] == 15
        for path in ("/monitor", "/monitor.css", "/src/monitor.js"):
            assert _get(url + path)[0] == 200, path
        assert _get(url + "/model/monitoring_reference.json")[0] == 404  # server-side only
    finally:
        srv.shutdown()
        srv.server_close()


@web_test(browser=True)
def test_web_app_in_a_browser(tmp_path):
    """Full deployment smoke test: export a model, serve it, redact and send in Chromium."""
    from src.serving.export_tfjs import export_model
    from tests.test_export_tfjs import TEXTS, _saved_model

    out = export_model(_saved_model(tmp_path, "cnn_small"), tmp_path / "web", TEXTS)
    srv = make_server(out, tmp_path / "events.jsonl", "127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        proc = subprocess.run(
            [
                "node",
                str(ROOT / "web" / "scripts" / "browser_smoke.mjs"),
                f"http://127.0.0.1:{srv.server_address[1]}",
            ],
            capture_output=True,
            text=True,
            timeout=300,
        )
    finally:
        srv.shutdown()
        srv.server_close()
    result = json.loads(proc.stdout) if proc.stdout.strip().startswith("{") else {}
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert result["telemetry_status"] == 202 and result["leaked"] == []
    stored = TelemetryStore(tmp_path / "events.jsonl").read()
    assert len(stored) == 1 and stored[0]["event"] == "redaction"


def test_web_image_files_are_enough_without_packages(tmp_path):
    """docker/web.Dockerfile copies only a few modules and installs no Python packages: rebuild
    its file layout from the COPY lines and start the server with ``python -S`` (no
    site-packages), so a new import that the image lacks fails here, not in Docker."""
    import sys

    dockerfile = (ROOT / "docker" / "web.Dockerfile").read_text()
    app = tmp_path / "app"
    for line in dockerfile.splitlines():
        parts = line.split()
        if not parts or parts[0] != "COPY" or any(p.startswith("--") for p in parts):
            continue
        if any("$" in p for p in parts):  # the `deploy` stage's model files (build args)
            continue
        *sources, dest = parts[1:]
        for src in sources:
            target = app / dest / (Path(src).name if dest.endswith("/") else "")
            if (ROOT / src).is_dir():
                shutil.copytree(ROOT / src, app / dest, dirs_exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / src, target)
    tfjs = app / "web" / "node_modules" / "@tensorflow" / "tfjs" / "dist"
    tfjs.mkdir(parents=True)  # the multi-stage COPY --from=tfjs
    (tfjs / "tf.fesm.min.js").write_text("export {};")
    model = tmp_path / "models" / "e2-1234abcd"
    model.mkdir(parents=True)
    for name in ("model.json", "preprocessing.json"):
        (model / name).write_text("{}")
    (model / "monitoring_reference.json").write_text(json.dumps(REFERENCE))

    script = (
        "import json, sys, threading, urllib.request\n"
        "from src.serving import server\n"
        "assert not any(m in sys.modules for m in ('yaml', 'numpy', 'pandas', 'tensorflow'))\n"
        "srv = server.make_server(server.find_web_model(server.Path(sys.argv[1]), None),\n"
        "    server.Path(sys.argv[2]), '127.0.0.1', 0)\n"
        "threading.Thread(target=srv.serve_forever, daemon=True).start()\n"
        "base = 'http://127.0.0.1:%d' % srv.server_address[1]\n"
        "for path in ('/', '/app.css', '/src/app.js', '/src/redactor.js', '/chat', '/chat.css',\n"
        "             '/src/chat.js', '/src/vault.js', '/monitor', '/monitor.css',\n"
        "             '/src/monitor.js', '/vendor/tfjs/tf.fesm.min.js', '/model/model.json'):\n"
        "    assert urllib.request.urlopen(base + path).status == 200, path\n"
        "report = json.load(urllib.request.urlopen(base + '/api/monitor?window=60&min_events=1'))\n"
        "assert report['has_reference'] and report['windows'] == []\n"
        "print(json.load(urllib.request.urlopen(base + '/api/health'))['model_version'])\n"
    )
    proc = subprocess.run(
        [sys.executable, "-S", "-c", script, str(tmp_path / "models"), str(tmp_path / "t.jsonl")],
        cwd=app,
        capture_output=True,
        text=True,
        timeout=60,
        env={"PATH": "/usr/bin:/bin"},
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "e2-1234abcd"


def test_deploy_image_files_are_in_the_build_context():
    """The deploy target copies bundle files from artifacts/web_models: .dockerignore must not
    exclude them (a missing file only fails at docker build time, e.g. during azure-deploy)."""
    dockerfile = (ROOT / "docker" / "web.Dockerfile").read_text()
    ignored = (ROOT / ".dockerignore").read_text().splitlines()
    copied = {
        Path(src).name
        for line in dockerfile.splitlines()
        if line.startswith("COPY artifacts/web_models/")
        for src in line.split()[1:-1]
    }
    assert {"model.json", "monitoring_reference.json"} <= copied
    for name in copied:
        assert not any(rule.strip().endswith(name) for rule in ignored), name


def test_latency_report_flags_the_target():
    from src.serving.latency import render_markdown

    setting = {"renderer": "r", "p50_ms": 10, "max_ms": 900, "load_and_warmup_ms": 50}
    md = render_markdown(
        {
            "model_version": "e2-1",
            "prompts": 200,
            "chars_median": 765,
            "machine": "Darwin arm64",
            "settings": {
                "gpu": setting | {"p95_ms": 20},
                "software": setting | {"p95_ms": 590},
            },
        }
    )
    assert "| gpu | r | 10 | 20 | 900 | 50 | yes |" in md
    assert "| software | r | 10 | 590 | 900 | 50 | no |" in md
