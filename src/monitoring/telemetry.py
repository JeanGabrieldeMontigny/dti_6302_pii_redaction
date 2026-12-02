"""Privacy-safe telemetry from the in-browser redactor.

The deployment promise is that the provider never receives PII, so the app reports only
statistics about each redaction, never text: no prompt, no span text, no offsets. The collector
enforces that with a closed schema: unknown fields are rejected (so text cannot be added by
mistake), strings are limited to known values, and numbers to their valid ranges.

One event per redaction attempt:

    {"schema_version": 1, "event": "redaction", "model_version": "e2_dilated_cnn-9f3e9df7",
     "backend": "webgl", "latency_ms": 41.2, "n_chars": 812, "n_windows": 2, "unk_rate": 0.0,
     "n_spans": 6, "redacted_char_rate": 0.11, "mean_score": 0.97, "low_conf_spans": 0,
     "label_counts": {"first_name": 1, "email": 1}, "threshold": 0.5, "word_snap": false}

``event: "error"`` carries ``error_code`` (the redactor's contract codes, or ``MODEL_ERROR``)
instead of the prediction fields.
"""

from __future__ import annotations

import json
import math
import os
import threading
from datetime import UTC, datetime
from pathlib import Path

from src.data.schema import LABELS

SCHEMA_VERSION = 1
MAX_EVENT_BYTES = 4096
BACKENDS = {"webgl", "webgpu", "wasm", "cpu", "tensorflow", "unknown"}
ERROR_CODES = {"INVALID_TYPE", "EMPTY_INPUT", "INPUT_TOO_LONG", "MODEL_ERROR"}
LOW_CONFIDENCE = 0.7  # spans below this mean score count as low-confidence (client side)

# field -> (type, min, max); None bounds are open
_COMMON = {
    "schema_version": (int, SCHEMA_VERSION, SCHEMA_VERSION),
    "event": (str, None, None),
    "model_version": (str, None, None),
    "backend": (str, None, None),
    "n_chars": (int, 0, 1_000_000),
}
_REDACTION = {
    "latency_ms": (float, 0.0, 600_000.0),
    "n_windows": (int, 0, 10_000),
    "unk_rate": (float, 0.0, 1.0),
    "n_spans": (int, 0, 100_000),
    "redacted_char_rate": (float, 0.0, 1.0),
    "mean_score": (float, 0.0, 1.0),  # may be null when there are no spans
    "low_conf_spans": (int, 0, 100_000),
    "label_counts": (dict, None, None),
    "threshold": (float, 0.0, 1.0),
    "word_snap": (bool, None, None),
}
_ERROR = {"error_code": (str, None, None)}
_OPTIONAL = {"mean_score"}


class TelemetryError(ValueError):
    pass


def _check(field: str, value, kind: type, lo, hi) -> None:
    if kind is float:
        ok = isinstance(value, int | float) and not isinstance(value, bool)
        ok = ok and math.isfinite(value)
    elif kind is int:
        ok = isinstance(value, int) and not isinstance(value, bool)
    else:
        ok = isinstance(value, kind)
    if not ok:
        raise TelemetryError(f"{field}: expected {kind.__name__}, got {type(value).__name__}")
    if lo is not None and value < lo or hi is not None and value > hi:
        raise TelemetryError(f"{field}: {value} outside [{lo}, {hi}]")


