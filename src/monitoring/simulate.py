"""Simulated production week, to demonstrate monitoring, alerts and the response.

Every prediction statistic comes from the real model on real inputs: the deployed model redacts
each prompt (the Python path, verified identical to the browser's by the parity checks) and the
event carries the same statistics the browser sends. Only latency is synthetic (the browser's
latency cannot be measured from Python): a log-normal per window around a WebGL-like median, or a
CPU-fallback median.

    Days 1-4  normal       validation prompts, WebGL                      -> no alert
    Days 5-6  drift        half the prompts are French-Canadian (synthetic,
                           out of the training distribution)              -> drift alerts
    Day 7     degradation  most clients fall back to the CPU backend      -> latency alert

    uv run python -m src.monitoring.simulate --model e2
"""

from __future__ import annotations

import json
import random
import unicodedata
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

from src.monitoring.profile import REFERENCE_FILE, profile, reference_events

FIRST = ["Marie", "Jean-François", "Geneviève", "Étienne", "Chloé", "Mathieu", "Émilie", "Gabriel"]
LAST = ["Tremblay", "Gagnon", "Roy", "Côté", "Bouchard", "Gauthier", "Lavoie", "Bélanger"]
STREETS = ["rue Saint-Denis", "boulevard René-Lévesque", "avenue du Parc", "rue Sherbrooke Est"]
CITIES = [("Montréal", "H2X"), ("Québec", "G1R"), ("Laval", "H7N"), ("Gatineau", "J8Y")]
MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août"]
TEMPLATES = [
    "Bonjour, je m'appelle {first} {last}. Mon NAS est {nas} et j'habite au {num} {street}, "
    "{city} (Québec) {postal}. Pouvez-vous m'aider à remplir ma déclaration de revenus?",
    "Salut! C'est {first}, tu peux me rappeler au {phone}? Mon courriel: {email}. Merci!",
    "Rédige une lettre à mon propriétaire. Je suis {first} {last}, né le {day} {month} {year}, "
    "locataire au {num} {street}, {city} {postal}.",
    "Mon numéro d'assurance maladie est {ramq} et mon médecin est la Dre {last}. "
    "Je souffre d'asthme depuis {year}.",
    "Traduis en anglais : « {first} {last} travaille comme infirmière à {city}, "
    "téléphone {phone}, courriel {email}. »",
    "Peux-tu vérifier ce virement? Compte {account}, transit {transit}, au nom de {first} {last}.",
]


def _ascii(name: str) -> str:
    return unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()


