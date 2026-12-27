# Reports

Architecture diagram and evidence. The final project report is in [`docs/`](../docs/) ([PDF](../docs/DTI%206302-Final%20Report-PII%20Redaction.pdf)).

- `validation/` – data-validation reports written by the pipeline (`make data` / `make validate`):
  `raw_validation.*` (Hugging Face data as downloaded) and `processed_validation.*` (clean splits).
  JSON for machines, Markdown for review. Regenerated on every run.
- `baseline/` – regex baseline evaluation on validation (`make baseline`): Markdown report,
  per-label CSV, and a JSON summary with the MLflow run id, `data_version` and git commit.
- `experiments/` – Keras tagger evaluations on validation (`make train` / `make experiments`), one
  set of files per experiment, same format as `baseline/`, plus the decoding sweep
  (`*_decode_sweep.{png,csv}`), the loss per epoch (`*_loss_curve.png`, `*_epoch_history.csv`)
  and `comparison.{md,csv}` (every model side by side).
- `figures/` – figures for the report. `web_redaction_*.png` are screenshots of the redaction page running the
  selected model (sample prompts, tuned decoding).

MLflow (`make mlflow`) holds the full run history; these files are the reviewable snapshot.
