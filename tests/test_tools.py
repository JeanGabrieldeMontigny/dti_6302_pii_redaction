"""Decode sweep, comparison report, epoch history, progress/status, and the reference redactor."""

import json
from datetime import UTC, datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from pipelines.status import describe
from src.models.compare import build_comparison
from src.models.history import best_epoch, epoch_history, plot_loss_curves
from src.models.sweep import decode_sweep, recommend
from src.serving.redactor import RedactionError, Redactor

LABELS = ["first_name", "email"]


class FakeTagger:
    """Predicts 'Ann' as a name with high confidence and 'x' with low confidence."""

    name = "fake"
    labels = LABELS
    threshold, word_snap = 0.5, False

    def predict_probs(self, texts):
        for text in texts:
            p = np.zeros((len(text), 5), dtype=np.float32)
            p[:, 0] = 1.0
            for i, ch in enumerate(text):
                if ch in "Ann":
                    p[i] = [0.1, 0.9 if i == text.index("A") else 0.0, 0.0, 0, 0]
                    p[i, 2] = 0.0 if i == text.index("A") else 0.9
                if ch == "x":
                    p[i] = [0.7, 0.3, 0, 0, 0]
            yield p

    def predict_batch(self, texts, threshold=None, word_snap=None):
        from src.models.decode import decode

        t = self.threshold if threshold is None else threshold
        return [
            decode(x, p, LABELS, t, bool(word_snap))
            for x, p in zip(texts, self.predict_probs(texts), strict=True)
        ]


def test_decode_sweep_and_recommendation():
    df = pd.DataFrame(
        {
            "text": ["Hi Ann x"],
            "spans": [[{"start": 3, "end": 6, "label": "first_name"}]],
        }
    )
    table = decode_sweep(FakeTagger(), df, [0.2, 0.5], [False])
    low, high = table.set_index("threshold").loc[0.2], table.set_index("threshold").loc[0.5]
    assert low["detection_recall"] == high["detection_recall"] == 1.0
    assert low["char_precision"] < high["char_precision"] == 1.0  # 'x' redacted only at 0.2
    assert recommend(table, 0.9)["threshold"] == 0.5
    assert recommend(table, 1.1) is None


def _summary(d, name, recall, **extra):
    (d / f"{name}_validation.json").write_text(
        json.dumps(
            {
                "detection_recall": recall,
                "char_precision": 0.9,
                "char_recall": 0.8,
                "type_macro_f1": 0.5,
                "data_version": "v1",
                "git_dirty": "false",
                "git_commit": "abc",
                **extra,
            }
        )
    )
    pd.DataFrame(
        {"label": ["email", "city"], "support": [10, 5], "detection_recall": [recall, 0.0]}
    ).to_csv(d / f"{name}_validation_per_label.csv", index=False)


def test_comparison_report(tmp_path):
    base, exp = tmp_path / "baseline", tmp_path / "experiments"
    base.mkdir()
    exp.mkdir()
    _summary(base, "regex_baseline", 0.3)
    _summary(exp, "e1", 0.5, n_params=1000, decode_sweep_best=None)
    _summary(exp, "e2", 0.8, git_dirty="true")
    out = build_comparison(base, exp, "validation", 0.85)
    assert out["models"] == 3
    md = (exp / "comparison.md").read_text()
    assert "| regex_baseline |" in md and "| e2 |" in md
    assert "no: uncommitted code" in md  # e2 is flagged as not citable
    assert "**0.800**" in md  # best model per label is bolded
    table = pd.read_csv(exp / "comparison.csv")
    assert list(table["model"]) == ["regex_baseline", "e1", "e2"]
    assert "browser_p95_gpu_ms" not in table  # no latency measured: column dropped


def test_comparison_adds_browser_latency(tmp_path):
    exp, lat = tmp_path / "evaluation", tmp_path / "deployment"
    exp.mkdir()
    lat.mkdir()
    _summary(exp, "e1", 0.5, model_version="e1-abc")
    _summary(exp, "e2", 0.9, model_version="e2-def", train_git_dirty="true")
    _summary(exp, "regex_baseline", 0.3)
    (lat / "latency_e1-abc.json").write_text(
        json.dumps(
            {
                "model_version": "e1-abc",
                "settings": {"gpu": {"p95_ms": 11.2}, "software": {"p95_ms": 91.0}},
            }
        )
    )
    build_comparison(exp, exp, "validation", 0.85, out_dir=exp / "validation", latency_dir=lat)
    table = pd.read_csv(exp / "validation" / "comparison.csv").set_index("model")
    assert table.loc["e1", "browser_p95_gpu_ms"] == 11.2
    assert table.loc["e1", "browser_p95_sw_ms"] == 91.0
    assert pd.isna(table.loc["regex_baseline", "browser_p95_gpu_ms"])
    # a clean evaluation of a model trained from uncommitted code is not evidence
    assert table.loc["e2", "evidence"] == "no: model trained from uncommitted code"
    assert table.loc["e1", "evidence"] == "yes"
    assert "train_min" not in table  # columns empty for every model are dropped


