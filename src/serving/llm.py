"""LLM chat proxy for the chat demo: forwards already-redacted conversations to OpenRouter.

The browser redacts each prompt with the in-browser model and replaces every PII value with a
numbered placeholder such as ``[LAST_NAME_1]``. The mapping from placeholder to value never
leaves the browser. This module only sees the redacted conversation: it adds the system
prompt that tells the LLM how to treat placeholders, holds the API key (which must not reach
the browser), and streams the reply back as Server-Sent Events.

Configuration (environment, or a ``.env`` file at the repository root):

- ``OPENROUTER_API_KEY``  required for the chat; without it ``/api/chat`` answers 503
- ``OPENROUTER_MODEL``    default ``openrouter/free`` (OpenRouter picks a free model)
- ``OPENROUTER_PROVIDER`` optional: comma-separated provider endpoints to route to, e.g.
                          ``cerebras/fp16`` (sent as ``provider.only``); default any provider
- ``OPENROUTER_ALLOW_FALLBACKS``  ``true`` (default) or ``false``: OpenRouter's
                          ``provider.allow_fallbacks``
- ``OPENROUTER_URL``      default the OpenRouter chat completions endpoint (tests override it)

Standard library only, like the rest of the serving path (docker/web.Dockerfile).
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "openrouter/free"
MAX_CHAT_BYTES = 200_000
MAX_MESSAGES = 60
TIMEOUT_S = 120
RETRY_STATUSES = {429, 502, 503}  # transient (e.g. a pinned provider's rate limit)
RETRY_DELAY_S = 1.0

SYSTEM_PROMPT = (
    "You are a helpful assistant. For privacy, personal information in the user's messages was "
    "replaced on the user's device before reaching you, with placeholders such as "
    "[FIRST_NAME_1], [EMAIL_1] or [STREET_ADDRESS_2]. Each placeholder stands for one specific "
    "real value, and the same placeholder always means the same value. Treat placeholders as "
    "if they were the real values. Whenever you refer to one of these values, write its "
    "placeholder exactly as given (square brackets, capital letters and number): the user's "
    "device replaces it with the real value before the user reads your answer, so the user "
    "sees a normal reply. Do not ask for the hidden values, do not comment on the "
    "placeholders, and never invent new placeholders."
)


KEEPALIVE_S = 10.0  # send an SSE comment at least this often while the LLM is thinking


class ChatError(Exception):
    """A request that cannot be served, with the HTTP status to answer.

    ``str(exc)`` goes to the browser (the user's own request). ``log_line`` is what the server
    logs: status and category only, never provider text, which may quote the request."""

    def __init__(self, status: int, message: str, category: str = "invalid_request"):
        super().__init__(message)
        self.status = status
        self.category = category

    @property
    def log_line(self) -> str:
        return f"{self.status} {self.category}"


@dataclass(frozen=True)
class ChatConfig:
    api_key: str = field(repr=False)  # never in logs or tracebacks
    model: str = DEFAULT_MODEL
    url: str = OPENROUTER_URL
    providers: tuple[str, ...] = ()
    allow_fallbacks: bool | None = None  # None: OpenRouter's default (true)

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> ChatConfig | None:
        """The chat config, or None when no API key is set (the chat is then disabled)."""
        env = os.environ if env is None else env
        key = env.get("OPENROUTER_API_KEY", "").strip()
        if not key:
            return None
        fallbacks = env.get("OPENROUTER_ALLOW_FALLBACKS", "").strip().lower()
        if fallbacks not in ("", "true", "false", "1", "0", "yes", "no"):
            raise ValueError(f"OPENROUTER_ALLOW_FALLBACKS must be true or false, got {fallbacks!r}")
        return cls(
            api_key=key,
            model=env.get("OPENROUTER_MODEL", "").strip() or DEFAULT_MODEL,
            url=env.get("OPENROUTER_URL", "").strip() or OPENROUTER_URL,
            providers=tuple(
                p.strip() for p in env.get("OPENROUTER_PROVIDER", "").split(",") if p.strip()
            ),
            allow_fallbacks=None if not fallbacks else fallbacks in ("true", "1", "yes"),
        )

    def describe(self) -> str:
        if not self.providers:
            return self.model
        return f"{self.model} via {', '.join(self.providers)}"


def load_dotenv(path: Path) -> None:
    """Load ``KEY=VALUE`` lines into ``os.environ``. Variables already set win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():  # -sig: Windows BOM
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.removeprefix("export ").split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        else:
            value = value.split(" #", 1)[0].rstrip()  # inline comment after an unquoted value
        os.environ.setdefault(key.strip(), value)


def parse_chat(body: bytes) -> list[dict[str, str]]:
    """Validate a chat request: ``{"messages": [{"role": "user"|"assistant", "content": str}]}``,
    ending with a user message. Unknown fields are rejected, and so are system messages: the
    system prompt is the server's."""
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ChatError(422, f"invalid JSON: {exc}") from None
    if not isinstance(data, dict) or set(data) != {"messages"}:
        raise ChatError(422, 'expected exactly {"messages": [...]}')
    messages = data["messages"]
    if not isinstance(messages, list) or not 0 < len(messages) <= MAX_MESSAGES:
        raise ChatError(422, f"messages must be a list of 1 to {MAX_MESSAGES} items")
    for i, m in enumerate(messages):
        if not isinstance(m, dict) or set(m) != {"role", "content"}:
            raise ChatError(422, f"message {i}: expected exactly role and content")
        if m["role"] not in ("user", "assistant"):
            raise ChatError(422, f"message {i}: role must be user or assistant")
        if not isinstance(m["content"], str) or not m["content"].strip():
            raise ChatError(422, f"message {i}: content must be a non-empty string")
    if messages[-1]["role"] != "user":
        raise ChatError(422, "the last message must be from the user")
    return messages


def build_payload(cfg: ChatConfig, messages: list[dict[str, str]]) -> dict:
    payload = {
        "model": cfg.model,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *messages],
        "stream": True,
    }
    provider = {}
    if cfg.providers:
        provider["only"] = list(cfg.providers)
    if cfg.allow_fallbacks is not None or cfg.providers:
        provider["allow_fallbacks"] = cfg.allow_fallbacks is not False
    if provider:
        payload["provider"] = provider
    return payload


