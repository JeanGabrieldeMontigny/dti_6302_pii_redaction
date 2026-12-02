"""Monitoring report: live telemetry, per day, compared with the deployed model's reference.

Labels never reach the operator: telemetry has no text, so whether a redaction was right cannot
be checked in production. The report therefore monitors **proxies**, each with a threshold
(``monitoring.thresholds`` in the config) and the action to take when it fires:

- **UNK rate**: characters the model never saw (new script or language, encoding bug).
  Fires above max(absolute limit, ratio x reference).
- **Label mix** (Jensen-Shannon distance to the reference): a new user population or a model
  fault changes which kinds of PII are predicted.
- **Spans per 1k characters**: a sharp drop can mean silent under-redaction (the costly
  failure); a sharp rise is over-redaction (users lose context).
- **Low-confidence share**: the model is unsure, i.e. inputs unlike training.
- **Latency p95**: the operational success criterion (redaction must not delay sending).
- **Error rate**: invalid inputs or model failures in the client.

The action for each alert is in ``ACTIONS``.

**Thresholds for the prediction signals are calibrated, not guessed.** A day's label mix differs
from the reference by sampling noise alone (a few hundred spans over 55 labels), and the noise
grows as volume falls. The reference stores per-document counts (no text), so the report
bootstraps same-size samples of the reference and fires when a day is beyond the
``bootstrap_quantile`` of that null distribution (the configured values act as floors).
A window is evaluated only with at least ``min_events`` redactions.

Windows are days by default (``make monitor``). The live dashboard (``/monitor`` in the web
server) also uses minute or hourly windows. The module uses only the standard library, so the
server, which installs no Python packages, runs exactly this code.
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from src.monitoring.profile import js_distance, percentile, profile

DAY_MINUTES = 24 * 60
# Bootstrap samples are at most this many documents: beyond it the null band is already narrow,
# and a larger sample would only make it narrower (so capping is slightly conservative).
BOOTSTRAP_MAX_DOCS = 1000

DEFAULT_THRESHOLDS = {
    "min_events": 20,
    "bootstrap_quantile": 0.995,
    "bootstrap_samples": 1000,
    "unk_rate_abs": 0.005,
    "unk_rate_ratio": 3.0,
    "label_js_distance": 0.2,
    "spans_per_1k_ratio_min": 0.5,
    "spans_per_1k_ratio_max": 1.25,
    "low_conf_margin": 0.10,
    "latency_p95_ms": 500.0,
    "error_rate": 0.05,
}

ACTIONS = {
    "unk_rate": "Investigate upstream input (new locale or script, encoding bug); collect "
    "consented or synthetic data for it and retrain.",
    "label_drift": "Prediction mix shifted: replay synthetic prompts for the new population, "
    "check per-label recall, retrain if the population changed.",
    "under_redaction": "Possible silent under-redaction: roll back to the previous model "
    "version, then investigate.",
    "over_redaction": "Over-redaction (users lose context): check for a new input population "
    "(drift) and per-label precision; raise the threshold or retrain.",
    "low_confidence": "Model unsure on current inputs: investigate drift; consider a lower "
    "threshold (more recall) until retrained.",
    "latency": "Check the backend mix (no WebGL -> CPU fallback); enable WASM or ship a smaller "
    "model.",
    "errors": "Inspect error codes: INPUT_TOO_LONG -> chunk long prompts; MODEL_ERROR -> roll "
    "back the model.",
}


def null_limits(reference: dict, n_docs: int, t: dict, seed: int = 0) -> dict | None:
    """Limits for the prediction signals from the reference's own sampling noise: bootstrap
    ``n_docs``-document samples of the reference documents (at most ``BOOTSTRAP_MAX_DOCS``).
    Cached in the reference per sample size, since the dashboard asks again every few seconds."""
    docs = reference.get("docs")
    if not docs:
        return None
    n = min(n_docs, BOOTSTRAP_MAX_DOCS)
    q = t["bootstrap_quantile"]
    key = (n, seed, q, int(t["bootstrap_samples"]))
    cache = reference.setdefault("_null_cache", {})
    if key in cache:
        return cache[key]
    rng = random.Random(seed)
    js, rate, low = [], [], []
    for _ in range(int(t["bootstrap_samples"])):
        sample = [docs[rng.randrange(len(docs))] for _ in range(n)]
        labels: dict = {}
        for d in sample:
            for k, v in d["label_counts"].items():
                labels[k] = labels.get(k, 0) + v
        spans = sum(d["n_spans"] for d in sample)
        chars = sum(d["n_chars"] for d in sample)
        js.append(js_distance({k: v / spans for k, v in labels.items()}, reference["label_share"]))
        rate.append(1000 * spans / chars)
        low.append(sum(d["low_conf_spans"] for d in sample) / spans if spans else 0.0)
    cache[key] = {
        "label_js_distance": percentile(js, 100 * q),
        "spans_per_1k_low": percentile(rate, 100 * (1 - q)),
        "spans_per_1k_high": percentile(rate, 100 * q),
        "low_conf_share": percentile(low, 100 * q),
    }
    return cache[key]


def limits_for(current: dict, reference: dict, t: dict) -> dict:
    """The effective limit of every signal for this window. A signal alerts only when the change
    is both material (beyond the config limit) and beyond sampling noise (the bootstrap null of
    the reference, where available): the more lenient of the two, i.e. the larger upper limit
    and the smaller lower limit."""
    null = null_limits(reference, current["n_redactions"], t) or {}
    ref_rate = reference["spans_per_1k_chars"]
    return {
        "unk_rate": max(t["unk_rate_abs"], t["unk_rate_ratio"] * reference["unk_rate"]),
        "label_js_distance": max(t["label_js_distance"], null.get("label_js_distance", 0.0)),
        "spans_per_1k_low": min(
            t["spans_per_1k_ratio_min"] * ref_rate, null.get("spans_per_1k_low", ref_rate)
        ),
        "spans_per_1k_high": max(
            t["spans_per_1k_ratio_max"] * ref_rate, null.get("spans_per_1k_high", 0.0)
        ),
        "low_conf_share": max(
            reference["low_conf_share"] + t["low_conf_margin"], null.get("low_conf_share", 0.0)
        ),
        "latency_p95_ms": t["latency_p95_ms"],
        "error_rate": t["error_rate"],
    }


def evaluate(current: dict, reference: dict, t: dict) -> list[dict]:
    """Alerts for one window. ``t``: thresholds (missing keys use the defaults). Adds
    ``label_js_distance`` and the effective ``limits`` to ``current``."""
    t = DEFAULT_THRESHOLDS | (t or {})
    alerts = []

    def fire(signal, value, limit, detail):
        alerts.append(
            {
                "signal": signal,
                "value": round(value, 4),
                "threshold": round(limit, 4),
                "detail": detail,
                "action": ACTIONS[signal],
            }
        )

    if current.get("n_redactions", 0) >= t["min_events"]:
        lim = current["limits"] = limits_for(current, reference, t)
        d = current["label_js_distance"] = js_distance(
            current.get("label_share", {}), reference["label_share"]
        )
        rate = current["spans_per_1k_chars"]
        checks = [
            (
                "unk_rate",
                current["unk_rate"] > lim["unk_rate"],
                current["unk_rate"],
                lim["unk_rate"],
                "unknown-character rate",
            ),
            (
                "label_drift",
                d > lim["label_js_distance"],
                d,
                lim["label_js_distance"],
                "label mix vs reference (JS distance)",
            ),
            (
                "under_redaction",
                rate < lim["spans_per_1k_low"],
                rate,
                lim["spans_per_1k_low"],
                "spans per 1k chars (below)",
            ),
            (
                "over_redaction",
                rate > lim["spans_per_1k_high"],
                rate,
                lim["spans_per_1k_high"],
                "spans per 1k chars (above)",
            ),
            (
                "low_confidence",
                current["low_conf_share"] > lim["low_conf_share"],
                current["low_conf_share"],
                lim["low_conf_share"],
                "share of low-confidence spans",
            ),
            (
                "latency",
                current.get("latency_p95_ms", 0) > lim["latency_p95_ms"],
                current.get("latency_p95_ms", 0),
                lim["latency_p95_ms"],
                "p95 latency (ms)",
            ),
        ]
        for signal, fired, value, limit, detail in checks:
            if fired:
                fire(signal, value, limit, detail)
    if current.get("n_events", 0) >= t["min_events"] and current["error_rate"] > t["error_rate"]:
        fire("errors", current["error_rate"], t["error_rate"], "share of failed redactions")
    return alerts


def window_start(received_at: str, minutes: int = DAY_MINUTES) -> str:
    """The window an event falls in: its UTC day (``2026-12-01``) or, for shorter windows, the
    window's start (``2026-12-01T14:15``)."""
    if minutes >= DAY_MINUTES:
        return received_at[:10]
    t = datetime.fromisoformat(received_at).replace(second=0, microsecond=0)
    t -= timedelta(minutes=(t.hour * 60 + t.minute) % minutes)
    return t.strftime("%Y-%m-%dT%H:%M")


