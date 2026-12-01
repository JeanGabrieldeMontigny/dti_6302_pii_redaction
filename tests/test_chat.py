"""Chat demo: request validation, the OpenRouter proxy (against a fake provider) and the vault."""

import json
import subprocess
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from src.serving import llm
from src.serving.server import ROOT, make_server
from tests.web_tools import web_test

REDACTED = [{"role": "user", "content": "Email [FIRST_NAME_1] at [EMAIL_1]."}]


@pytest.mark.parametrize(
    "body, message",
    [
        (b"nope", "invalid JSON"),
        (json.dumps({"messages": REDACTED, "temperature": 2}).encode(), "optionally"),
        (json.dumps({"messages": REDACTED, "model": "openai/o3-pro"}).encode(), "one of"),
        (json.dumps({"messages": []}).encode(), "1 to"),
        (json.dumps({"messages": [{"role": "system", "content": "hi"}]}).encode(), "role"),
        (json.dumps({"messages": [{"role": "user", "content": " "}]}).encode(), "non-empty"),
        (json.dumps({"messages": [{"role": "user", "content": "a", "x": 1}]}).encode(), "exactly"),
        (
            json.dumps({"messages": REDACTED + [{"role": "assistant", "content": "ok"}]}).encode(),
            "last message",
        ),
    ],
)
def test_bad_chat_requests_are_rejected(body, message):
    with pytest.raises(llm.ChatError, match=message):
        llm.parse_chat(body)


def test_config_needs_a_key_and_defaults_to_a_free_model(tmp_path, monkeypatch):
    assert llm.ChatConfig.from_env({}) is None
    assert llm.ChatConfig.from_env({"OPENROUTER_API_KEY": " "}) is None
    cfg = llm.ChatConfig.from_env({"OPENROUTER_API_KEY": "k"})
    assert cfg.model == llm.DEFAULT_MODEL and cfg.url == llm.OPENROUTER_URL
    assert "provider" not in llm.build_payload(cfg, REDACTED)

    pinned = llm.ChatConfig.from_env(
        {
            "OPENROUTER_API_KEY": "k",
            "OPENROUTER_MODEL": "qwen/qwen3.8-27b",
            "OPENROUTER_PROVIDER": " cerebras/fp16, ",
        }
    )
    payload = llm.build_payload(pinned, REDACTED)
    assert payload["model"] == "qwen/qwen3.8-27b"
    assert payload["provider"] == {"only": ["cerebras/fp16"], "allow_fallbacks": True}
    off = llm.ChatConfig.from_env(
        {
            "OPENROUTER_API_KEY": "k",
            "OPENROUTER_PROVIDER": "a",
            "OPENROUTER_ALLOW_FALLBACKS": "false",
        }
    )
    assert llm.build_payload(off, REDACTED)["provider"]["allow_fallbacks"] is False
    unpinned = llm.ChatConfig.from_env(
        {"OPENROUTER_API_KEY": "k", "OPENROUTER_ALLOW_FALLBACKS": "false"}
    )
    assert llm.build_payload(unpinned, REDACTED)["provider"] == {"allow_fallbacks": False}
    with pytest.raises(ValueError, match="ALLOW_FALLBACKS"):
        llm.ChatConfig.from_env({"OPENROUTER_API_KEY": "k", "OPENROUTER_ALLOW_FALLBACKS": "maybe"})

    env = tmp_path / ".env"
    env.write_text('# comment\nexport OPENROUTER_MODEL="m:free"\nOPENROUTER_API_KEY=from-file\n')
    monkeypatch.setenv("OPENROUTER_API_KEY", "from-env")
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    llm.load_dotenv(env)
    cfg = llm.ChatConfig.from_env()
    assert cfg.api_key == "from-env" and cfg.model == "m:free"  # the environment wins