def validate_event(event) -> dict:
    """Return the event if it matches the schema exactly, else raise ``TelemetryError``."""
    if not isinstance(event, dict):
        raise TelemetryError("event must be a JSON object")
    kind = event.get("event")
    if kind not in ("redaction", "error"):
        raise TelemetryError("event must be 'redaction' or 'error'")
    fields = _COMMON | (_REDACTION if kind == "redaction" else _ERROR)
    unknown = set(event) - set(fields)
    if unknown:
        raise TelemetryError(f"unknown fields (telemetry never carries text): {sorted(unknown)}")
    missing = set(fields) - set(event) - _OPTIONAL
    if missing:
        raise TelemetryError(f"missing fields: {sorted(missing)}")
    for field, (ftype, lo, hi) in fields.items():
        if field in _OPTIONAL and event.get(field) is None:
            continue
        _check(field, event[field], ftype, lo, hi)

    if (
        len(event["model_version"]) > 80
        or not event["model_version"].replace("-", "_").replace(".", "_").replace("_", "").isalnum()
    ):
        raise TelemetryError("model_version: unexpected format")
    if event["backend"] not in BACKENDS:
        raise TelemetryError(f"backend: one of {sorted(BACKENDS)}")
    if kind == "error":
        if event["error_code"] not in ERROR_CODES:
            raise TelemetryError(f"error_code: one of {sorted(ERROR_CODES)}")
        return event
    counts = event["label_counts"]
    bad = [k for k in counts if k not in LABELS]
    if bad:
        raise TelemetryError(f"label_counts: unknown labels {bad[:3]}")
    for label, n in counts.items():
        _check(f"label_counts.{label}", n, int, 0, 100_000)
    if sum(counts.values()) != event["n_spans"]:
        raise TelemetryError("label_counts must add up to n_spans")
    if event["low_conf_spans"] > event["n_spans"]:
        raise TelemetryError("low_conf_spans cannot exceed n_spans")
    return event


def parse_event(body: bytes) -> dict:
    if len(body) > MAX_EVENT_BYTES:
        raise TelemetryError(f"event larger than {MAX_EVENT_BYTES} bytes")
    try:
        event = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise TelemetryError(f"invalid JSON: {exc}") from exc
    return validate_event(event)


class TelemetryStore:
    """Append-only JSON Lines file; the server adds the receive time.

    Bounded: when the file reaches ``max_bytes`` it is rotated to ``<name>.1`` (older files
    shift to ``.2`` ... ``.<backups>``, the oldest is dropped), so a public endpoint cannot fill
    the disk (e.g. the Azure Files volume). ``read`` returns every kept file, oldest first.
    Environment for the server: ``PII_TELEMETRY_MAX_MB`` (default 50), ``PII_TELEMETRY_BACKUPS``
    (default 5)."""

    def __init__(self, path: Path, max_bytes: int = 50 * 1024 * 1024, backups: int = 5):
        self.path = path
        self.max_bytes = max_bytes
        self.backups = backups
        self.lock = threading.Lock()  # the server appends from several threads
        path.parent.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls, path: Path) -> TelemetryStore:
        max_mb = float(os.environ.get("PII_TELEMETRY_MAX_MB", "") or 50)
        backups = int(os.environ.get("PII_TELEMETRY_BACKUPS", "") or 5)
        return cls(path, max_bytes=int(max_mb * 1024 * 1024), backups=backups)

    def _backup(self, i: int) -> Path:
        return self.path.with_name(f"{self.path.name}.{i}")

    def _rotate(self) -> None:
        self._backup(self.backups).unlink(missing_ok=True)
        for i in range(self.backups - 1, 0, -1):
            if self._backup(i).exists():
                self._backup(i).replace(self._backup(i + 1))
        if self.backups:
            self.path.replace(self._backup(1))
        else:
            self.path.unlink()

    def append(self, event: dict) -> None:
        record = {"received_at": datetime.now(UTC).isoformat(timespec="milliseconds"), **event}
        line = json.dumps(record, separators=(",", ":")) + "\n"
        with self.lock:
            if self.path.exists() and self.path.stat().st_size + len(line) > self.max_bytes:
                self._rotate()
            with self.path.open("a", encoding="utf-8") as f:
                f.write(line)

    def read(self) -> list[dict]:
        files = [self._backup(i) for i in range(self.backups, 0, -1)] + [self.path]
        events = []
        for file in files:
            if file.exists():
                with file.open(encoding="utf-8") as f:
                    events.extend(json.loads(line) for line in f if line.strip())
        return events
