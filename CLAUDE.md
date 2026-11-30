# CLAUDE.md

Context for Claude Code sessions on this repository. Commands and outputs are documented in
[`docs/HOW_TO_RUN.md`](docs/HOW_TO_RUN.md). This file covers what the code doesn't say: goals,
constraints, conventions, and where the project stands.

## Project

DTI 6302 (MLOps) course project by Andrei Sburlan and Jean-Gabriel de Montigny. A character-level
Keras model detects PII in LLM prompts **on the user's device (in the browser)** and redacts it
before the prompt reaches the provider. Dataset: NVIDIA Nemotron-PII (Hugging Face, pinned
revision).

**Final deliverable:** an 8-minute presentation, then a **12-minute live demo on Zoom**. The demo
is the most important part, so features should be demoable within that time. Because it's on
Zoom, an offline / "turn Wi-Fi off" demo is not an option, so don't build the demo around it.

The detailed plan (rubric mapping, demo script, experiment list, work plan) is
`docs/IMPLEMENTATION_PLAN.md`. It is **gitignored on purpose**: keep it out of commits. It may not
exist on every machine.

## Conventions

- **Never add `Co-Authored-By` or any Claude attribution** to commits or PR descriptions.
- Commit and push only when asked. Work on a branch, not `main`. Group commits by topic, each
  passing lint and tests.
- `src/data/schema.py`, `src/data/split.py` and `src/data/preprocess.py` are hashed into
  `data_version`. Any byte change, including formatting, creates a new data version, so they are
  excluded from `ruff format`. Don't reformat them; change them only deliberately.
- **Evidence runs come from a clean commit.** Runs with uncommitted changes are tagged
  `git_dirty=true` and `compare` marks them as not evidence. Changes under `reports/` don't
  count (they are outputs; tagged separately as `git_dirty_reports`). This rule was added after
  E2's Mac run started one minute after E1 rewrote its reports and got tagged dirty. Trial runs overwrite
  `reports/experiments/<experiment>_*`: restore them with `git checkout reports/` afterwards.
- `reports/` is committed evidence. `data/`, `artifacts/` (models, checkpoints), `mlflow.db` and
  `mlartifacts/` are local and never committed.
- CI: pull requests run lint + `make test-fast` (`pytest -m "not web"`). Merges to main also
  run the `web` tests (Node/TF.js parity, Chromium) with `REQUIRE_WEB_TESTS=1`, and build and
  smoke-test the web Docker image. New tests needing Node.js or a browser use
  `tests/web_tools.py:web_test`.
- Before committing, run lint and tests (`make lint test`, or `scripts\run.cmd lint` / `test` on
  Windows). Pre-commit hooks (`make hooks`) need Git 2.31 or newer.
- Each experiment config in `configs/experiments/` `extends: ../default.yaml`, and its
  `model.name` must equal the file name (a test enforces this).

## How the pieces fit

- Input is Unicode code points, so there is no tokenizer and Python and JavaScript offsets
  agree. The vocabulary is fit on training data only: PAD=0, UNK=1.
- Labels are per-character BIO tags: 0=O, then B/I per label (55 labels, 111 tags).
- Documents are cut into windows of 512 characters with stride 384. Each character takes the
  prediction of the window where it is most central.
- **Decoding:** redact a character when 1 − P(O) ≥ threshold. Optional word snap extends partial
  redactions to whole words. The decoding settings live in `preprocessing.json`, not in the
  model.
- **Models:** `cnn_small`, `dilated_cnn` and `dilated_birnn` (dilated CNN + Bidirectional
  GRU/LSTM) in `src/models/keras_tagger.py`. Use only layers that the TF.js exporter maps.
- **A trained model** is `artifacts/models/<model_version>/` holding `model.keras`,
  `preprocessing.json` (everything inference needs) and `model_card.json`.
  `model_version` = `<experiment>-<first 8 chars of the MLflow run id>`.
- **Pipeline** (`pipelines/steps.py`): ingest → validate_raw → preprocess → validate_processed
  → evaluate_baseline + train.
  - Steps run on request: `decode_sweep`, `epoch_history`, `compare`, `evaluate`.
  - `evaluate` (`make evaluate MODEL=... SPLIT=... DECODE=best`) logs a separate MLflow run per
    evaluation and writes `reports/evaluation/`. It adds the unseen-value slice: recall on
    values that never occur in train. The raw seen/unseen recalls are confounded by label mix,
    so cite the label-mix-adjusted `memorisation_gap`, with the regex baseline as the
    no-memorisation reference.
  - The same steps run as an Airflow DAG (`pipelines/dags/`, natively or in Docker).
- **Tracking:** MLflow (local SQLite store `mlflow.db`) records params, metrics, per-epoch
  losses, artifacts, git commit and dirty flag, `data_version` and hardware.