def test_provider_stream_is_translated():
    lines = [
        b": OPENROUTER PROCESSING\n",
        b'data: {"model": "google/gemma:free", "provider": "Cerebras", '
        b'"choices": [{"delta": {"role": "assistant"}}]}\n',
        b'data: {"choices": [{"delta": {"reasoning": "secret chain"}}]}\n',
        b'data: {"choices": [{"delta": {"reasoning": "more"}}]}\n',
        b"\n",
        b'data: {"model": "google/gemma:free", "choices": [{"delta": {"content": "Hi "}}]}\n',
        b'data: {"choices": [{"delta": {"content": "[FIRST_NAME_1]"}}]}\n',
        b"data: [DONE]\n",
        b'data: {"choices": [{"delta": {"content": "after done"}}]}\n',
    ]
    assert list(llm.iter_events(lines)) == [
        {"model": "google/gemma:free", "provider": "Cerebras"},
        {"thinking": True},
        {"delta": "Hi "},
        {"delta": "[FIRST_NAME_1]"},
        {"done": True},
    ]
    assert list(llm.iter_events([b'data: {"error": {"message": "rate limited"}}'])) == [
        {"error": "rate limited"}
    ]


def test_a_cut_off_stream_is_an_error_not_a_reply():
    cut = [b'data: {"choices": [{"delta": {"content": "Half an ans"}}]}\n']
    assert list(llm.iter_events(cut))[-1] == {"error": "the reply was cut off before it finished"}
    # A finish_reason counts as finished even if the provider omits [DONE].
    ended = cut + [b'data: {"choices": [{"delta": {}, "finish_reason": "stop"}]}\n']
    assert list(llm.iter_events(ended))[-1] == {"done": True}


def test_long_thinking_sends_keepalives():
    ticks = iter([0, 0, 11, 11, 12, 23, 23, 24, 24])
    lines = [
        b'data: {"choices": [{"delta": {"reasoning": "a"}}]}\n',
        b": OPENROUTER PROCESSING\n",
        b'data: {"choices": [{"delta": {"reasoning": "b"}}]}\n',
        b"data: [DONE]\n",
    ]
    events = list(llm.iter_events(lines, clock=lambda: next(ticks)))
    assert {"keepalive": True} in events and events[-1] == {"done": True}
    assert llm.sse({"keepalive": True}) == b": keepalive\n\n"


class FakeProvider(BaseHTTPRequestHandler):
    """Records requests and streams a reply that refers back to a placeholder."""

    requests: list = []
    status = 200

    def log_message(self, *args):
        pass

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeProvider.requests.append({"auth": self.headers["Authorization"], "body": body})
        if FakeProvider.status != 200:
            payload = json.dumps({"error": {"message": "No free endpoints"}}).encode()
            self.send_response(FakeProvider.status)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for piece in ("Sure, I'll email ", "[FIRST_NA", "ME_1] now."):
            chunk = {"model": "fake/model:free", "choices": [{"delta": {"content": piece}}]}
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
            self.wfile.flush()
        self.wfile.write(b"data: [DONE]\n\n")


@pytest.fixture
def chat_server(tmp_path):
    provider = ThreadingHTTPServer(("127.0.0.1", 0), FakeProvider)
    threading.Thread(target=provider.serve_forever, daemon=True).start()
    FakeProvider.requests, FakeProvider.status = [], 200
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    for name in ("model.json", "preprocessing.json"):
        (model_dir / name).write_text("{}")
    tfjs = tmp_path / "tfjs"
    tfjs.mkdir()
    cfg = llm.ChatConfig(
        api_key="sk-test",
        model="fake/model:free",
        url=f"http://127.0.0.1:{provider.server_address[1]}/v1/chat",
    )
    servers = {}
    for name, chat in (("on", cfg), ("off", None)):
        srv = make_server(model_dir, tmp_path / "e.jsonl", "127.0.0.1", 0, tfjs_dir=tfjs, chat=chat)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers[name] = (srv, f"http://127.0.0.1:{srv.server_address[1]}")
    yield {k: url for k, (_, url) in servers.items()}
    for srv, _ in servers.values():
        srv.shutdown()
        srv.server_close()
    provider.shutdown()
    provider.server_close()


