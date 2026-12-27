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
  `mlartifacts/` are local and never committed. The selected model is shared as a GitHub
  Release (`src/serving/model_release.py`, `make fetch-model`), not in Git.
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
  - Steps run on request: `decode_sweep`, `epoch_history`, `compare`, `evaluate`, `promote`
    (MLflow registry `pii-redactor@champion`; refuses non-evidence).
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
- **Browser export:** `make export-web MODEL=... DECODE=best` (`src/serving/export_tfjs.py`, our
  own exporter: the `tensorflowjs` pip package conflicts with TF 2.21). `DECODE=best` puts the
  decode sweep's operating point into the bundle's `preprocessing.json`. The parity fixtures
  and the monitoring reference use it, and so does `monitor-simulate`. It writes a TF.js layers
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
  An alert needs a change that is both material (config limit) and beyond the bootstrap null,
  so each limit is the more lenient of the two (min for the lower spans limit).
  UNK rate barely moves for French (accents are in the vocabulary): it catches new scripts, not
  new Latin-alphabet languages.
- **Live dashboard:** `/monitor` in the web server (`web/monitor.html`, `web/src/monitor.js`,
  `GET /api/monitor` in `src/serving/server.py`) runs `report.py` over the collected telemetry
  in 5 / 15 / 60-minute or daily windows. `profile.py` and `report.py` must stay
  **standard-library only**: the web image has no packages, and the image test calls
  `/api/monitor` under `python -S`. NumPy is only imported lazily in `redaction_stats`.
  The server uses `report.DEFAULT_THRESHOLDS`, which a test keeps equal to the config.
  `PII_MONITOR_TOKEN` protects the API.
- **Architecture diagram:** Mermaid source in README (How it fits together). `reports/figures/architecture.png`
  is a render of it (`make diagram`: mermaid 11 in headless Chromium): re-render after editing
  the diagram.
- **Chat demo** (`/chat`): `web/chat.html` + `web/src/chat.js`; numbered
  placeholders (`[LAST_NAME_1]`) via `web/src/vault.js`, mapping kept only in the page; the
  server's `/api/chat` (`src/serving/llm.py`, stdlib) adds the system prompt + OpenRouter key
  from `.env` and re-streams SSE. Mobile-first layout (phone latency tests: `HOST=0.0.0.0`).
  LLM picker: server allowlist `OPENROUTER_MODELS` (browser may only choose from it).
  Reasoning is off by default (`reasoning.enabled=false`); models where it is mandatory
  (gpt-oss: HTTP 400) are remembered and sent `effort: low`. `OPENROUTER_REASONING_ON` exempts
  models: Nemotron free invents placeholders without reasoning, so it keeps it.
- **Azure** (`scripts/azure_deploy.py`, `make azure-deploy`): Container Apps, open access with
  per-client rate limits (`src/serving/limits.py`; behind Azure's proxy the client is the last
  `X-Forwarded-For` entry), model baked into the image (`deploy` target), telemetry on an Azure
  Files share with rotation, max one replica (single telemetry writer). Deployed 1 Dec 2026
  (`ec647d1f`, chat on `nvidia/nemotron-3.5-lightning:free`) to Azure for Students, which
  forbids registry builds (ACR Tasks), so the image is built locally for linux/amd64 and
  pushed; the environment must be `ConsumptionOnly` (Express cannot mount storage). Verified
  through the ingress: SSE streams unbuffered, telemetry lands on the share, rate limits key
  on the proxy-appended client address (forged X-Forwarded-For does not bypass them).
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

## Status (30 November 2026, branch `cp3-keras-baseline`)

The Mac mini (M6) is the machine of record: every reported run was trained there from a clean
commit, on data version `658e29cded93`. Results differ slightly across OS and hardware
(floating-point kernels), so compare runs trained on the same machine.

**Selected model: E2 with tuned decoding**, `e2_dilated_cnn-c248229c`, threshold 0.05 + word
snap. It is registered as `pii-redactor@champion` (`make promote`,
`reports/registry/champion.json`) and exported with `make export-web DECODE=best`. Rationale:
final report, section 3.5. Selection table: `reports/evaluation/validation/comparison.md`.

| Run | Validation recall | Char precision | Unseen recall (adj.) | Browser p95 GPU / software |
| --- | --- | --- | --- | --- |
| E0 regex | 0.329 | 0.993 | 0.313 | - |
| E1 small CNN, 10% data (tuned) | 0.780 | 0.874 | 0.748 | - |
| E2 dilated CNN (t=0.5) | 0.953 | 0.981 | 0.885 | 17 / 181 ms |
| **E2 tuned (selected)** | **0.985** | **0.867** | **0.937** | 17 / 181 ms |
| E3 + BiGRU (tuned) | 0.985 | 0.883 | 0.934 | 380 / 1,021 ms (rejected) |
| E4 recall-weighted loss (tuned) | 0.985 | 0.859 | 0.937 | ≈ E2 (same PR curve) |

- **Test split** (used once, after selection): E2 tuned 0.979 recall / 0.856 precision, unseen
  (adj.) 0.906. Regex 0.315 / 0.991.
- **Reproducibility:** retraining E2 from the same commit on the same Mac reproduced every metric
  exactly (as E1 did).
- **Weak labels:** occupation (0.85 validation, 0.83 test), age, education level, company
  name.
- **French-Canadian prompts:** good drift example for the demo (E2 labels "Bonjour" as a last
  name). In the simulated week, they fire label_drift and over_redaction.
- **Monitoring evidence** for the selected model is in `reports/monitoring/` (simulated week:
  normal days quiet, drift days and the latency day alert).
- Latency must be measured on an idle machine: running trainings inflated E2's software p95
  from 181 to 590 ms.

Not done yet:

- Demo screenshot / script rehearsal.
- Web Docker image still to try on Windows.
- Contribution statement and AI-assisted development acknowledgement (the authors).

## Machines

The team develops on Windows (Git Bash / PowerShell; `scripts\run.cmd <task>` mirrors every
`make` target) and macOS (`make`). On a new machine:

- Run `make setup` then `make data`.
- `make fetch-model` downloads the selected model (trained + browser bundle) from its GitHub
  Release (`reports/registry/release.json`). Copy other models' folders, or retrain.

See "Moving to another computer" in `docs/HOW_TO_RUN.md`.
