"""Rate limits for the public endpoints (``/api/chat``, ``/api/telemetry``).

The app is open: no login. The OpenRouter key has a spending limit, so the remaining risk is
someone burning through it (or filling the telemetry volume) and the chat dying mid-demo.
Per-client token buckets, a global bucket and a cap on concurrent chats keep one client from
doing that. In-memory: limits are per replica, which matches the single-replica deployment.

Configuration (environment; defaults suit a demo):

- ``PII_CHAT_PER_MINUTE``        messages per client per minute (default 10)
- ``PII_CHAT_GLOBAL_PER_MINUTE`` messages per minute for everyone together (default 60)
- ``PII_CHAT_CONCURRENCY``       chats streaming at once (default 4)
- ``PII_TELEMETRY_PER_MINUTE``   telemetry events per client per minute (default 60)
- ``PII_TRUSTED_PROXIES``        reverse proxies in front of the app that append the client
                                 address to ``X-Forwarded-For`` (Azure Container Apps: 1;
                                 default 0: use the socket address). A client can send any
                                 X-Forwarded-For it likes, so only the entries added by trusted
                                 proxies are believed.

Standard library only (docker/web.Dockerfile installs no packages).
"""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass


class RateLimiter:
    """Token buckets: ``per_minute`` requests per minute per key, bursts up to ``per_minute``."""

    def __init__(self, per_minute: float, clock=time.monotonic, max_keys: int = 10_000):
        self.capacity = float(per_minute)
        self.refill = per_minute / 60.0  # tokens per second
        self.clock = clock
        self.max_keys = max_keys
        self.buckets: dict[str, tuple[float, float]] = {}  # key -> (tokens, last update)
        self.lock = threading.Lock()

    def acquire(self, key: str = "") -> float:
        """Take one token. Returns 0 if allowed, else the seconds to wait before retrying."""
        if self.capacity <= 0:
            return 0.0  # disabled
        now = self.clock()
        with self.lock:
            tokens, last = self.buckets.get(key, (self.capacity, now))
            tokens = min(self.capacity, tokens + (now - last) * self.refill)
            if tokens >= 1:
                self.buckets[key] = (tokens - 1, now)
                self._prune(now)
                return 0.0
            self.buckets[key] = (tokens, now)
            return (1 - tokens) / self.refill

    def _prune(self, now: float) -> None:
        """Forget full buckets once there are many keys (memory stays bounded)."""
        if len(self.buckets) <= self.max_keys:
            return
        full_after = self.capacity / self.refill
        for key, (_, last) in list(self.buckets.items()):
            if now - last >= full_after:
                del self.buckets[key]


def _int_env(env: dict[str, str], name: str, default: int) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from None
    if value < 0:
        raise ValueError(f"{name} must be >= 0, got {value}")
    return value


@dataclass
class Limits:
    chat_per_minute: int = 10
    chat_global_per_minute: int = 60
    chat_concurrency: int = 4
    telemetry_per_minute: int = 60
    trusted_proxies: int = 0

    def __post_init__(self):
        self.chat = RateLimiter(self.chat_per_minute)
        self.chat_global = RateLimiter(self.chat_global_per_minute)
        self.telemetry = RateLimiter(self.telemetry_per_minute)
        self.streams = threading.BoundedSemaphore(max(1, self.chat_concurrency))

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> Limits:
        env = os.environ if env is None else env
        return cls(
            chat_per_minute=_int_env(env, "PII_CHAT_PER_MINUTE", 10),
            chat_global_per_minute=_int_env(env, "PII_CHAT_GLOBAL_PER_MINUTE", 60),
            chat_concurrency=_int_env(env, "PII_CHAT_CONCURRENCY", 4),
            telemetry_per_minute=_int_env(env, "PII_TELEMETRY_PER_MINUTE", 60),
            trusted_proxies=_int_env(env, "PII_TRUSTED_PROXIES", 0),
        )

    def client(self, peer: str, forwarded_for: str | None) -> str:
        """The client address: the entry the outermost trusted proxy appended, else the peer."""
        if self.trusted_proxies and forwarded_for:
            hops = [h.strip() for h in forwarded_for.split(",") if h.strip()]
            if len(hops) >= self.trusted_proxies:
                return hops[-self.trusted_proxies]
        return peer
