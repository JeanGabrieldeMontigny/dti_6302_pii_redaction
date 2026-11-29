"""Recall on PII values the model never saw in training ("unseen-value" slice).

Nemotron-PII reuses specific values (addresses, passwords, user names, phone and card numbers)
across personas: ~14% of validation documents share at least one value with a training document of
a *different* uid. The uid-grouped split cannot remove this, so a learned model could score well by
memorising values instead of learning what PII looks like. This module splits gold entities into
``seen`` (their normalised value occurs as a PII span anywhere in the training split, with any
label) and ``unseen``, and reports detection recall for each, overall and per label.

**Label mix:** the raw ``seen`` / ``unseen`` recalls are not comparable on their own. Reused
values are mostly names, companies and dates (hard), while unseen values are mostly structured
identifiers (easy), so even the regex baseline, which cannot memorise anything, has a *higher* raw
unseen recall. ``adjusted`` therefore re-weights the per-label seen and unseen recalls by the same
weights (each label's total support), over labels with at least ``MIN_ADJUST_SUPPORT`` seen and
unseen entities. ``adjusted.gap`` (seen - unseen) is the memorisation effect, label mix held fixed.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence

from src.data.schema import Span
from src.models.metrics import _covered, _merge

MIN_LABEL_SUPPORT = 50  # per-label report rows need this many seen and unseen entities
MIN_ADJUST_SUPPORT = 20  # labels entering the label-mix-adjusted comparison need this many of each


def normalise(value: str) -> str:
    """Case- and whitespace-insensitive key, so 'Spanish ' and 'spanish' count as the same value."""
    return " ".join(value.split()).casefold()


def span_values(texts: Iterable[str], spans: Iterable[Sequence[Span]]) -> set[str]:
    """Every normalised span value in a split (offsets are the source of truth, not span text)."""
    return {
        normalise(text[s["start"] : s["end"]])
        for text, doc in zip(texts, spans, strict=True)
        for s in doc
    }


def unseen_value_recall(
    texts: Sequence[str],
    golds: Sequence[Sequence[Span]],
    preds: Sequence[Sequence[Span]],
    train_values: set[str],
    min_coverage: float = 1.0,
) -> dict:
    """Detection recall for gold entities whose value is / is not in ``train_values``.

    Uses the same detection rule as ``SpanMetrics``: an entity is detected when at least
    ``min_coverage`` of its characters are covered by predicted spans of any type.
    """
    support: Counter = Counter()  # (group, label) -> entities
    detected: Counter = Counter()
    for text, gold, pred in zip(texts, golds, preds, strict=True):
        pred_merged = _merge((p["start"], p["end"]) for p in pred)
        for g in gold:
            group = "seen" if normalise(text[g["start"] : g["end"]]) in train_values else "unseen"
            key = (group, g["label"])
            support[key] += 1
            covered = _covered(g["start"], g["end"], pred_merged)
            if covered and covered / (g["end"] - g["start"]) >= min_coverage:
                detected[key] += 1

    def _group(group: str) -> dict:
        n = sum(v for (gr, _), v in support.items() if gr == group)
        d = sum(v for (gr, _), v in detected.items() if gr == group)
        return {"support": n, "detection_recall": d / n if n else None}

    labels = sorted({label for _, label in support})
    per_label = {}
    for label in labels:
        row = {}
        for group in ("seen", "unseen"):
            n = support[(group, label)]
            row[group] = {
                "support": n,
                "detection_recall": detected[(group, label)] / n if n else None,
            }
        per_label[label] = row

    total = sum(support.values())
    unseen = _group("unseen")
    return {
        "seen": _group("seen"),
        "unseen": unseen,
        "unseen_share": unseen["support"] / total if total else None,
        "adjusted": _label_adjusted(per_label),
        "per_label": per_label,
    }


def _label_adjusted(per_label: dict, min_support: int = MIN_ADJUST_SUPPORT) -> dict:
    """Seen and unseen recall with the same label weights (total support), see module docstring."""
    rows = [
        (r["seen"]["support"] + r["unseen"]["support"], r)
        for r in per_label.values()
        if r["seen"]["support"] >= min_support and r["unseen"]["support"] >= min_support
    ]
    weight = sum(w for w, _ in rows)
    if not weight:
        return {"seen": None, "unseen": None, "gap": None, "labels": 0, "coverage": 0.0}
    seen = sum(w * r["seen"]["detection_recall"] for w, r in rows) / weight
    unseen = sum(w * r["unseen"]["detection_recall"] for w, r in rows) / weight
    total = sum(r["seen"]["support"] + r["unseen"]["support"] for r in per_label.values())
    return {
        "seen": seen,
        "unseen": unseen,
        "gap": seen - unseen,
        "labels": len(rows),
        "coverage": weight / total,  # share of all entities whose label is included
    }


def render_markdown(result: dict, min_support: int = MIN_LABEL_SUPPORT) -> str:
    """Markdown section for the evaluation report."""

    def fmt(x):
        return "-" if x is None else f"{x:.3f}"

    seen, unseen, adj = result["seen"], result["unseen"], result["adjusted"]
    lines = [
        "## Slice: value seen in training",
        "",
        "An entity is *seen* when its value (case/whitespace-insensitive) occurs as a PII span in",
        "the training split. In production almost every value is unseen.",
        "",
        "| Group | Entities | Detection recall | Label-mix adjusted |",
        "| --- | ---: | ---: | ---: |",
        f"| seen | {seen['support']} | {fmt(seen['detection_recall'])} | {fmt(adj['seen'])} |",
        f"| unseen | {unseen['support']} | {fmt(unseen['detection_recall'])} "
        f"| {fmt(adj['unseen'])} |",
        "",
        f"Unseen share of entities: {fmt(result['unseen_share'])}. The raw recalls mix different",
        "labels (reused values are mostly names, companies and dates; unseen ones mostly IDs).",
        "The adjusted column weights both groups' per-label recall by each label's total support,",
        f"over the {adj['labels']} labels with at least {MIN_ADJUST_SUPPORT} entities per group",
        f"({fmt(adj['coverage'])} of entities). **Memorisation gap** (adjusted seen - unseen): "
        + ("-" if adj["gap"] is None else f"**{adj['gap']:+.3f}**")
        + ".",
        "",
        f"Per label (labels with at least {min_support} seen and {min_support} unseen entities, "
        "largest recall gap first):",
        "",
        "| Label | Seen | Seen recall | Unseen | Unseen recall | Gap |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    rows = []
    for label, r in result["per_label"].items():
        s, u = r["seen"], r["unseen"]
        if s["support"] >= min_support and u["support"] >= min_support:
            gap = s["detection_recall"] - u["detection_recall"]
            rows.append((gap, label, s, u))
    for gap, label, s, u in sorted(rows, key=lambda r: (-r[0], r[1])):
        lines.append(
            f"| {label} | {s['support']} | {fmt(s['detection_recall'])} | {u['support']} "
            f"| {fmt(u['detection_recall'])} | {gap:+.3f} |"
        )
    return "\n".join(lines) + "\n"