- **Pause/resume:** an interrupted `train` resumes from its last completed epoch, in the same
  MLflow run.
- **Progress:** `make status` shows the epoch and ETA of a running training.
- **Browser export:** `make export-web MODEL=...` (`src/serving/export_tfjs.py`, our own
  exporter: the `tensorflowjs` pip package conflicts with TF 2.21). It writes a TF.js layers
  model to `artifacts/web_models/<model_version>/`, then `web/scripts/parity.mjs` checks that
  TF.js reproduces Keras' probabilities. Passes for both architectures (max diff ~1e-6). The
  pure-JS CPU backend takes ~0.45 s per 512-character window for the dilated CNN, so the
  browser needs the WebGL/WebGPU or WASM backend to meet the latency goal.
- **Web app:** `make serve MODEL=...` (`src/serving/server.py`, stdlib) serves `web/` (plain ES
  modules, no build step; TF.js via an import map from `web/node_modules`) and the exported
  bundle, and collects telemetry. `web/src/redactor.js` is the JS port of the inference path.
  Keep it in sync with the Python code: `e2e_parity.mjs` fails on any difference. Telemetry
  must stay text-free: the schema in `src/monitoring/telemetry.py` is closed.
- **Monitoring:** `src/monitoring/` (`telemetry.py` schema, `profile.py` signals,
  `report.py` alerts + actions, `simulate.py` simulated week). Prediction-signal limits are
  bootstrapped from the reference's per-document counts (fixed limits fired on normal days).
  UNK rate barely moves for French (accents are in the vocabulary): it catches new scripts, not
  new Latin-alphabet languages.
- **Architecture diagram:** Mermaid source in README (Architecture). `reports/figures/architecture.png`
  is a render of it (mermaid 11 in headless Chromium): re-render after editing the diagram.
- **Web app in Docker:** `docker/web.Dockerfile` (compose service `web`, profile `web`;
  `make web-docker-up MODEL=...`). No Python packages: anything the serving path imports must
  be COPY'd explicitly, and `test_web_image_files_are_enough_without_packages` enforces it.
  Verified on the Mac (Docker Desktop 29.9): 212 MB, healthy, browser smoke test passes against
  the container, and telemetry lands in the host's `artifacts/telemetry/`. Still to try on
  Windows.
- **Docker:**
  - Airflow (`airflow-docker-*` targets) logs to a separate MLflow store, UI on port 5001.
  - GPU training (`train-gpu`, NVIDIA only, Windows/Linux) is ~1.5× faster than CPU for E2.
    Speeding it up further is not investigated.

## Status (end of November 2026, branch `cp3-keras-baseline`)

Validation results (detection recall is the primary metric; char precision measures
over-redaction):

| Run | Recall | Char precision | Macro-F1 | Notes |
| --- | --- | --- | --- | --- |
| E0 regex | 0.329 | 0.993 | 0.378 | beats E2 only on ipv4 |
| E1 small CNN, 10% data, 3 epochs | 0.545 | 0.945 | 0.584 | ~30 s on CPU |
| E2 dilated CNN, full data | 0.949 | 0.985 | 0.981 | 2 h on CPU, 10 epochs, best epoch 8 |

- **E2 weak labels:** occupation (0.41) and age (0.77).
- **Decoding sweep:** E2's best setting is threshold 0.1 with word snap: recall 0.981 at
  precision 0.916. That threshold is the edge of the swept grid.
- **French-Canadian prompts:** E2 redacts the SIN and the postal code, but labels "Bonjour" as a
  last name and the postal code as a licence plate. This is a good drift example for the demo.
- Results differ slightly across OS and hardware (floating-point kernels). Compare runs trained on
  the same machine.

Not done yet, roughly in plan order:

- E3: E2 + BiGRU (`configs/experiments/e3_dilated_bigru.yaml`, arch `dilated_birnn`). The
  export was checked first: TF.js only implements `GRU(reset_after=False)`, so the architecture
  builds that (no cuDNN on NVIDIA). BiGRU and BiLSTM both pass parity. Training is still to do.
- E4: recall-weighted loss + tuned threshold.
- Model selection and registry alias.
- Test-split evaluation.
- Monitoring evidence for the selected model: `make export-web MODEL=<final>` (stores the
  reference profile), then `make monitor-simulate MODEL=<final>` from a clean commit, commit
  `reports/monitoring/`.
- CI additions.

## Machines

The team develops on Windows (Git Bash / PowerShell; `scripts\run.cmd <task>` mirrors every
`make` target) and macOS (`make`). On a new machine:

- Run `make setup` then `make data`.
- Copy `artifacts/models/` for the reported models, or retrain.

See "Moving to another computer" in `docs/HOW_TO_RUN.md`.