def test_status_flags_stalled_runs():
    now = datetime(2026, 11, 27, 20, 0, tzinfo=UTC)
    state = {
        "run": "e2-abc",
        "status": "training",
        "epoch": 3,
        "epochs": 10,
        "step": 100,
        "steps": 400,
        "progress": 0.225,
        "loss": 0.03,
        "last_epoch": {"loss": 0.03, "val_loss": 0.031},
        "epoch_seconds": [600, 620],
        "eta_total_s": 4800,
        "eta_finish": "2026-11-27T21:20:00+00:00",
        "updated": (now - timedelta(seconds=30)).isoformat(),
    }
    text = describe(state, now)
    local = datetime(2026, 11, 27, 21, 20, tzinfo=UTC).astimezone().strftime("%H:%M")
    assert "epoch 3/10" in text and f"ETA: 1h20m (around {local})" in text
    assert "updated 0m30s ago" in text  # a UTC writer (container) and a local reader agree
    state["updated"] = (now - timedelta(hours=1)).isoformat()
    assert "NOT RUNNING" in describe(state, now)


def test_progress_reporter_writes_eta(tmp_path):
    import keras

    from src.models.train import progress_reporter

    path = tmp_path / "progress.json"
    model = keras.Sequential([keras.Input((2,)), keras.layers.Dense(1)])
    model.compile("sgd", "mse")
    x, y = np.zeros((32, 2)), np.zeros((32, 1))
    model.fit(x, y, epochs=2, batch_size=8, verbose=0, callbacks=[progress_reporter(path, "t")])
    state = json.loads(path.read_text())
    assert state["status"] == "finished" and state["epoch"] == 2 and state["epochs"] == 2
    assert state["progress"] == 1.0 and len(state["epoch_seconds"]) == 2


def test_redactor_contract():
    r = Redactor(FakeTagger(), "fake-1")
    out = r.redact("Hi Ann")
    assert out["redacted_text"] == "Hi [FIRST_NAME]"
    assert out["model_version"] == "fake-1" and out["offset_unit"] == "codepoint"
    assert out["spans"][0]["label"] == "first_name"
    for bad, code in [
        ("", "EMPTY_INPUT"),
        ("   ", "EMPTY_INPUT"),
        (42, "INVALID_TYPE"),
        ("a" * 20_001, "INPUT_TOO_LONG"),
    ]:
        with pytest.raises(RedactionError) as exc:
            r.redact(bad)
        assert exc.value.code == code


class FakeMlflowClient:
    """Metric history as MLflow returns it: unordered, with a re-logged epoch after a resume."""

    def __init__(self, metrics):
        self.metrics = metrics  # key -> [(step, value, timestamp)]

    def get_run(self, run_id):
        from types import SimpleNamespace

        data = SimpleNamespace(metrics={k: v[-1][1] for k, v in self.metrics.items()})
        return SimpleNamespace(data=data)

    def get_metric_history(self, run_id, key):
        from types import SimpleNamespace

        return [SimpleNamespace(step=s, value=v, timestamp=t) for s, v, t in self.metrics[key]]


def test_epoch_history_and_best_epoch(tmp_path):
    client = FakeMlflowClient(
        {
            "epoch.loss": [(1, 0.5, 20), (0, 0.9, 10), (2, 0.3, 30), (1, 0.45, 25)],
            "epoch.val_loss": [(0, 0.8, 10), (1, 0.4, 25), (2, 0.42, 30)],
            "validation.detection_recall": [(0, 0.9, 40)],  # not an epoch metric
        }
    )
    h = epoch_history(client, "run")
    assert list(h.columns) == ["epoch", "loss", "val_loss"]
    assert h["epoch"].tolist() == [1, 2, 3]
    assert h["loss"].tolist() == [0.9, 0.45, 0.3]  # the latest value of a re-logged epoch wins
    assert best_epoch(h) == 2
    plot_loss_curves(h, tmp_path / "curve.png", "test")
    assert (tmp_path / "curve.png").stat().st_size > 0


def test_epoch_history_empty_and_without_validation():
    assert epoch_history(FakeMlflowClient({}), "run").empty
    assert best_epoch(pd.DataFrame({"epoch": [1, 2], "loss": [0.5, 0.4]})) is None


def test_reports_record_a_portable_tracking_uri():
    from pipelines.steps import portable_uri
    from src.config import PROJECT_ROOT

    assert portable_uri(f"sqlite:///{PROJECT_ROOT.as_posix()}/mlflow.db") == "sqlite:///mlflow.db"
    assert portable_uri("sqlite:////state/mlflow/mlflow.db") == "sqlite:////state/mlflow/mlflow.db"
