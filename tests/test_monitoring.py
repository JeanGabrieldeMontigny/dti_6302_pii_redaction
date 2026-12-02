"""Monitoring: profiles, calibrated alerts, the report, and the simulated incident."""

import re

import numpy as np
import pytest

from src.features.vocab import CharVocab
from src.monitoring.profile import js_distance, profile, redaction_stats
from src.monitoring.report import build_report, evaluate, write_report
from src.monitoring.simulate import (
    build_reference,
    deployed_decoding,
    french_prompts,
    simulate_week,
)
from src.monitoring.telemetry import validate_event

LABELS = ["first_name", "email", "phone_number", "date"]


def _event(rng, labels=LABELS, latency=40.0, low=0, n_chars=800, spans=8):
    counts = {}
    for label in rng.choice(labels, size=spans):
        counts[str(label)] = counts.get(str(label), 0) + 1
    return {
        "event": "redaction",
        "model_version": "m-1",
        "backend": "webgl",
        "latency_ms": latency,
        "n_chars": n_chars,
        "n_windows": 2,
        "unk_rate": 0.0,
        "n_spans": spans,
        "redacted_char_rate": 0.1,
        "mean_score": 0.95,
        "low_conf_spans": low,
        "label_counts": counts,
    }


@pytest.fixture
def reference():
    rng = np.random.default_rng(0)
    events = [_event(rng) for _ in range(400)]
    ref = profile(events)
    ref["docs"] = [
        {k: e[k] for k in ("n_chars", "n_spans", "low_conf_spans", "label_counts")} for e in events
    ]
    return ref


def test_js_distance_bounds():
    p = {"a": 0.5, "b": 0.5}
    assert js_distance(p, p) == pytest.approx(0.0, abs=1e-6)
    assert js_distance({"a": 1.0}, {"b": 1.0}) == pytest.approx(1.0, abs=1e-6)
    assert 0 < js_distance(p, {"a": 0.9, "b": 0.1}) < 1


def test_profile_aggregates_redactions_errors_and_latency():
    rng = np.random.default_rng(1)
    events = [_event(rng, latency=float(x)) for x in range(1, 101)]
    events.append({"event": "error", "error_code": "EMPTY_INPUT", "n_chars": 0})
    p = profile(events)
    assert p["n_events"] == 101 and p["error_rate"] == pytest.approx(1 / 101)
    assert p["spans_per_1k_chars"] == pytest.approx(10.0)
    assert p["latency_p95_ms"] == pytest.approx(95.05)
    assert sum(p["label_share"].values()) == pytest.approx(1.0)


def test_redaction_stats_match_the_telemetry_definitions():
    text = "Hi Ann, mail a@b.c ok"
    vocab = CharVocab.fit(["Hi Ann, mail a@b.c"])  # "o" and "k" are unknown
    spans = [
        {"start": 3, "end": 6, "label": "first_name", "score": 0.9},
        {"start": 13, "end": 18, "label": "email", "score": 0.6},
    ]
    s = redaction_stats(text, spans, vocab, window=8, stride=6)
    assert s["n_chars"] == 21 and s["n_windows"] == 4 and s["n_spans"] == 2
    assert s["unk_rate"] == round(2 / 21, 4)
    assert s["redacted_char_rate"] == round(8 / 21, 4)
    assert s["mean_score"] == 0.75 and s["low_conf_spans"] == 1
    assert s["label_counts"] == {"first_name": 1, "email": 1}


def test_normal_traffic_raises_no_alert(reference):
    rng = np.random.default_rng(7)
    current = profile([_event(rng) for _ in range(60)])
    assert evaluate(current, reference, {}) == []
    assert current["limits"]["label_js_distance"] >= 0.2  # floor, or the bootstrap null


@pytest.mark.parametrize(
    "change, signal",
    [
        ({"labels": ["date"]}, "label_drift"),
        ({"spans": 2}, "under_redaction"),
        ({"spans": 20}, "over_redaction"),
        ({"low": 4}, "low_confidence"),
        ({"latency": 2000.0}, "latency"),
    ],
)
def test_shifted_traffic_fires_the_right_alert(reference, change, signal):
    rng = np.random.default_rng(3)
    current = profile([_event(rng, **change) for _ in range(60)])
    alerts = evaluate(current, reference, {})
    assert signal in {a["signal"] for a in alerts}
    assert all(a["action"] for a in alerts)


def test_lower_limit_needs_a_material_drop(reference):
    """Under-redaction (a rollback) needs both: below the bootstrap null and below
    spans_per_1k_ratio_min of the reference. A 25% dip is not material."""
    rng = np.random.default_rng(8)
    current = profile([_event(rng, spans=6) for _ in range(60)])  # 75% of the usual 8
    alerts = evaluate(current, reference, {})
    assert "under_redaction" not in {a["signal"] for a in alerts}
    assert current["limits"]["spans_per_1k_low"] <= 0.5 * reference["spans_per_1k_chars"] + 1e-9


def test_unk_rate_and_error_alerts(reference):
    rng = np.random.default_rng(4)
    events = [_event(rng) | {"unk_rate": 0.05} for _ in range(40)]
    events += [{"event": "error", "error_code": "MODEL_ERROR", "n_chars": 10}] * 5
    signals = {a["signal"] for a in evaluate(profile(events), reference, {})}
    assert {"unk_rate", "errors"} <= signals


def test_too_few_events_are_not_evaluated(reference):
    rng = np.random.default_rng(5)
    current = profile([_event(rng, latency=5000.0) for _ in range(5)])
    assert evaluate(current, reference, {"min_events": 20}) == []


