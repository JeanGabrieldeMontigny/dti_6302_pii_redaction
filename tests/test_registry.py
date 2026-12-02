"""promote: only evidence reaches the registry, and champion points at the promoted version."""

import json

import mlflow
import pytest

from pipelines import steps


def _setup(tmp_path, monkeypatch, git_dirty="false"):
    models = tmp_path / "artifacts" / "models"
    model_dir = models / "e2_dilated_cnn-abcd1234"
    model_dir.mkdir(parents=True)
    (model_dir / "preprocessing.json").write_text("{}")
    (model_dir / "model.keras").write_text("")
    (model_dir / "model_card.json").write_text(
        json.dumps(
            {
                "model_version": model_dir.name,
                "mlflow_run_id": "",
                "data_version": "dv1",
                "git_commit": "abc1234",
                "git_dirty": git_dirty,
                "architecture": {"name": "e2_dilated_cnn"},
            }
        )
    )
    evaluation = tmp_path / "evaluation"
    evaluation.mkdir()
    (evaluation / "e2_dilated_cnn_best_decode_validation.json").write_text(
        json.dumps(
            {
                "model_version": model_dir.name,
                "decode_threshold": 0.05,
                "decode_word_snap": True,
                "detection_recall": 0.98521,
                "char_precision": 0.8672,
                "type_macro_f1": 0.977,
                "unseen_recall_adjusted": 0.937,
                "memorisation_gap": 0.03,
            }
        )
    )
    deployment = tmp_path / "deployment"
    deployment.mkdir()
    (deployment / f"latency_{model_dir.name}.json").write_text(
        json.dumps({"settings": {"gpu": {"p95_ms": 17.6}, "software": {"p95_ms": 210.2}}})
    )
    uri = f"sqlite:///{tmp_path / 'mlflow.db'}"
    # the training run the registered version points at (explicit client: no global MLflow state)
    client = mlflow.MlflowClient(tracking_uri=uri)
    run = client.create_run(client.create_experiment("pii"))
    card = json.loads((model_dir / "model_card.json").read_text())
    card["mlflow_run_id"] = run.info.run_id
    (model_dir / "model_card.json").write_text(json.dumps(card))

    monkeypatch.setattr(steps, "data_version", lambda cfg: "dv1")
    monkeypatch.setattr(steps, "resolve_path", lambda p: tmp_path / p)
    cfg = {
        "artifacts": {"dir": "artifacts"},
        "model": {"name": "e2_dilated_cnn"},
        "evaluation": {"final_report_dir": "evaluation", "latency_dir": "deployment"},
        "tracking": {"tracking_uri": uri},
    }
    return cfg, run.info.run_id


def test_promote_registers_and_aliases_the_champion(tmp_path, monkeypatch):
    cfg, run_id = _setup(tmp_path, monkeypatch)
    record = steps.promote(cfg, model="e2", decode="best")
    assert record["registry_version"] == 1
    assert record["decode"] == {"threshold": 0.05, "word_snap": True}
    assert record["validation"]["detection_recall"] == 0.9852
    assert record["browser_p95_software_ms"] == 210.2

    client = mlflow.MlflowClient(tracking_uri=cfg["tracking"]["tracking_uri"])
    champion = client.get_model_version_by_alias(steps.REGISTERED_MODEL, steps.CHAMPION_ALIAS)
    assert champion.run_id == run_id and champion.tags["decode_threshold"] == "0.05"
    saved = json.loads((tmp_path / "reports" / "registry" / "champion.json").read_text())
    assert saved["model_version"] == "e2_dilated_cnn-abcd1234"

    # promoting the same model again updates that version instead of adding one
    assert steps.promote(cfg, model="e2", decode="best")["registry_version"] == 1


def test_promote_refuses_non_evidence(tmp_path, monkeypatch):
    cfg, _ = _setup(tmp_path, monkeypatch, git_dirty="true")
    with pytest.raises(RuntimeError, match="uncommitted"):
        steps.promote(cfg, model="e2", decode="best")


def test_promote_needs_an_evaluation_of_that_decoding(tmp_path, monkeypatch):
    cfg, _ = _setup(tmp_path, monkeypatch)
    with pytest.raises(FileNotFoundError, match="run evaluate"):
        steps.promote(cfg, model="e2")  # configured decoding was never evaluated