def by_window(events: list[dict], minutes: int = DAY_MINUTES) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for e in events:
        groups[window_start(e["received_at"], minutes)].append(e)
    return dict(sorted(groups.items()))


def build_report(
    events: list[dict],
    references: dict[str, dict],
    thresholds: dict,
    window_minutes: int = DAY_MINUTES,
) -> dict:
    """Profiles and alerts per window (default: per day). ``references``: model_version ->
    reference profile."""
    windows = []
    for start, evs in by_window(events, window_minutes).items():
        versions = sorted({e["model_version"] for e in evs})
        ref = next((references[v] for v in versions if v in references), None)
        current = profile(evs)
        alerts = evaluate(current, ref, thresholds) if ref else []
        windows.append(
            {
                "window": start,
                "model_versions": versions,
                "has_reference": ref is not None,
                "profile": current,
                "alerts": alerts,
            }
        )
    summary = {
        v: {k: x for k, x in r.items() if k not in ("docs", "_null_cache")}
        for v, r in references.items()
    }
    return {
        "window_minutes": window_minutes,
        "windows": windows,
        "references": summary,
        "thresholds": DEFAULT_THRESHOLDS | thresholds,
    }


def _fmt(x, digits=3):
    if x is None:
        return "-"
    return f"{x:.{digits}f}" if isinstance(x, float) else str(x)


