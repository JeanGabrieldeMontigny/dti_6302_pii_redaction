"""Per-redaction statistics and their aggregate profile.

``redaction_stats`` computes, in Python, exactly the statistics the browser reports
(``telemetryEvent`` in ``web/src/redactor.js``): the browser path is verified identical to the
Python one by the end-to-end parity check. ``profile`` aggregates a set of events into the
signals the monitoring report compares:

- input:      prompt length, unknown-character (UNK) rate
- prediction: label mix of redacted spans, spans per 1,000 characters, redacted share of
              characters, mean span confidence, share of low-confidence spans
- service:    latency percentiles, error rate, backend mix (live telemetry only)

The *reference* profile is the deployed model on validation documents, written next to the
exported model (``monitoring_reference.json``), so each model is compared with its own baseline.
"""

from __future__ import annotations

from collections import Counter

import numpy as np

from src.features.encode import window_starts
from src.features.vocab import UNK_ID
from src.monitoring.telemetry import LOW_CONFIDENCE

REFERENCE_FILE = "monitoring_reference.json"


def redaction_stats(text: str, spans: list[dict], vocab, window: int, stride: int) -> dict:
    """The prediction fields of a telemetry event, for one text and its decoded spans."""
    n = len(text)
    ids = vocab.encode(text)
    scores = [s["score"] for s in spans]
    return {
        "n_chars": n,
        "n_windows": len(window_starts(n, window, stride)) if n else 0,
        "unk_rate": round(float((ids == UNK_ID).mean()) if n else 0.0, 4),
        "n_spans": len(spans),
        "redacted_char_rate": round(sum(s["end"] - s["start"] for s in spans) / n, 4) if n else 0,
        "mean_score": round(float(np.mean(scores)), 4) if scores else None,
        "low_conf_spans": sum(score < LOW_CONFIDENCE for score in scores),
        "label_counts": dict(Counter(s["label"] for s in spans)),
    }


def profile(events: list[dict]) -> dict:
    """Aggregate signals over redaction events (and error events, for the error rate)."""
    red = [e for e in events if e.get("event") == "redaction"]
    errors = [e for e in events if e.get("event") == "error"]
    total = len(red) + len(errors)
    out: dict = {"n_events": total, "n_redactions": len(red)}
    out["error_rate"] = len(errors) / total if total else 0.0
    out["error_codes"] = dict(Counter(e["error_code"] for e in errors))
    if not red:
        return out
    chars = np.array([e["n_chars"] for e in red], dtype=float)
    spans = sum(e["n_spans"] for e in red)
    labels: Counter = Counter()
    for e in red:
        labels.update(e["label_counts"])
    scores = [e["mean_score"] for e in red if e.get("mean_score") is not None]
    out |= {
        "chars_p50": float(np.percentile(chars, 50)),
        "chars_p95": float(np.percentile(chars, 95)),
        # character-weighted, so long prompts count in proportion to their length
        "unk_rate": float(sum(e["unk_rate"] * e["n_chars"] for e in red) / chars.sum()),
        "spans_per_1k_chars": float(1000 * spans / chars.sum()),
        "redacted_char_rate": float(
            sum(e["redacted_char_rate"] * e["n_chars"] for e in red) / chars.sum()
        ),
        "mean_score": float(np.mean(scores)) if scores else None,
        "low_conf_share": sum(e["low_conf_spans"] for e in red) / spans if spans else 0.0,
        "label_share": {k: v / spans for k, v in sorted(labels.items())} if spans else {},
    }
    latencies = [e["latency_ms"] for e in red if "latency_ms" in e]
    if latencies:
        out["latency_p50_ms"] = float(np.percentile(latencies, 50))
        out["latency_p95_ms"] = float(np.percentile(latencies, 95))
        out["backends"] = dict(Counter(e["backend"] for e in red))
    return out


def js_distance(p: dict, q: dict) -> float:
    """Jensen-Shannon distance (base 2, in [0, 1]) between two label-share dicts."""
    keys = sorted(set(p) | set(q))
    if not keys:
        return 0.0
    a = np.array([p.get(k, 0.0) for k in keys]) + 1e-12
    b = np.array([q.get(k, 0.0) for k in keys]) + 1e-12
    a, b = a / a.sum(), b / b.sum()
    m = (a + b) / 2

    def kl(x, y):
        return float(np.sum(x * np.log2(x / y)))

    return float(np.sqrt(max(0.0, (kl(a, m) + kl(b, m)) / 2)))


def reference_events(tagger, texts: list[str], model_version: str) -> list[dict]:
    """Telemetry-shaped events for ``texts`` predicted by ``tagger`` (no latency)."""
    events = []
    for text, spans in zip(texts, tagger.predict_batch(texts), strict=True):
        stats = redaction_stats(text, spans, tagger.vocab, tagger.window, tagger.stride)
        events.append({"event": "redaction", "model_version": model_version, **stats})
    return events