def french_prompts(n: int, seed: int = 0) -> list[str]:
    """Synthetic French-Canadian prompts with Canadian PII formats (NAS, postal codes, RAMQ)."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        first, last = rng.choice(FIRST), rng.choice(LAST)
        city, fsa = rng.choice(CITIES)
        values = {
            "first": first,
            "last": last,
            "nas": f"{rng.randint(100, 999)} {rng.randint(100, 999)} {rng.randint(100, 999)}",
            "num": rng.randint(10, 9999),
            "street": rng.choice(STREETS),
            "city": city,
            "postal": f"{fsa} {rng.randint(1, 9)}{rng.choice('ABCEGHJKLMNPRSTVXY')}"
            f"{rng.randint(1, 9)}",
            "phone": f"{rng.choice([514, 438, 418, 819])}-{rng.randint(200, 999)}-"
            f"{rng.randint(1000, 9999)}",
            "email": f"{_ascii(first)}.{_ascii(last)}@videotron.ca",
            "day": rng.randint(1, 28),
            "month": rng.choice(MONTHS),
            "year": rng.randint(1950, 2005),
            "ramq": f"{last[:3].upper()}{first[0]}{rng.randint(10000000, 99999999)}",
            "account": rng.randint(1000000, 9999999),
            "transit": f"{rng.randint(10000, 99999)}-{rng.randint(100, 999)}",
        }
        out.append(rng.choice(TEMPLATES).format(**values))
    return out


def _latency(rng: np.random.Generator, n_windows: int, backend: str) -> float:
    median = 900.0 if backend == "cpu" else 45.0  # ms per 512-char window
    return round(float(rng.lognormal(np.log(median), 0.35)) * max(n_windows, 1), 1)


def simulate_week(tagger, model_version: str, normal_texts: list[str], seed: int = 0) -> list[dict]:
    """Telemetry events for 7 simulated days (see module docstring)."""
    rng = np.random.default_rng(seed)
    pool = list(normal_texts)
    french = french_prompts(200, seed)
    start = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
    plan = [("normal", 0.0, 0.0)] * 4 + [("drift", 0.5, 0.0)] * 2 + [("degradation", 0.0, 0.7)]
    per_day = 60
    events: list[dict] = []
    cursor = 0
    for day, (_phase, french_share, cpu_share) in enumerate(plan):
        n_french = int(per_day * french_share)
        texts = pool[cursor : cursor + per_day - n_french] + french[:n_french]
        cursor += per_day - n_french
        french = french[n_french:]
        rng.shuffle(texts)
        for i, ev in enumerate(reference_events(tagger, texts, model_version)):
            backend = "cpu" if rng.random() < cpu_share else "webgl"
            ts = start + timedelta(days=day, minutes=10 * i)
            events.append(
                {
                    "received_at": ts.isoformat(timespec="milliseconds"),
                    "schema_version": 1,
                    "backend": backend,
                    "latency_ms": _latency(rng, ev["n_windows"], backend),
                    "threshold": tagger.threshold,
                    "word_snap": tagger.word_snap,
                    **ev,
                }
            )
        # a few invalid inputs every day (empty prompts)
        for k in range(int(rng.integers(0, 2)) + 1):
            ts = start + timedelta(days=day, hours=12, minutes=k)
            events.append(
                {
                    "received_at": ts.isoformat(timespec="milliseconds"),
                    "schema_version": 1,
                    "event": "error",
                    "model_version": model_version,
                    "backend": "webgl",
                    "n_chars": 0,
                    "error_code": "EMPTY_INPUT",
                }
            )
    return sorted(events, key=lambda e: e["received_at"])


def load_reference(web_model_dir: Path) -> dict | None:
    path = web_model_dir / REFERENCE_FILE
    return json.loads(path.read_text()) if path.exists() else None


def build_reference(tagger, texts: list[str], model_version: str) -> dict:
    """Reference profile, plus per-document counts (no text) for bootstrap thresholds."""
    events = reference_events(tagger, texts, model_version)
    ref = profile(events)
    ref["model_version"] = model_version
    ref["docs"] = [
        {k: e[k] for k in ("n_chars", "n_spans", "low_conf_spans", "label_counts")} for e in events
    ]
    return ref


def deployed_decoding(tagger, web_model_dir: Path) -> dict:
    """Decode like the deployed browser bundle: ``export-web DECODE=best`` ships tuned settings
    that differ from the trained model's. The reference profile stored with the bundle was built
    with them, so simulated traffic must be too, or every day looks like drift."""
    path = web_model_dir / "preprocessing.json"
    if path.exists():
        decode = json.loads(path.read_text())["decode"]
        tagger.threshold = float(decode["threshold"])
        tagger.word_snap = bool(decode["word_snap"])
    return {"threshold": tagger.threshold, "word_snap": tagger.word_snap}


def main(argv: list[str] | None = None) -> None:
    import argparse

    from src.config import load_config, resolve_path
    from src.models.predict import KerasTagger, find_model_dir
    from src.monitoring.report import build_report, write_report
    from src.monitoring.telemetry import TelemetryStore, validate_event
    from src.serving.export_tfjs import validation_texts

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--model", default=None, help="model version or experiment prefix")
    args = parser.parse_args(argv)
    cfg = load_config()
    mon = cfg.get("monitoring", {})
    artifacts = resolve_path(cfg["artifacts"]["dir"])
    model_dir = find_model_dir(artifacts / "models", args.model)
    tagger = KerasTagger.load(model_dir)
    version = model_dir.name
    web_dir = artifacts / "web_models" / version
    deployed_decoding(tagger, web_dir)

    reference = load_reference(web_dir)
    if reference is None:
        print(f"No exported reference for {version}; computing it (run export-web to store it)")
        reference = build_reference(
            tagger,
            validation_texts(cfg, mon.get("reference_docs", 1000), include_longest=False),
            version,
        )
    texts = validation_texts(cfg, 400, seed=1, include_longest=False)
    events = simulate_week(tagger, version, texts)
    for e in events:  # the simulated events satisfy the same schema as live ones
        validate_event({k: v for k, v in e.items() if k != "received_at"})
    path = resolve_path(mon.get("simulated_telemetry_path", "artifacts/telemetry/simulated.jsonl"))
    path.unlink(missing_ok=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(e) + "\n" for e in events))

    report = build_report(
        TelemetryStore(path).read(), {version: reference}, mon.get("thresholds", {})
    )
    out = write_report(
        report,
        resolve_path(mon.get("report_dir", "reports/monitoring")),
        "simulated_incident",
        f"Monitoring report: simulated production week ({version})",
    )
    alerts = {d["window"]: [a["signal"] for a in d["alerts"]] for d in report["windows"]}
    print(json.dumps({"telemetry": str(path), **out, "alerts": alerts}, indent=2))


if __name__ == "__main__":
    main()
