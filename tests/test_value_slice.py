"""Unseen-value slice: recall on PII values that never occur in the training split."""

from src.models.value_slice import normalise, render_markdown, span_values, unseen_value_recall


def _span(text, value, label):
    start = text.index(value)
    return {"start": start, "end": start + len(value), "label": label}


def test_values_are_normalised_by_case_and_whitespace():
    assert normalise("  Spanish\n Speaker ") == normalise("spanish speaker")
    train_text = "Call Maria at 555-0100"
    values = span_values(
        [train_text],
        [[_span(train_text, "Maria", "first_name"), _span(train_text, "555-0100", "phone_number")]],
    )
    assert values == {"maria", "555-0100"}


def test_recall_is_split_by_seen_and_unseen_values():
    text = "MARIA and Olga, phone 555-0100"
    gold = [
        _span(text, "MARIA", "first_name"),  # seen (case-insensitive), detected
        _span(text, "Olga", "first_name"),  # unseen, missed
        _span(text, "555-0100", "phone_number"),  # seen, only partly covered -> missed
    ]
    pred = [_span(text, "MARIA", "last_name"), {"start": 22, "end": 25, "label": "phone_number"}]
    result = unseen_value_recall([text], [gold], [pred], {"maria", "555-0100"})

    assert result["seen"] == {"support": 2, "detection_recall": 0.5}  # type is irrelevant
    assert result["unseen"] == {"support": 1, "detection_recall": 0.0}
    assert result["unseen_share"] == 1 / 3
    assert result["per_label"]["first_name"]["unseen"]["support"] == 1
    assert result["per_label"]["phone_number"]["unseen"] == {"support": 0, "detection_recall": None}


def test_partial_coverage_counts_with_lower_min_coverage():
    text = "phone 555-0100"
    gold = [_span(text, "555-0100", "phone_number")]
    pred = [{"start": 6, "end": 10, "label": "phone_number"}]
    assert (
        unseen_value_recall([text], [gold], [pred], set(), 0.5)["unseen"]["detection_recall"] == 1
    )


def test_adjusted_recall_removes_the_label_mix_effect():
    """Seen values are mostly hard names, unseen ones mostly easy IDs: raw unseen recall looks
    better, yet per label the model does worse on unseen values (memorisation)."""
    texts, golds, preds, seen = [], [], [], set()

    def add(label, value, is_seen, detected):
        text = f"x {value} y"
        span = _span(text, value, label)
        texts.append(text)
        golds.append([span])
        preds.append([span] if detected else [])
        if is_seen:
            seen.add(normalise(value))

    # name: 80 seen (50% detected), 20 unseen (25% detected)
    for i in range(80):
        add("first_name", f"seen{i}", True, i % 2 == 0)
    for i in range(20):
        add("first_name", f"new{i}", False, i % 4 == 0)
    # id: 20 seen (100% detected), 80 unseen (90% detected)
    for i in range(20):
        add("customer_id", f"ID{i:04d}", True, True)
    for i in range(80):
        add("customer_id", f"NEW{i:04d}", False, i % 10 != 0)

    r = unseen_value_recall(texts, golds, preds, seen)
    assert r["unseen"]["detection_recall"] > r["seen"]["detection_recall"]  # misleading raw view
    adj = r["adjusted"]
    assert adj["labels"] == 2 and adj["coverage"] == 1.0
    assert adj["seen"] == (100 * 0.5 + 100 * 1.0) / 200
    assert adj["unseen"] == (100 * 0.25 + 100 * 0.9) / 200
    assert adj["gap"] > 0  # the memorisation effect, label mix held fixed


def test_adjusted_is_empty_without_enough_support():
    text = "phone 555-0100"
    r = unseen_value_recall([text], [[_span(text, "555-0100", "phone_number")]], [[]], set())
    assert r["adjusted"] == {
        "seen": None,
        "unseen": None,
        "gap": None,
        "labels": 0,
        "coverage": 0.0,
    }
    assert "Memorisation gap** (adjusted seen - unseen): -." in render_markdown(r)


def test_markdown_lists_labels_with_enough_support_by_gap():
    result = {
        "seen": {"support": 200, "detection_recall": 0.9},
        "unseen": {"support": 100, "detection_recall": 0.6},
        "unseen_share": 1 / 3,
        "adjusted": {"seen": 0.9, "unseen": 0.5, "gap": 0.4, "labels": 1, "coverage": 0.53},
        "per_label": {
            "city": {
                "seen": {"support": 100, "detection_recall": 1.0},
                "unseen": {"support": 60, "detection_recall": 0.5},
            },
            "email": {
                "seen": {"support": 100, "detection_recall": 0.8},
                "unseen": {"support": 40, "detection_recall": 0.75},  # below min support
            },
        },
    }
    md = render_markdown(result)
    assert "| unseen | 100 | 0.600 |" in md
    assert "| city | 100 | 1.000 | 60 | 0.500 | +0.500 |" in md
    assert "| email |" not in md