def test_report_groups_by_day_and_writes_files(reference, tmp_path):
    rng = np.random.default_rng(6)
    events = []
    for day, kw in (("2026-12-01", {}), ("2026-12-02", {"latency": 3000.0})):
        for i in range(30):
            events.append({"received_at": f"{day}T10:{i:02d}:00.000+00:00"} | _event(rng, **kw))
    report = build_report(events, {"m-1": reference}, {})
    assert [d["window"] for d in report["windows"]] == ["2026-12-01", "2026-12-02"]
    assert [a["signal"] for a in report["windows"][1]["alerts"]] == ["latency"]
    assert "docs" not in report["references"]["m-1"]  # per-doc counts stay out of the report
    out = write_report(report, tmp_path, "test", "Test report")
    md = (tmp_path / "test.md").read_text()
    assert "2026-12-02 · latency" in md and (tmp_path / "test.png").stat().st_size > 0
    assert set(out) == {"md", "json", "png"}


def test_french_prompts_are_deterministic_with_canadian_formats():
    a, b = french_prompts(50, seed=3), french_prompts(50, seed=3)
    assert a == b and len(set(a)) > 10
    joined = " ".join(a)
    assert re.search(r"\b[A-Z]\d[A-Z] \d[A-Z]\d\b", joined)  # postal code
    assert re.search(r"\b\d{3} \d{3} \d{3}\b", joined)  # NAS


class FakeTagger:
    """Redacts the first word of every text as a first name."""

    vocab = CharVocab.fit(["abcdefghijklmnopqrstuvwxyz "])
    window, stride, threshold, word_snap = 512, 384, 0.5, False

    def predict_batch(self, texts):
        return [
            [{"start": 0, "end": max(1, t.find(" ")), "label": "first_name", "score": 0.9}]
            for t in texts
        ]


def test_simulated_week_is_schema_valid_and_spans_seven_days():
    texts = [f"word{i} some ordinary text" for i in range(400)]
    events = simulate_week(FakeTagger(), "fake-00000000", texts)
    for e in events:
        validate_event({k: v for k, v in e.items() if k != "received_at"})
    days = sorted({e["received_at"][:10] for e in events})
    assert len(days) == 7
    cpu_share = np.mean([e["backend"] == "cpu" for e in events if e["received_at"][:10] == days[6]])
    assert cpu_share > 0.4  # the degradation day falls back to the CPU backend
    ref = build_reference(FakeTagger(), texts[:100], "fake-00000000")
    assert len(ref["docs"]) == 100 and ref["n_redactions"] == 100


def test_simulation_decodes_like_the_deployed_bundle(tmp_path):
    """The reference stored with a DECODE=best bundle uses the tuned settings, so the simulated
    traffic must too (otherwise normal days alert as under-redaction)."""
    import json
    from types import SimpleNamespace

    tagger = SimpleNamespace(threshold=0.5, word_snap=False)
    assert deployed_decoding(tagger, tmp_path) == {"threshold": 0.5, "word_snap": False}
    (tmp_path / "preprocessing.json").write_text(
        json.dumps({"decode": {"threshold": 0.05, "word_snap": True, "source": "decode_sweep"}})
    )
    assert deployed_decoding(tagger, tmp_path) == {"threshold": 0.05, "word_snap": True}
    assert tagger.threshold == 0.05 and tagger.word_snap is True


def test_stdlib_statistics_match_numpy():
    """profile.py / report.py run in the web server without NumPy: same numbers as NumPy."""
    from src.monitoring.profile import percentile

    rng = np.random.default_rng(0)
    values = rng.gamma(2.0, 50.0, size=137).tolist()
    for q in (0, 5, 50, 95, 99.5, 100):
        assert percentile(values, q) == pytest.approx(np.percentile(values, q), rel=1e-12)
    p = {"a": 0.5, "b": 0.3, "c": 0.2}
    q = {"a": 0.2, "b": 0.3, "d": 0.5}
    a = np.array([p.get(k, 0) for k in "abcd"]) + 1e-12
    b = np.array([q.get(k, 0) for k in "abcd"]) + 1e-12
    a, b = a / a.sum(), b / b.sum()
    m = (a + b) / 2
    expected = np.sqrt((np.sum(a * np.log2(a / m)) + np.sum(b * np.log2(b / m))) / 2)
    assert js_distance(p, q) == pytest.approx(expected, rel=1e-12)


def test_minute_windows_for_the_live_dashboard(reference):
    from src.monitoring.report import window_start

    assert window_start("2026-12-01T14:23:59.120+00:00", 15) == "2026-12-01T14:15"
    assert window_start("2026-12-01T14:23:59.120+00:00", 60) == "2026-12-01T14:00"
    assert window_start("2026-12-01T14:23:59.120+00:00") == "2026-12-01"
    rng = np.random.default_rng(9)
    events = [
        {"received_at": f"2026-12-01T10:{m:02d}:00.000+00:00"} | _event(rng)
        for m in range(0, 60, 2)
    ]
    report = build_report(events, {"m-1": reference}, {"min_events": 5}, window_minutes=15)
    assert [w["window"][11:] for w in report["windows"]] == ["10:00", "10:15", "10:30", "10:45"]
    assert all("limits" in w["profile"] for w in report["windows"])  # 7-8 events: evaluated
    assert "_null_cache" not in report["references"]["m-1"]  # internal cache stays internal


def test_dashboard_thresholds_match_the_config():
    """The web server cannot read YAML (no packages in its image), so /monitor uses the defaults
    in report.py: they must equal configs/default.yaml's monitoring.thresholds."""
    from src.config import load_config
    from src.monitoring.report import DEFAULT_THRESHOLDS

    assert load_config()["monitoring"]["thresholds"] == DEFAULT_THRESHOLDS
