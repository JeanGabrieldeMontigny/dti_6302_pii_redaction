"""Airflow run evidence: read from a metadata DB, rendered without machine-specific paths."""

import json
import sqlite3

from pipelines.run_report import load_run, render_markdown
from src.config import PROJECT_ROOT


def _db(path):
    con = sqlite3.connect(path)
    con.executescript(
        """
        create table dag_run (id integer primary key, dag_id text, run_id text, state text,
            run_type text, conf text, start_date text, end_date text);
        create table task_instance (id text primary key, dag_id text, run_id text, task_id text,
            state text, try_number int, max_tries int, duration real, start_date text,
            end_date text);
        create table xcom_v2 (id integer primary key, task_instance_id text, key text,
            value text);
        """
    )
    con.execute(
        "insert into dag_run values (1, 'pii_redaction_pipeline', 'manual__1', 'success', "
        "'manual', ?, 's', 'e')",
        [json.dumps({"config": "configs/experiments/e1_small_cnn_subset.yaml"})],
    )
    for i, (task, tries) in enumerate((("train", 1), ("ingest", 3))):
        con.execute(
            "insert into task_instance values (?, 'pii_redaction_pipeline', 'manual__1', ?, "
            "'success', 1, ?, 2.5, 's', 'e')",
            [f"t{i}", task, tries],
        )
    raw = json.dumps({"raw_dir": f"{PROJECT_ROOT}/data/raw", "revision": "b70ffaf"})
    con.execute("insert into xcom_v2 values (1, 't1', 'return_value', ?)", [raw])
    con.execute("insert into xcom_v2 values (2, 't1', 'raw_dir', '\"x\"')")
    con.commit()
    con.close()


def test_run_report_lists_tasks_in_dag_order_without_absolute_paths(tmp_path):
    db = tmp_path / "airflow.db"
    _db(db)
    data = load_run(db)
    assert data["outputs"]["ingest"]["raw_dir"] == "data/raw"  # relative to the repository
    md = render_markdown(data)
    assert md.index("`ingest`") < md.index("`train`")  # DAG order, not insertion order
    assert "| `ingest` | - | success | 1 | 3 |" in md
    assert "e1_small_cnn_subset.yaml" in md and "**success**" in md
    assert str(PROJECT_ROOT) not in md