def render_markdown(report: dict, title: str = "Monitoring report") -> str:
    minutes = report.get("window_minutes", DAY_MINUTES)
    unit = "day" if minutes >= DAY_MINUTES else f"{minutes}-minute window"
    lines = [
        f"# {title}",
        "",
        "Generated by `make monitor` from privacy-safe telemetry (statistics only, no text).",
        f"Each {unit} is compared with the deployed model's reference profile (validation "
        "documents).",
        "Production has no labels, so these signals are proxies; see `src/monitoring/report.py`.",
        "",
        f"## Signals per {unit}",
        "",
        f"| {unit.capitalize()} | Events | Errors | UNK rate | Label JS | Spans/1k | Low-conf "
        "| p95 ms | Alerts |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for d in report["windows"]:
        p = d["profile"]
        alerts = ", ".join(a["signal"] for a in d["alerts"]) or "none"
        lines.append(
            f"| {d['window']} | {p['n_events']} | {_fmt(p['error_rate'])} "
            f"| {_fmt(p.get('unk_rate'), 4)} "
            f"| {_fmt(p.get('label_js_distance'))} | {_fmt(p.get('spans_per_1k_chars'), 2)} "
            f"| {_fmt(p.get('low_conf_share'))} | {_fmt(p.get('latency_p95_ms'), 0)} | {alerts} |"
        )
    refs = report["references"]
    if refs:
        lines += ["", "## Reference profiles (validation)", ""]
        lines += ["| Model | Docs | UNK rate | Spans/1k | Low-conf | Mean score |"]
        lines += ["| --- | ---: | ---: | ---: | ---: | ---: |"]
        for version, r in refs.items():
            lines.append(
                f"| {version} | {r['n_redactions']} | {_fmt(r['unk_rate'], 4)} "
                f"| {_fmt(r['spans_per_1k_chars'], 2)} | {_fmt(r['low_conf_share'])} "
                f"| {_fmt(r['mean_score'])} |"
            )
    fired = [(d["window"], a) for d in report["windows"] for a in d["alerts"]]
    lines += ["", "## Alerts and actions", ""]
    if not fired:
        lines.append("No alerts.")
    for day, a in fired:
        lines.append(
            f"- **{day} · {a['signal']}**: {a['detail']} = {a['value']} "
            f"(threshold {a['threshold']}). Action: {a['action']}"
        )
    t = report["thresholds"]
    lines += [
        "",
        "## Thresholds",
        "",
        *(f"- `{k}`: {v}" for k, v in t.items()),
        "",
    ]
    return "\n".join(lines)


def plot(report: dict, path: Path) -> None:
    """One panel per signal: the daily value, its effective limit(s), red where it fired."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    days = report["windows"]
    labels = [d["window"][5:] for d in days]
    panels = [  # title, value key, limit keys, alert signals
        ("UNK rate", "unk_rate", ["unk_rate"], {"unk_rate"}),
        ("Label mix (JS distance)", "label_js_distance", ["label_js_distance"], {"label_drift"}),
        (
            "Spans per 1k chars",
            "spans_per_1k_chars",
            ["spans_per_1k_low", "spans_per_1k_high"],
            {"under_redaction", "over_redaction"},
        ),
        ("Low-confidence share", "low_conf_share", ["low_conf_share"], {"low_confidence"}),
        ("Latency p95 (ms)", "latency_p95_ms", ["latency_p95_ms"], {"latency"}),
    ]
    fig, axes = plt.subplots(
        1, len(panels), figsize=(3.6 * len(panels), 3.2), constrained_layout=True
    )
    for ax, (title, key, limit_keys, signals) in zip(axes, panels, strict=True):
        xs = [i for i, d in enumerate(days) if d["profile"].get(key) is not None]
        ys = [days[i]["profile"][key] for i in xs]
        ax.plot(xs, ys, marker="o", color="#2f5bd3", zorder=2)
        for lk in limit_keys:
            lx = [i for i in xs if "limits" in days[i]["profile"]]
            ly = [days[i]["profile"]["limits"][lk] for i in lx]
            ax.step(lx, ly, where="mid", color="#c0392b", linestyle="--", linewidth=1)
        for i in xs:
            if any(a["signal"] in signals for a in days[i]["alerts"]):
                ax.plot(
                    i, days[i]["profile"][key], marker="o", color="#c0392b", markersize=9, zorder=3
                )
        ax.set_title(title, fontsize=10)
        ax.set_xticks(range(len(labels)), labels, rotation=45, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False)
    minutes = report.get("window_minutes", DAY_MINUTES)
    unit = "day" if minutes >= DAY_MINUTES else f"{minutes}-minute window"
    fig.suptitle(f"Monitoring signals per {unit} (dashed: limit; red: alert)", fontsize=11)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def write_report(report: dict, out_dir: Path, name: str, title: str) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{name}.json").write_text(json.dumps(report, indent=2, default=str))
    (out_dir / f"{name}.md").write_text(render_markdown(report, title))
    plot(report, out_dir / f"{name}.png")
    return {k: str(out_dir / f"{name}.{k}") for k in ("md", "json", "png")}


def main(argv: list[str] | None = None) -> None:
    """``make monitor``: report over the live telemetry collected by ``make serve``."""
    import argparse

    from src.config import load_config, resolve_path
    from src.monitoring.simulate import load_reference
    from src.monitoring.telemetry import TelemetryStore

    parser = argparse.ArgumentParser(description="Monitoring report over live telemetry.")
    parser.add_argument("--telemetry", default=None, help="JSON Lines file (default: config)")
    args = parser.parse_args(argv)
    cfg = load_config()
    mon = cfg.get("monitoring", {})
    path = resolve_path(
        args.telemetry or mon.get("telemetry_path", "artifacts/telemetry/events.jsonl")
    )
    events = TelemetryStore(path).read()
    if not events:
        raise SystemExit(f"no telemetry in {path}: use the web app (make serve) first")
    web_models = resolve_path(cfg["artifacts"]["dir"]) / "web_models"
    references = {}
    for version in sorted({e["model_version"] for e in events}):
        ref = load_reference(web_models / version)
        if ref:
            references[version] = ref
        else:
            print(f"warning: no reference profile for {version} (run make export-web for it)")
    report = build_report(events, references, mon.get("thresholds", {}))
    out = write_report(
        report,
        resolve_path(mon.get("report_dir", "reports/monitoring")),
        "live",
        "Monitoring report",
    )
    alerts = {d["window"]: [a["signal"] for a in d["alerts"]] for d in report["windows"]}
    print(json.dumps({"telemetry": str(path), **out, "alerts": alerts}, indent=2))


if __name__ == "__main__":
    main()