def open_stream(cfg: ChatConfig, messages: list[dict[str, str]], retries: int = 1):
    """Start a streamed completion; returns the open HTTP response (an SSE stream).
    Transient errors are retried before anything is streamed, so a retry never duplicates
    text the browser has already shown."""
    body = json.dumps(build_payload(cfg, messages)).encode()
    for attempt in range(retries + 1):
        req = urllib.request.Request(
            cfg.url,
            data=body,
            headers={
                "Authorization": f"Bearer {cfg.api_key}",
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
                "X-Title": "PII Redaction chat demo",
            },
            method="POST",
        )
        try:
            return urllib.request.urlopen(req, timeout=TIMEOUT_S)
        except urllib.error.HTTPError as exc:
            if exc.code in RETRY_STATUSES and attempt < retries:
                time.sleep(RETRY_DELAY_S)
                continue
            message = f"LLM provider answered {exc.code}: {_provider_message(exc)}"
            raise ChatError(502, message, f"provider_http_{exc.code}") from None
        except (urllib.error.URLError, TimeoutError) as exc:
            raise ChatError(
                502, f"LLM provider unreachable: {exc}", "provider_unreachable"
            ) from None
    raise AssertionError("unreachable")


def _provider_message(exc: urllib.error.HTTPError) -> str:
    """OpenRouter's error message, with the upstream provider's name when it gives one."""
    try:
        error = json.loads(exc.read()).get("error", {})
        message = str(error.get("message") or error)
        provider = (error.get("metadata") or {}).get("provider_name")
        return (f"{message} ({provider})" if provider else message)[:300]
    except Exception:  # noqa: BLE001 (best effort: the status code is reported anyway)
        return exc.reason or "error"


def iter_events(lines, clock=time.monotonic) -> Iterator[dict]:
    """Translate OpenRouter's SSE lines into our events:

    - ``{"model": str, "provider": str}`` once the provider says which model answered
    - ``{"thinking": True}`` once if a reasoning model streams reasoning (not forwarded)
    - ``{"delta": str}`` per piece of the reply
    - ``{"keepalive": True}`` when nothing was sent for ``KEEPALIVE_S`` (long thinking), so
      proxies (e.g. Azure ingress) don't see an idle connection
    - last, exactly one of ``{"done": True}`` (the provider finished) or ``{"error": str}``
      (including a stream that ended early: a cut-off reply must not pass for a full one)
    """
    model_sent = thinking_sent = finished = False
    last_sent = clock()

    def sent(event: dict) -> dict:
        nonlocal last_sent
        last_sent = clock()
        return event

    for raw in lines:
        line = raw.decode("utf-8", "replace").strip() if isinstance(raw, bytes) else raw.strip()
        if not line.startswith("data:"):
            # Comments (": OPENROUTER PROCESSING" keep-alives) and blank lines.
            if clock() - last_sent >= KEEPALIVE_S:
                yield sent({"keepalive": True})
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            yield {"done": True}
            return
        try:
            chunk = json.loads(data)
        except ValueError:
            continue
        if not isinstance(chunk, dict):
            continue
        if "error" in chunk:
            err = chunk["error"]
            yield {"error": str(err.get("message", err) if isinstance(err, dict) else err)}
            return
        if not model_sent and chunk.get("model"):
            model_sent = True
            event = {"model": chunk["model"]}
            if chunk.get("provider"):
                event["provider"] = str(chunk["provider"])
            yield sent(event)
        for choice in chunk.get("choices") or []:
            delta = choice.get("delta") or {}
            if not thinking_sent and (delta.get("reasoning") or delta.get("reasoning_details")):
                thinking_sent = True
                yield sent({"thinking": True})
            if delta.get("content"):
                yield sent({"delta": delta["content"]})
            if choice.get("finish_reason"):
                finished = True
                if choice["finish_reason"] == "length":
                    yield sent({"truncated": True})  # complete, but cut by the token limit
        if clock() - last_sent >= KEEPALIVE_S:
            yield sent({"keepalive": True})
    yield {"done": True} if finished else {"error": "the reply was cut off before it finished"}


def sse(event: dict) -> bytes:
    if event.get("keepalive"):
        return b": keepalive\n\n"  # an SSE comment: the browser's parser skips it
    return f"data: {json.dumps(event)}\n\n".encode()