def _chat(url, payload):
    req = urllib.request.Request(
        url + "/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.headers["Content-Type"], r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.headers["Content-Type"], e.read().decode()


def test_chat_is_proxied_with_the_system_prompt_and_streamed(chat_server):
    status, ctype, body = _chat(chat_server["on"], {"messages": REDACTED})
    assert status == 200 and ctype == "text/event-stream"
    events = [json.loads(line[5:]) for line in body.splitlines() if line.startswith("data:")]
    assert events[0] == {"model": "fake/model:free"}
    assert "".join(e.get("delta", "") for e in events) == "Sure, I'll email [FIRST_NAME_1] now."
    assert events[-1] == {"done": True}

    (sent,) = FakeProvider.requests
    assert sent["auth"] == "Bearer sk-test"  # the key is added by the server, not the browser
    assert sent["body"]["model"] == "fake/model:free" and sent["body"]["stream"] is True
    system, *rest = sent["body"]["messages"]
    assert system == {"role": "system", "content": llm.SYSTEM_PROMPT}
    assert rest == REDACTED


def test_chat_errors(chat_server, caplog):
    status, _, body = _chat(chat_server["off"], {"messages": REDACTED})
    assert status == 503 and "OPENROUTER_API_KEY" in body
    health = json.load(urllib.request.urlopen(chat_server["off"] + "/api/health"))
    assert health["chat"] is False

    assert _chat(chat_server["on"], {"messages": [{"role": "system", "content": "x"}]})[0] == 422
    FakeProvider.requests, FakeProvider.status = [], 429
    status, _, body = _chat(chat_server["on"], {"messages": REDACTED})
    assert status == 502 and "429" in body and "No free endpoints" in body
    assert len(FakeProvider.requests) == 2  # one retry for a transient error
    FakeProvider.requests, FakeProvider.status = [], 400
    assert _chat(chat_server["on"], {"messages": REDACTED})[0] == 502
    assert len(FakeProvider.requests) == 1  # no retry for a bad request
    # Logs carry the status and category only, never the provider's text (it may quote input).
    assert "No free endpoints" not in caplog.text and "provider_http_429" in caplog.text


def test_chat_page_is_served(chat_server):
    with urllib.request.urlopen(chat_server["on"] + "/chat") as r:
        assert r.status == 200 and b"Private chat" in r.read()
    for path in ("/chat.css", "/src/chat.js", "/src/vault.js"):
        assert urllib.request.urlopen(chat_server["on"] + path).status == 200


@web_test()
def test_vault_in_node():
    proc = subprocess.run(
        ["node", "--test", str(ROOT / "web" / "scripts" / "vault_test.mjs")],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr


@web_test(browser=True)
def test_chat_in_a_phone_browser(tmp_path):
    """The chat page end to end at phone size: tiny exported model, fake provider. An
    untrained model finds arbitrary spans, so only the mechanics are checked here; run
    chat_smoke.mjs --strict against a trained model to check redaction and restoration."""
    from src.serving.export_tfjs import export_model
    from tests.test_export_tfjs import TEXTS, _saved_model

    provider = ThreadingHTTPServer(("127.0.0.1", 0), FakeProvider)
    threading.Thread(target=provider.serve_forever, daemon=True).start()
    FakeProvider.requests, FakeProvider.status = [], 200
    cfg = llm.ChatConfig(api_key="sk-test", url=f"http://127.0.0.1:{provider.server_address[1]}/")
    out = export_model(_saved_model(tmp_path, "cnn_small"), tmp_path / "web", TEXTS)
    srv = make_server(out, tmp_path / "events.jsonl", "127.0.0.1", 0, chat=cfg)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        proc = subprocess.run(
            [
                "node",
                str(ROOT / "web" / "scripts" / "chat_smoke.mjs"),
                f"http://127.0.0.1:{srv.server_address[1]}",
            ],
            capture_output=True,
            text=True,
            timeout=300,
        )
    finally:
        for s in (srv, provider):
            s.shutdown()
            s.server_close()
    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout)
    assert "email" in result["user_view"]["reply"]  # the fake provider's streamed reply
    assert len(FakeProvider.requests) == 1


def test_stream_survives_odd_chunks_and_flags_length_cuts():
    lines = [
        b"data: 42\n",  # valid JSON, not an object
        b'data: {"choices": [{"delta": {"content": "Hi"}, "finish_reason": "length"}]}\n',
    ]
    assert list(llm.iter_events(lines)) == [{"delta": "Hi"}, {"truncated": True}, {"done": True}]


def test_dotenv_handles_bom_and_inline_comments(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_bytes("﻿OPENROUTER_API_KEY=k1 # my key\nOPENROUTER_MODEL='a # b'\n".encode())
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    llm.load_dotenv(env)
    cfg = llm.ChatConfig.from_env()
    assert cfg.api_key == "k1" and cfg.model == "a # b"
    assert "k1" not in repr(cfg)


def test_rate_limiter_buckets_and_client_address():
    from src.serving.limits import Limits, RateLimiter

    now = [0.0]
    limiter = RateLimiter(per_minute=3, clock=lambda: now[0])
    assert [limiter.acquire("a") for _ in range(3)] == [0, 0, 0]
    assert limiter.acquire("a") == pytest.approx(20)  # one token per 20 s
    assert limiter.acquire("b") == 0  # per client
    now[0] = 20
    assert limiter.acquire("a") == 0
    assert RateLimiter(per_minute=0).acquire("a") == 0  # 0 disables

    direct = Limits()
    assert direct.client("10.0.0.5", "6.6.6.6") == "10.0.0.5"  # no proxy: header ignored
    proxied = Limits(trusted_proxies=1)
    # The client may forge the left part; the proxy appends the real address last.
    assert proxied.client("10.0.0.5", "6.6.6.6, 203.0.113.7") == "203.0.113.7"
    assert proxied.client("10.0.0.5", None) == "10.0.0.5"
    with pytest.raises(ValueError, match="PII_CHAT_PER_MINUTE"):
        Limits.from_env({"PII_CHAT_PER_MINUTE": "lots"})


def test_chat_and_telemetry_are_rate_limited(tmp_path):
    from src.serving.limits import Limits

    model_dir = tmp_path / "model"
    model_dir.mkdir()
    for name in ("model.json", "preprocessing.json"):
        (model_dir / name).write_text("{}")
    (tmp_path / "tfjs").mkdir()
    provider = ThreadingHTTPServer(("127.0.0.1", 0), FakeProvider)
    threading.Thread(target=provider.serve_forever, daemon=True).start()
    FakeProvider.requests, FakeProvider.status = [], 200
    cfg = llm.ChatConfig(api_key="k", url=f"http://127.0.0.1:{provider.server_address[1]}/")
    limits = Limits(chat_per_minute=2, telemetry_per_minute=1)
    srv = make_server(
        model_dir, tmp_path / "e.jsonl", "127.0.0.1", 0, tfjs_dir=tmp_path / "tfjs",
        chat=cfg, limits=limits,
    )  # fmt: skip
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert [_chat(url, {"messages": REDACTED})[0] for _ in range(3)] == [200, 200, 429]
        assert len(FakeProvider.requests) == 2  # the limited request never reached the provider
        req = urllib.request.Request(
            url + "/api/telemetry", data=b"{}", headers={"Content-Type": "application/json"}
        )
        codes = []
        for _ in range(2):
            try:
                codes.append(urllib.request.urlopen(req).status)
            except urllib.error.HTTPError as e:
                codes.append(e.code)
                retry = e.headers.get("Retry-After")
        assert codes == [422, 429] and int(retry) >= 1  # the first is invalid but counted
    finally:
        for s in (srv, provider):
            s.shutdown()
            s.server_close()


def test_telemetry_file_is_rotated_and_read_back(tmp_path):
    from src.monitoring.telemetry import TelemetryStore

    store = TelemetryStore(tmp_path / "events.jsonl", max_bytes=200, backups=2)
    for i in range(10):
        store.append({"event": "x", "i": i})
    kept = [e["i"] for e in store.read()]
    assert kept == sorted(kept) and kept[-1] == 9 and len(kept) < 10  # oldest dropped
    assert all(p.stat().st_size <= 200 for p in tmp_path.iterdir())
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "events.jsonl",
        "events.jsonl.1",
        "events.jsonl.2",
    ]


def test_the_model_can_only_be_chosen_from_the_allowlist():
    cfg = llm.ChatConfig.from_env(
        {
            "OPENROUTER_API_KEY": "k",
            "OPENROUTER_MODELS": "a/free:free, b/fast:nitro, a/free:free",
            "OPENROUTER_MODEL": "ignored",
        }
    )
    assert cfg.choices == ("a/free:free", "b/fast:nitro") and cfg.model == "a/free:free"
    body = json.dumps({"messages": REDACTED, "model": "b/fast:nitro"}).encode()
    messages, model = llm.parse_chat(body, cfg.choices)
    assert messages == REDACTED and model == "b/fast:nitro"
    assert llm.build_payload(cfg, messages, model)["model"] == "b/fast:nitro"
    assert llm.parse_chat(json.dumps({"messages": REDACTED}).encode(), cfg.choices)[1] is None
    single = llm.ChatConfig.from_env({"OPENROUTER_API_KEY": "k", "OPENROUTER_MODEL": "m"})
    assert single.choices == ("m",)


def test_reasoning_is_off_unless_mandatory(monkeypatch):
    cfg = llm.ChatConfig(api_key="k", model="hybrid")
    assert llm.build_payload(cfg, REDACTED)["reasoning"] == {"enabled": False}
    on = llm.ChatConfig.from_env({"OPENROUTER_API_KEY": "k", "OPENROUTER_REASONING": "on"})
    assert "reasoning" not in llm.build_payload(on, REDACTED)
    with pytest.raises(ValueError, match="OPENROUTER_REASONING"):
        llm.ChatConfig.from_env({"OPENROUTER_API_KEY": "k", "OPENROUTER_REASONING": "max"})
    exempt = llm.ChatConfig.from_env(
        {"OPENROUTER_API_KEY": "k", "OPENROUTER_REASONING_ON": "thinker, other"}
    )
    assert exempt.reasoning_on == ("thinker", "other")
    assert "reasoning" not in llm.build_payload(exempt, REDACTED, "thinker")
    assert llm.build_payload(exempt, REDACTED, "hybrid")["reasoning"] == {"enabled": False}
    monkeypatch.setattr(llm, "REASONING_MANDATORY", {"gpt-oss"})
    assert llm.build_payload(cfg, REDACTED, "gpt-oss")["reasoning"] == {"effort": "low"}


class MandatoryReasoningProvider(FakeProvider):
    """Refuses reasoning.enabled=false, like gpt-oss endpoints, then streams normally."""

    def do_POST(self):  # noqa: N802
        length = int(self.headers["Content-Length"])
        body = json.loads(self.rfile.read(length))
        FakeProvider.requests.append({"auth": None, "body": body})
        if body.get("reasoning") == {"enabled": False}:
            payload = json.dumps(
                {"error": {"message": "Reasoning is mandatory for this endpoint."}}
            ).encode()
            self.send_response(400)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.wfile.write(b'data: {"choices": [{"delta": {"content": "ok"}}]}\n\ndata: [DONE]\n\n')


def test_mandatory_reasoning_falls_back_to_low_effort_once(monkeypatch):
    monkeypatch.setattr(llm, "REASONING_MANDATORY", set())
    provider = ThreadingHTTPServer(("127.0.0.1", 0), MandatoryReasoningProvider)
    threading.Thread(target=provider.serve_forever, daemon=True).start()
    FakeProvider.requests = []
    cfg = llm.ChatConfig(
        api_key="k", model="gpt-oss", url=f"http://127.0.0.1:{provider.server_address[1]}/"
    )
    try:
        for _ in range(2):
            with llm.open_stream(cfg, REDACTED) as r:
                assert list(llm.iter_events(r))[-1] == {"done": True}
    finally:
        provider.shutdown()
        provider.server_close()
    sent = [req["body"]["reasoning"] for req in FakeProvider.requests]
    # First call: refused, then low effort. Second call: low effort straight away.
    assert sent == [{"enabled": False}, {"effort": "low"}, {"effort": "low"}]
