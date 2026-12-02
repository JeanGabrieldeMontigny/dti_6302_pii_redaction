# How to run the project

Step-by-step guide to what currently works on the `cp3-keras-baseline` branch: the data pipeline,
regex baseline, Keras model training, MLflow, Airflow (in Docker, on any OS), the pipeline Docker
image, and tests.

Every task in the course rubric now has a command; see the task reference (section 3).

---

## 0. Quick start

Every task has the same name on both platforms:

| | macOS / Linux | Windows |
| --- | --- | --- |
| Run a task | `make <task>` | `scripts\run.cmd <task>` |
| With a config | `make train CONFIG=configs/experiments/e1_small_cnn_subset.yaml` | `scripts\run.cmd train -Config configs/experiments/e1_small_cnn_subset.yaml` |
| List tasks | `make help` | `scripts\run.cmd help` |

`scripts\run.cmd` works from Command Prompt and PowerShell (in PowerShell you can also type
`.\scripts\run.cmd`). It needs no execution-policy changes.

```text
setup → hooks → data → baseline → train (E1) → compare → mlflow    the core workflow, ~5 min
status                                       progress + ETA of a running training
evaluate                                     final evaluation (unseen-value slice, test split)
redact -Text "..."                           try a trained model on your own text
train-gpu                                    the same training on an NVIDIA GPU (Docker)
airflow-docker-up → airflow-docker-run       the pipeline orchestrated by Airflow
test, lint                                   quality checks (same as CI)
```

---

## 1. Prerequisites

| Tool | Needed for | Install |
| --- | --- | --- |
| Git | cloning | <https://git-scm.com> |
| [uv](https://docs.astral.sh/uv/) | Python + dependencies (it downloads Python 3.12 itself) | macOS: `brew install uv` (or the Linux command) · Linux: `curl -LsSf https://astral.sh/uv/install.sh \| sh` · Windows: `winget install astral-sh.uv` |
| Docker Desktop | Airflow (required on Windows), pipeline image, GPU training | <https://www.docker.com/products/docker-desktop/>. **Start it before any `docker`/`airflow-docker`/`train-gpu` task** |
| NVIDIA GPU + driver | optional: `train-gpu` (section 12) | a recent NVIDIA driver on the host; nothing else (CUDA comes in the image) |
| `make` | macOS/Linux shortcuts | preinstalled. Windows uses `scripts\run.cmd` instead |

**Disk:** ~2.5 GB for the Python environment, ~0.4 GB for the data, ~16 GB for the pipeline and
Airflow Docker images (TensorFlow is large), plus ~12 GB for the GPU image if you use it.
**Hardware:** CPU only is fine. A GPU only makes training faster (section 12).

> **macOS on Apple Silicon** (M1 or newer) runs everything natively, with no Docker needed except
> for the Docker tasks: `uv.lock` has macOS arm64 builds of every dependency, including
> TensorFlow. Checked on a Mac mini (Apple M6, 12 cores, 32 GB, macOS 27): `setup`, `lint` and
> `test` pass, `data` reproduces `data_version` `658e29cded93` with byte-identical validation
> reports, E1 trains in ~80 s, and E2 takes ~13 min/epoch on the CPU. TensorFlow does not use the
> Mac's GPU (`train-gpu` is NVIDIA-only).

> **Airflow on Windows:** Airflow cannot run directly on Windows, even when `pip`/`uv` installed
> it (it needs the Unix-only `fcntl` module). Run it in Docker (section 10), which works the same
> on every OS.

---

## 2. Get the code and install

```bash
git clone https://github.com/JeanGabrieldeMontigny/dti_6302_pii_redaction.git
cd dti_6302_pii_redaction
git checkout cp3-keras-baseline

make setup                     # Windows: scripts\run.cmd setup
```

`setup` runs `uv sync`. It creates `.venv/` and installs the exact locked versions from
`uv.lock`. The first time takes a few minutes. All tasks run inside this environment.

Then, once per clone, install the git hooks:

```bash
make hooks                     # Windows: scripts\run.cmd hooks
```

From then on every `git commit` first runs ruff (format + lint, auto-fixing what it can) and
blocks committing large files (> 1 MB: data, models, MLflow runs), merge-conflict markers, broken
YAML/TOML and private keys. If a hook fixed something, the commit stops: review the change,
`git add` it and commit again. Run all hooks by hand with `uv run pre-commit run --all-files`.

> The hooks need **Git 2.31 or newer** (`git --version`). With an older Git, every commit fails
> with `unknown option 'deduplicate'`. Upgrade Git: Windows `winget upgrade Git.Git`, macOS
> `brew upgrade git`.

---

## 3. Task reference

| Task | What it does | Time* |
| --- | --- | --- |
| `setup` | install dependencies | few min (first time) |
| `data` | download → validate → split → validate (section 4) | ~1 min + download |
| `validate` | re-run both validation stages | ~30 s |
| `baseline` | regex baseline on validation, logged to MLflow (section 5) | ~10 s |
| `train` | train + evaluate one Keras model, with `CONFIG` / `-Config` (section 6) | E1: ~40 s · E2: see section 6 |
| `experiments` | `train` for every file in `configs/experiments/` | sum of the above |
| `status` | epoch, step, losses and ETA of running (or interrupted) trainings (section 6) | instant |
| `decode-sweep` | recall/precision curve for the latest model of `CONFIG` (section 6) | ~1–3 min |
| `epoch-history` | loss per epoch + loss curve of `CONFIG`'s reported run, from MLflow (section 6) | ~5 s |
| `compare` | `reports/experiments/comparison.md`: every model side by side, plus the selection table `reports/evaluation/<split>/comparison.md` (section 7) | instant |
| `evaluate` | evaluate `MODEL` on `SPLIT`, with the unseen-value slice, as its own MLflow run (section 7) | E2 on validation: ~1 min |
| `promote` | register `MODEL` (with `DECODE`) in the MLflow registry as `pii-redactor@champion` (section 7) | ~5 s |
| `redact` | redact `TEXT` / `-Text` with a trained model (section 8) | ~5 s |
| `web-setup` / `export-web` | install the web dependencies / export `MODEL` to TF.js (`DECODE=best`: tuned decoding) and check parity with Keras and Python (section 8) | ~1–3 min |
| `serve` | the web app with the exported `MODEL`, <http://localhost:8000> (section 8) | |
| `latency` | browser p50/p95 latency of the exported `MODEL`, GPU and software WebGL → `reports/deployment/` (section 8) | ~2 min |
| `monitor` / `monitor-simulate` | monitoring report over the web app's telemetry / over a simulated production week with an incident (section 8) | ~5 s / ~20 s |
| `train-gpu` | `train` on an NVIDIA GPU in Docker (section 12) | E2: ~7.6 min/epoch (RTX 5090) vs ~11 on CPU |
| `hooks` | install the git pre-commit hooks (section 2) | |
| `pipeline` | every step without Airflow. Trains with `CONFIG` (**default config = slow full model**) | |
| `mlflow` | MLflow UI for local runs, <http://localhost:5000> (section 7) | |
| `test` / `test-fast` / `lint` / `format` | all tests / tests without the `web` ones (CI on PRs) / lint + format check / auto-format (section 9) | ~40 s / ~25 s |
| `airflow-docker-up` | start Airflow + its MLflow UI in Docker (section 10) | ~5 min first build, then seconds |
| `airflow-docker-run` | trigger one DAG run with `CONFIG` and follow it until it finishes | E1: ~2–3 min |
| `airflow-docker-logs` / `airflow-docker-down` | follow logs / stop Airflow | |
| `docker-build` / `docker-train` | pipeline image: build it, train `CONFIG` inside it (section 11) | ~4–6 min (first build) / ~1–2 min (E1) |
| `web-docker-up` / `web-docker-down` | the web app in Docker with the exported `MODEL`, <http://localhost:8000> (section 11) | ~1 min (first build) |
| `airflow` / `airflow-run` | native Airflow, **macOS/Linux only** | |

\*Measured on a 16-core desktop CPU. Expect slower on a laptop.

**Order matters:** run `data` before `baseline`/`train`. They refuse to run on missing or stale
data.

---

## 4. Prepare the data: `data`

Runs four pipeline steps:

1. **ingest**: downloads NVIDIA Nemotron-PII from Hugging Face at the commit pinned in
   `configs/default.yaml` into `data/raw/` (~300 MB) and records a SHA-256 per file. Skipped when
   the files are already there and match.
2. **validate_raw**: schema, missing-value, domain and statistical checks. Writes
   `reports/validation/raw_validation.{md,json}` and **stops the pipeline** on failure.
3. **preprocess**: cleans spans and builds leakage-free train / validation / test splits (10% of
   personas → validation, assigned by hash). Writes `data/processed/` + `manifest.json`.
4. **validate_processed**: re-checks the clean splits, including zero overlap between splits.

**Expected:** 90,070 / 9,915 / 99,990 docs, `data_version` **`658e29cded93`**, one expected
warning (`drift.label_distribution_train_vs_test`), and `git status` shows **no changes** to
`reports/validation/`: same pinned data + same code gives the same output.

---

## 5. Regex baseline: `baseline`

Evaluates the hand-written regex rules on validation and logs an MLflow run. Expected detection
recall: **0.329** (char precision 0.993).

> This rewrites the committed `reports/baseline/` files (new run id, timing, and the order of
> tied rows). The metrics are identical. Discard with `git checkout reports/baseline` unless you
> mean to update the evidence.

---

## 6. Train a Keras model: `train`

```bash
make train CONFIG=configs/experiments/e1_small_cnn_subset.yaml
scripts\run.cmd train -Config configs/experiments/e1_small_cnn_subset.yaml      # Windows
```

| Experiment | Config | What it is | Validation result |
| --- | --- | --- | --- |
| E1 | `e1_small_cnn_subset.yaml` | 3-layer char CNN, 10% of training data, 3 epochs ("small model" baseline from the proposal) | recall **0.5446**, precision 0.9447, macro-F1 0.5839 (~40 s) |
| E2 | `e2_dilated_cnn.yaml` | residual dilated CNN, full training data, up to 10 epochs (early stopping) | recall **0.9486**, precision 0.9845, macro-F1 0.9805 (2 h 02 min on CPU, 10 epochs; best epoch 8 kept) |

What happens: check the data is current → fit the character vocabulary on the training data used
→ train (one log line per epoch with `loss` / `val_loss`, plus a progress line every 2 minutes)
→ evaluate on validation **with the same code and metrics as the regex baseline** → **decoding
sweep** → save a versioned model → log everything to MLflow.

| Output | Content |
| --- | --- |
| `artifacts/models/<model_version>/model.keras` | the trained model |
| `artifacts/models/<model_version>/preprocessing.json` | vocabulary, label order, window size, decoding settings: everything needed to use the model |
| `artifacts/models/<model_version>/model_card.json` | MLflow run id, `data_version`, git commit, metrics, size |
| `reports/experiments/<experiment>_validation.{md,json}` + `_per_label.csv` | evaluation report (committed as evidence) |
| `reports/experiments/<experiment>_decode_sweep.{png,csv}` | recall vs precision for each decoding setting (see below) |
| `reports/experiments/<experiment>_loss_curve.png` + `_epoch_history.csv` | training and validation loss per epoch, best epoch marked (see below) |

`<model_version>` = experiment name + start of the MLflow run id, e.g. `e1_small_cnn_subset-faeb83d7`.

**New experiments:** copy a file in `configs/experiments/`, change values, and set `model.name` to
the new file's name (a test enforces this). Each file `extends: ../default.yaml` and lists only
what it changes.

> **Evidence runs:** commit first. Runs made with uncommitted changes to tracked files are tagged
> `git_dirty=true` and shouldn't be used in the report. Like `baseline`, `train` rewrites
> `reports/experiments/<experiment>_*`. Discard with `git checkout reports/experiments` when it
> was only a trial.

### Watching progress: `status`

Keras prints one line per epoch, which can be 10+ minutes apart. From any other terminal:

```bash
make status                    # Windows: scripts\run.cmd status
```

```text
e2_dilated_cnn-1a2b3c4d
  epoch 9/10, step 1234/3923  (83% overall), current loss 0.0247
  last completed epoch: loss 0.0252, val_loss 0.0279
  epoch time: ~11m37s
  ETA: 22m10s (around 15:38)  [updated 12s ago]
```

The training also logs the same information every 2 minutes. If a run stopped (crash, reboot,
closed terminal), `status` says **NOT RUNNING** and how to resume it.

### Decoding sweep: the recall/precision trade-off

How the model's per-character probabilities become redactions is a setting, not something
learned. **Threshold:** redact a character when P(PII) ≥ t. **Word snap:** extend a partial
redaction to the whole word. After training, every combination in
`evaluation.decode_sweep` is scored on validation, **without retraining**:

- `reports/experiments/<experiment>_decode_sweep.png`: detection recall vs char precision, one
  line per word-snap setting. The circle is the configured setting, and the star is the best
  recall that still meets the precision target (`min_char_precision`, 0.85 as proposed in the
  plan).
- The best setting is also in the model card, the summary JSON, MLflow (`validation.sweep_best.*`)
  and `comparison.md`.

For a model trained before the sweep existed, or to re-run it after changing the settings:

```bash
make decode-sweep CONFIG=configs/experiments/e1_small_cnn_subset.yaml
scripts\run.cmd decode-sweep -Config configs/experiments/e1_small_cnn_subset.yaml
```

> Choosing a threshold on validation and reporting validation results at that threshold is
> slightly optimistic. The held-out **test** split (used once, for the final model) gives the
> unbiased number.

### Loss curves: epoch history

After training, the loss of every epoch is written next to the evaluation report:

- `reports/experiments/<experiment>_epoch_history.csv`: `epoch`, `loss` (training) and
  `val_loss` (validation), one row per epoch.
- `reports/experiments/<experiment>_loss_curve.png`: both losses per epoch. The ring marks the
  epoch with the lowest validation loss. Early stopping keeps that epoch's weights, so it is the
  model that was evaluated and saved (E2: epoch 8 of 10).
- `best_epoch` is also in the summary JSON and the model card.

The values come from MLflow (`epoch.loss`, `epoch.val_loss`), so a resumed run still has all of
its epochs. For a run trained before this export existed, run it from the machine whose MLflow
store holds the run:

```bash
make epoch-history CONFIG=configs/experiments/e2_dilated_cnn.yaml
scripts\run.cmd epoch-history -Config configs/experiments/e2_dilated_cnn.yaml
```

### Pausing and resuming training

Long runs (E2 takes ~2 h on CPU) can be stopped and continued later:

1. **Stop** it any time: `Ctrl+C`, close the terminal, or even a crash or reboot.
2. **Resume** by running **exactly the same command** again. You'll see
   `Resuming interrupted MLflow run <id>`, and training continues from the **last completed
   epoch**. The epoch in progress when you stopped is redone.

How it works: after every epoch, the full training state (weights, optimizer, epoch number) is
saved in `artifacts/checkpoints/<experiment>-<hash>/`. The hash covers the experiment's
settings, seed and `data_version`, so a backup is only ever resumed by the same training.
Changing a setting starts a fresh run instead.

- The resumed run **continues the same MLflow run** (tag `resumed=true`) and keeps the same
  `model_version`. Its epoch curves show every epoch once.
- The backup folder is deleted automatically when the run completes.
- **Start over instead of resuming:** delete `artifacts/checkpoints/<experiment>-<hash>/`, or set
  `train.resume: false` in the config.
- In Airflow, the `train` task's automatic retry also resumes instead of starting from scratch.

Limits, and what to say in the report:

- A resumed run is **close to, but not bit-identical with**, an uninterrupted one. The data
  shuffle order restarts after a resume. Tested with E1 killed after epoch 1: recall 0.5472 vs
  0.5446 uninterrupted.
- Early stopping's "best epoch" tracking starts again at the resume point.
- If the code changed between the stop and the resume, the run gets the tag
  `resumed_across_commits=true`. Don't use such runs as evidence.

---

## 7. Comparing models: `compare` and MLflow

### The comparison report

```bash
make compare                   # Windows: scripts\run.cmd compare
```

This writes `reports/experiments/comparison.md` (and `.csv`), built from the committed report files.
It works the same whether a model was trained locally, in Airflow or on the GPU. Once models have
been through `evaluate`, it also writes the **selection table**
`reports/evaluation/<split>/comparison.md`: the evaluations (configured and tuned decoding, the
unseen-value slice) with each model's browser p95 from `make latency`.

- **Overall table:** one row per model (regex baseline + each experiment's latest run) with
  recall, precision, macro-F1, speed, parameters, size, training time, epochs, hardware, the best
  decoding setting, and an **evidence** column (`yes`, or why the run can't be cited:
  uncommitted code, other data, ...).
- **Per-label table:** detection recall of every model for each of the 55 labels, best in bold.

Use it for the report's experiment table and slide 5. Re-run it after each training.

### Final evaluation: `evaluate`

`evaluate` scores one trained model (or the regex baseline) on a split and logs it as a separate
MLflow run tagged with the evaluated `model_version` and its training run (`source_run_id`).
On top of the training-time report, it adds the **unseen-value slice**: recall on gold entities
whose value never appears as a PII span in the training split. The generator reuses values
across personas, so a model can partly memorise them. In production almost every value is
unseen, so unseen recall is the more honest number.

```bash
make evaluate MODEL=regex_baseline                     # Windows: scripts\run.cmd evaluate -Model regex_baseline
make evaluate MODEL=e2 DECODE=best                     # -Model e2 -Decode best
make evaluate MODEL=e2 DECODE=best SPLIT=test          # -Split test: once, for the selected model
make compare SPLIT=test                                # reports/evaluation/test/comparison.md
```

- `MODEL`: `regex_baseline`, a model version (`e2_dilated_cnn-1a2b3c4d`) or an experiment name
  prefix (`e2`: newest match). Default: the experiment in `CONFIG`.
- `DECODE=best`: use the decoding setting the validation sweep recommended (in the model card)
  instead of the one saved at training time. The setting is always chosen on validation.
- Output: `reports/evaluation/<name>_<split>.{md,json}` + `_per_label.csv` (`<name>` ends in
  `_best_decode` with `DECODE=best`).
- **Test is used once:** run it only for the selected model and the baseline, after model
  selection on validation is final.
- The evaluation records the model's training lineage (`train_git_commit`, `train_git_dirty`):
  a clean evaluation of a model trained from uncommitted code is not evidence.

### Registering the selected model: `promote`

```bash
make promote MODEL=e2_dilated_cnn-c248229c DECODE=best   # Windows: scripts\run.cmd promote -Model ... -Decode best
```

Registers the model in the MLflow Model Registry as `pii-redactor` and points the `champion`
alias at it, with the deployed decoding settings, validation metrics and browser p95 as version
tags. It refuses models trained from uncommitted code or other data, and models without a
validation evaluation of that decoding. `reports/registry/champion.json` is the committed record.
In the MLflow UI: **Models → pii-redactor**.

### MLflow UI: `mlflow`

Open <http://localhost:5000> → experiment **pii-redaction**. Stop with `Ctrl+C`. The data lives
in `mlflow.db` + `mlartifacts/` (git-ignored, local to your machine).

### What to look for

1. **Runs table:** click **Columns** and add `validation.detection_recall`,
   `validation.char_precision`, `validation.type_macro_f1`, `validation.ms_per_doc`, and the tags
   `git_dirty` and `model_version`. This is the experiment comparison table for the report and
   slides.
2. **Compare** (select `regex_baseline` + one `e1_small_cnn_subset` run → **Compare**): the
   recall/precision trade-off. Regex: precise but misses most PII (0.329 / 0.993). E1: catches far
   more, slightly less precise (0.545 / 0.945). Use the scatter plot with recall vs precision.
3. **Per-label recall** (`validation.recall.<label>`). Find three groups:
   - where the model wins (`bank_routing_number` 0 → 0.996, `vehicle_identifier` 0 → 0.98);
   - the few labels where regex is still slightly better;
   - labels both still miss (`occupation`, `gender`, `education_level`, ...). These are the
     targets for the next experiments.
4. **Slices** (`validation.recall.locale.*`, `.document_format.*`, `.domain.*`): check whether a
   group does much worse than the average. That is the rubric's slice analysis.
5. **Training curves** (Keras run → **Model metrics**, `epoch.loss` and `epoch.val_loss`): E1's
   curves are both still falling at epoch 3, so it is under-trained (fine for a small baseline).
   `val_loss` rising while `loss` keeps falling would mean overfitting. Early stopping then keeps
   the best epoch.
6. **Lineage tags:** `data_version` (`658e29cded93`), `git_commit`, `git_dirty`, and
   `airflow_dag_run_id` for runs made by Airflow. Only `git_dirty=false` runs count as evidence.
7. **Artifacts** of a Keras run:
   - `model/`: `model.keras`, `preprocessing.json`, `model_card.json`
   - `eval/`: Markdown report, per-label CSV, full metrics JSON
   - `data/manifest.json`: exactly which data the run used
8. **Reproducibility:** repeated E1 runs on the same machine have identical metrics (seeded).

---

## 8. Try the model on your own text: `redact`

```bash
make redact TEXT="Hi, I am Joseph Zarecki. Text me at 727-360-0442 or email josephzarecki55@yahoo.com"
scripts\run.cmd redact -Text "Hi, I am Joseph Zarecki. Text me at 727-360-0442 or email josephzarecki55@yahoo.com"
```

```text
Hi, I am [FIRST_NAME] [LAST_NAME]. Text me at [PHONE_NUMBER] or email [EMAIL]

model e2_dilated_cnn-9f3e9df7, 4 spans, 262.0 ms
  first_name                   1.00  Joseph
  last_name                    1.00  Zarecki
  phone_number                 1.00  727-360-0442
  email                        1.00  josephzarecki55@yahoo.com
```

Each span shows its label, the model's confidence, and the original text. A French-Canadian
prompt shows the locale risk from the proposal. The SIN and the postal code are redacted, but
"Bonjour" is flagged as a last name (low confidence, 0.41) and the postal code gets the wrong
type:

```text
> scripts\run.cmd redact -Model e2 -WordSnap -Text "Bonjour, je m'appelle Marie Tremblay, NAS 046 454 286, code postal K1N 6N5."
[LAST_NAME], je m'appelle [FIRST_NAME] [LAST_NAME], [NATIONAL_ID], code postal [LICENSE_PLATE].
```

Options:

| macOS / Linux | Windows | Effect |
| --- | --- | --- |
| `MODEL=e1` | `-Model e1` | which model: an experiment name/prefix, a `model_version`, or a model folder (default: the newest model) |
| `WORD_SNAP=1` | `-WordSnap` | whole-word redaction |

More options (threshold, reading a file or stdin, full JSON output) via
`uv run python -m src.serving.redactor --help`. The JSON is the **prediction contract** the browser
app will follow: `redacted_text`, `spans` (`start`, `end`, `label`, `score`), `model_version`,
`latency_ms`. Invalid input (empty text, > 20,000 characters, not a string) is rejected with an error code.

### Export for the browser: `web-setup`, `export-web`

The browser runs the model with TensorFlow.js. Once per clone, install Node.js 20+ (macOS:
`brew install node` · Windows: `winget install OpenJS.NodeJS.LTS`) and the web dependencies:

```bash
make web-setup                 # Windows: scripts\run.cmd web-setup   (npm ci in web/)
make export-web MODEL=e2 DECODE=best   # Windows: scripts\run.cmd export-web -Model e2 -Decode best
```

`export-web` writes `artifacts/web_models/<model_version>/`: `model.json` + `group1-shard1of1.bin`
(the TF.js layers model), plus `preprocessing.json` and `model_card.json`. With `DECODE=best`,
the bundle's `preprocessing.json` carries the decode sweep's recommended threshold and word snap
(`"source": "decode_sweep"`): the deployed operating point. The parity fixtures and the monitoring
reference profile use the same settings. Without it, `preprocessing.json` is copied unchanged. It then
runs the **parity check** (`web/scripts/parity.mjs`): TF.js must reproduce Keras' per-character
probabilities on sample windows (tolerance 1e-4, no change of top tag). Expected:
`"pass": true` with `max_abs_diff` around 1e-6.

It then runs the **end-to-end parity check** (`web/scripts/e2e_parity.mjs`): the browser
redactor (`web/src/redactor.js`, the code the web app runs) must return the same spans and
redacted text as the Python redactor, on Unicode edge cases, the longest validation documents and
a sample of 40 validation documents. Expected: `"identical"` equal to `"cases"`.

The exporter is our own (`src/serving/export_tfjs.py`): the official `tensorflowjs` converter
cannot be installed next to TensorFlow 2.21. It supports the layers our models use and rejects
anything else, so a new architecture must add its mapping and pass parity before deployment.

### The web app: `serve`

```bash
make serve MODEL=e2            # Windows: scripts\run.cmd serve -Model e2    → http://localhost:8000
```

Serves the exported model (`artifacts/web_models/`, so run `export-web` first). The model runs
**in the browser** with TF.js (WebGL when available). The server never receives a prompt.

- Type or pick a sample prompt: PII is highlighted locally, and the right panel shows **what the
  provider receives** (typed placeholders). The threshold slider and *Whole words* toggle change
  the redaction live: the recall/precision trade-off from the decoding sweep.
- **Send to LLM** adds the redacted prompt to *Sent messages* and posts **telemetry** to
  `/api/telemetry`: statistics only (latency, length, unknown-character rate, number of spans per
  label, confidence). The collector rejects any event with fields outside a closed schema
  (`src/monitoring/telemetry.py`), so text cannot be sent by mistake. Events are appended to
  `artifacts/telemetry/events.jsonl`. *Telemetry sent to the operator* shows the exact payload.
- **Français (drift)** shows a known failure: French-Canadian text is out of the training
  distribution (e.g. "Bonjour" tagged as a name, the postal code as a licence plate).
- `GET /api/health` returns the deployed `model_version`.

Browser smoke test (optional, downloads headless Chromium once):

```bash
cd web && npx playwright install chromium && cd ..
make serve MODEL=e2 &           # in another terminal
node web/scripts/browser_smoke.mjs http://127.0.0.1:8000 screenshot.png
```

It loads the page, redacts and sends a sample, and checks that the telemetry was accepted and
contains none of the prompt. `make test` runs the same check on a small model when Chromium is
installed, and CI always does.

### The chat demo: `/chat`

A real LLM conversation (through [OpenRouter](https://openrouter.ai), a free model by default)
where the provider only ever sees placeholders.

```bash
cp .env.example .env           # then paste your key: OPENROUTER_API_KEY=sk-or-...
make serve MODEL=e2            # → http://localhost:8000/chat
```

- Each message is redacted in the browser, and every PII value becomes a **numbered
  placeholder**: `Marie Tremblay` → `[FIRST_NAME_1] [LAST_NAME_1]`. The same value keeps the same
  placeholder for the whole conversation, so the LLM can tell people apart and refer back to
  them. A value replaced once is also replaced later even where the model misses it, wholly or
  in part (`web/src/vault.js`). This is a safety net, not a guarantee: a value the model never
  detects is sent as typed (validation recall is ~0.985), so check *Sent as* before sending.
- The server (`src/serving/llm.py`) adds a system prompt telling the LLM to write placeholders
  back verbatim, adds the API key (the browser never sees it) and streams the reply. The browser
  swaps the placeholders back to the real values (highlighted green).
- **You see / Provider sees** toggles between the real conversation and exactly what was sent
  and received. The *Placeholder vault* lists placeholder → value; it lives only in the page
  (*New chat* or a reload forgets it).
- *Performance* shows the TF.js backend, model load time and redaction latency (last, median,
  p95), plus LLM time to first token. `?backend=cpu` forces the CPU backend for comparison.
- **Model picker:** `OPENROUTER_MODELS` lists the models users may pick in the header (first =
  default; the choice is remembered in the browser), e.g.
  `nvidia/nemotron-3.5-lightning:free,qwen/qwen3.8-27b:nitro`. The server only accepts models
  from this list. `:nitro` routes to the fastest providers without pinning one. Measured on
  1 Dec 2026 through the proxy: Qwen 3.8 nitro ~0.4 s to first token, gpt-oss-120b nitro
  (Cerebras, ~850 tok/s) ~0.4 s, Llama 3.3 70B nitro (Groq, ~200 tok/s) ~0.35 s, Nemotron free
  ~2.6 s.
- **Reasoning off** (`OPENROUTER_REASONING`, default `off`): every request asks the model not to
  think first, which cut Nemotron's first token from 6.6 s to 2.6 s. Models that must reason
  (gpt-oss) refuse; the server then remembers them and asks for low effort instead.
  `OPENROUTER_REASONING_ON` lists models that keep reasoning anyway: Nemotron free without it
  invented placeholders (`[CURRENT_MONTH]`) and sometimes dropped the real ones, so it keeps
  thinking (~6 s to first token).
- `OPENROUTER_MODEL` sets a single model instead of a list (default `openrouter/free`, which
  routes to a currently available free model). `OPENROUTER_PROVIDER` pins provider endpoints (e.g.
  `OPENROUTER_MODEL=qwen/qwen3.8-27b` + `OPENROUTER_PROVIDER=cerebras/fp16`, sent as
  `provider.only`; `OPENROUTER_ALLOW_FALLBACKS`, default `true`). The reply's caption shows the
  model and provider that answered. Without a key, `/chat` loads but says the chat is disabled.

**On a phone** (same Wi-Fi as the computer):

```bash
make serve MODEL=e2 HOST=0.0.0.0     # Windows: $env:PII_HOST="0.0.0.0"; scripts\run.cmd serve -Model e2
ipconfig getifaddr en0               # macOS: the computer's LAN address (Windows: ipconfig)
```

Then open `http://<that address>:8000/chat` on the phone. macOS may ask to allow incoming
connections for Python. Anyone on the network can use the chat (and your key's quota) while it
runs this way.

Phone-sized smoke test (`--strict` needs a trained model: checks nothing leaks and the reply is
restored):

```bash
node web/scripts/chat_smoke.mjs http://127.0.0.1:8000 --strict --screenshots .
```

### Browser latency: `latency`

The operational success metric is the p95 time to redact a prompt in the browser (target 500 ms).
`make latency MODEL=e2` (Windows: `scripts\run.cmd latency -Model e2`) times the web app's own
redactor in headless Chromium on 200 validation prompts: once on the machine's **GPU** (WebGL on
Metal/DirectX) and once on **software WebGL** (SwiftShader, a pessimistic low-end device).
Output: `reports/deployment/latency_<model_version>.{md,json}`. Needs Chromium (see the browser
smoke test above). The rare maximum is TF.js compiling shaders the first time a new batch shape
appears.

### Monitoring: `monitor`, `monitor-simulate`

Production has **no labels**: telemetry carries no text, so nobody can check a redaction. The
report therefore watches proxies, per day, against the deployed model's **reference profile**
(the model on 1,000 validation documents, written by `export-web` as
`monitoring_reference.json`):

| Signal | Alert when | Action |
| --- | --- | --- |
| UNK rate (unseen characters) | above max(0.005, 3 × reference) | investigate upstream input (new script, encoding) |
| Label mix (JS distance) | above the calibrated limit | check the new population; retrain if it changed |
| Spans per 1k characters | below / above the calibrated band | below: possible silent under-redaction → roll back; above: over-redaction |
| Low-confidence span share | above the calibrated limit | investigate drift; lower the threshold until retrained |
| Latency p95 | above 500 ms | check backend mix (CPU fallback); smaller model / WASM |
| Error rate | above 5% | inspect error codes; roll back on `MODEL_ERROR` |

The prediction-signal limits are **calibrated**: the report bootstraps same-size samples of the
reference documents and uses their 99.5th percentile, because a day's label mix varies by
sampling noise alone (a fixed limit of 0.2 fired on a normal day at 60 prompts per day). The
thresholds are in `configs/default.yaml` → `monitoring`.

```bash
make monitor                    # Windows: scripts\run.cmd monitor   (telemetry from `serve`)
make monitor-simulate MODEL=e2  # Windows: scripts\run.cmd monitor-simulate -Model e2
```

**Live dashboard:** while `make serve` (or the Docker / Azure app) runs, open
<http://localhost:8000/monitor>. It shows the same report, recomputed from the collected
telemetry and refreshed every 5 seconds:

- **Window:** 5 minutes, 15 minutes, 1 hour or 1 day.
- **Evaluate from:** the minimum number of redactions before a window is evaluated (default 20).
  For a live demo, use 5-minute windows and evaluate from 5 or 10 redactions.
- **Demo:** send a few French-Canadian prompts from `/chat` or the demo page (the *Français*
  sample), and the label-drift and over-redaction alerts appear in the current window.

Set `PII_MONITOR_TOKEN` (environment or `.env`) to protect the data, then open
`/monitor#token=<token>`. `make azure-deploy` passes the token as a Container Apps secret.

`monitor` writes `reports/monitoring/live.{md,json,png}` from `artifacts/telemetry/events.jsonl`.
`monitor-simulate` runs the real model on a **simulated week**: four normal days of validation
prompts, two days where half the prompts are French-Canadian (synthetic, out of the training
distribution), and a day where most clients fall back to the CPU backend. Prediction statistics
come from the model; only latency is simulated. Expected: no alert on days 1–4, `label_drift`
(and `over_redaction`) on days 5–6, `latency` on day 7. Output:
`reports/monitoring/simulated_incident.{md,json,png}`.

---

## 9. Tests and lint: `test`, `lint`

`test` runs unit tests and end-to-end smoke tests on tiny synthetic data (no download needed).
`lint` runs ruff lint and the format check, exactly like CI. Expected: all pass. On Windows the
Airflow DAG test is **skipped** (Airflow can't load there). CI runs it on Linux.

Tests marked `web` need Node.js + `make web-setup` (TF.js parity) and, for the browser smoke
test, `cd web && npx playwright install chromium`. They skip when those are missing.
`test-fast` (`scripts\run.cmd test-fast`) leaves them out. It's what CI runs on pull requests.
Merges to `main` run everything, plus a build and smoke test of the web Docker image.

---

## 10. Airflow in Docker: `airflow-docker-up`, `airflow-docker-run`

Runs the same pipeline as a DAG, orchestrated by Airflow:
`ingest → validate_raw → preprocess → validate_processed → {evaluate_baseline, train}`.

```bash
# 1. Start Airflow (Docker Desktop must be running). First build ~5 min, then seconds.
make airflow-docker-up                 # Windows: scripts\run.cmd airflow-docker-up

# 2. Trigger a run and follow it until it finishes (prints each task's state).
make airflow-docker-run CONFIG=configs/experiments/e1_small_cnn_subset.yaml
scripts\run.cmd airflow-docker-run -Config configs/experiments/e1_small_cnn_subset.yaml

# 3. Stop it when done (state is kept for next time)
make airflow-docker-down               # Windows: scripts\run.cmd airflow-docker-down
```

| URL | What |
| --- | --- |
| <http://localhost:8080> | Airflow UI. **No login** (local use only) |
| <http://localhost:5001> | MLflow for runs made **inside the container** (experiment `pii-redaction-docker`) |

You can also trigger runs from the UI: open `pii_redaction_pipeline` → **Trigger** → set `config`
to an experiment config path. Without a config, the DAG trains the slow default model.

### What to look at in the Airflow UI

- **Graph view** of a run: data validation gates everything. `evaluate_baseline` and `train` then
  run in parallel, since both only need validated data.
- **A task → Logs:** `validate_raw` shows the validation summary, and `train` shows the per-epoch
  losses and final metrics.
- **Task details → retries:** `ingest` retries 3× with backoff (network), `train` retries once
  (transient failures), and validation tasks never retry (a failed data check needs a human).
- **XCom** of a task: the small JSON summary each step returns (e.g. `train` → `model_version`,
  metrics).
- **MLflow at :5001:** the run's `airflow_dag_run_id` tag links it back to the Airflow run.

### How it is set up

- `docker-compose.yml` + `docker/airflow.Dockerfile`: dependencies are baked into the image. The
  repository is **mounted** at `/app`, so code/DAG/config edits apply without a rebuild. Rebuild
  (`airflow-docker-up` does it) only when `uv.lock` changes.
- `configs/docker_overrides.yaml` (via `PII_CONFIG_OVERRIDES`) sends the container's MLflow runs,
  models and reports to the `airflow-state` Docker volume. This keeps your local `mlflow.db` and
  the committed `reports/` untouched. Data (`data/`) is shared with your machine.
- Reset everything Airflow-related: `docker compose down -v` (deletes the volume: Airflow history,
  container MLflow runs and models).

### Native Airflow (macOS / Linux only)

`make airflow` (UI; login printed in the terminal) and `make airflow-run CONFIG=...` (one
in-process run) also work without Docker. They store state in `.airflow/` and log to your local
`mlflow.db`.

---

## 11. Pipeline Docker image: `docker-build`, `docker-train`

The reproducible training environment as an image (no Airflow):

```bash
make docker-build                      # Windows: scripts\run.cmd docker-build
make docker-train CONFIG=configs/experiments/e1_small_cnn_subset.yaml
scripts\run.cmd docker-train -Config configs/experiments/e1_small_cnn_subset.yaml
```

- `docker-build` records the current git commit in the image (it has no `.git`), so MLflow runs
  made inside it still carry `git_commit`.
- `docker-train` mounts `data/`, `reports/` and `artifacts/`. The MLflow run stays inside the
  (deleted) container. Use the Airflow setup when you want to keep container runs.
- The image's default command (`pipelines.cli all`) runs every step with the slow default config.

---

### Web app image: `web-docker-up`, `web-docker-down`

The deployable web app (`docker/web.Dockerfile`): the app's static files, TF.js and the
telemetry collector on `python:3.12-slim`. The server uses only the standard library, so the image
installs no Python packages. It runs as a non-root user and has a health check on
`/api/health`. The model is **mounted, not baked in**, so one image serves any exported model:

```bash
make export-web MODEL=e2       # Windows: scripts\run.cmd export-web -Model e2   (needs a trained model)
make web-docker-up MODEL=e2    # Windows: scripts\run.cmd web-docker-up -Model e2 → http://localhost:8000
make web-docker-down           # Windows: scripts\run.cmd web-docker-down
```

| Mount | Container path | Content |
| --- | --- | --- |
| `artifacts/web_models/` (read-only) | `/models` | exported bundles; `MODEL` / `-Model` picks one (default: newest) |
| `artifacts/telemetry/` | `/telemetry` | `events.jsonl`, read by `make monitor` on the host |

Checks after `web-docker-up`:

1. `docker compose ps web` shows `healthy` after ~10 s.
2. `curl http://localhost:8000/api/health` (PowerShell: `irm http://localhost:8000/api/health`)
   returns `{"status": "ok", "model_version": "<the model you chose>"}`.
3. In the browser, the status pill turns green, *Support ticket* is redacted, and **Send to LLM**
   adds a line to `artifacts/telemetry/events.jsonl` on the host.
4. `docker compose logs web` shows the requests, never a prompt.

No model on this machine? Copy `artifacts/web_models/<version>/` from the machine that exported
it. Without Node.js, `uv run python -m src.serving.export_tfjs --model e2` exports without the
parity checks. On a **Linux** host, the container user (uid 10001) must be able to write
`artifacts/telemetry/` (`chmod a+w artifacts/telemetry`). Docker Desktop on Windows and macOS
needs nothing.

`make test` checks that the files the Dockerfile copies are enough to start the server with no
site-packages (`tests/test_serving.py`), so a missing module fails in CI, not in Docker.

Checked on macOS (Docker Desktop 29.9): the image is ~210 MB and becomes `healthy`, the browser
smoke test passes against the container
(`node web/scripts/browser_smoke.mjs http://localhost:8000`), and telemetry appears in the host's
`artifacts/telemetry/events.jsonl`.

> **macOS:** start Docker Desktop from `/Applications`, not from the installer disk image. If
> `docker` is not found in a terminal, either enable *Settings → Advanced → System* (installs
> the CLI in `/usr/local/bin`) or add
> `/Applications/Docker.app/Contents/Resources/bin` to `PATH`.

### Deploy to Azure: `azure-deploy`, `azure-telemetry`

The web app (redaction demo and chat demo) runs on **Azure Container Apps**. One-time setup:
`brew install azure-cli` (Windows: `winget install Microsoft.AzureCLI`), `az login`,
`az extension add -n containerapp`.

```bash
make export-web MODEL=e2 DECODE=best                 # the bundle to deploy
uv run python scripts/azure_deploy.py deploy --model e2 --dry-run   # review the az commands
make azure-deploy MODEL=e2                           # MIN_REPLICAS=1 on demo day (no cold start)
make azure-telemetry && make monitor TELEMETRY=artifacts/telemetry/azure/events.jsonl
```

`scripts/azure_deploy.py` is idempotent; each deploy is a new revision:

- **Image:** built with local Docker (for `linux/amd64`; start Docker Desktop first) from the
  `deploy` target of `docker/web.Dockerfile` and pushed to Azure Container Registry (Azure for
  Students does not allow registry builds; `--build acr` uses them where allowed), with the
  model **baked in** (only the four bundle files the server
  serves). Tag `<commit>-<model_version>`, so a rollback is the previous revision. It refuses
  uncommitted changes.
- **Secrets:** the OpenRouter key comes from `.env` (or the environment) and is stored as a
  Container Apps secret. It is never in the image: `.env` is excluded from the build context.
  `OPENROUTER_MODEL`/`PROVIDER`/`ALLOW_FALLBACKS` and the rate-limit variables are passed
  through.
- **Telemetry:** an Azure Files share mounted at `/telemetry`, so events survive restarts and
  redeploys. The file rotates at 50 MB, keeping 5 old files (`PII_TELEMETRY_MAX_MB`,
  `PII_TELEMETRY_BACKUPS`). At most **one replica**: the file has a single writer.
- **Ingress:** HTTPS only, port 8000, liveness/readiness probes on `/api/health`.
- **Open access, rate limited** (`src/serving/limits.py`): per client, 10 chat messages and 60
  telemetry events a minute; 60 chat messages a minute in total; 4 replies streaming at once
  (`PII_CHAT_PER_MINUTE`, `PII_CHAT_GLOBAL_PER_MINUTE`, `PII_CHAT_CONCURRENCY`,
  `PII_TELEMETRY_PER_MINUTE`). Over the limit, the chat shows "Slow down". The client address
  comes from the last `X-Forwarded-For` entry, the one Azure's proxy adds
  (`PII_TRUSTED_PROXIES=1`; locally 0, the socket address). The OpenRouter key also has a
  spending limit.

Resources (in `pii-redaction-rg`, Canada Central): the registry and storage account (names
derived from the subscription), the Container Apps environment, a managed identity that pulls
from the registry, and the app `pii-redaction-web`. Delete everything with
`az group delete -n pii-redaction-rg`.

## 12. GPU training: `train-gpu`

Trains on an NVIDIA GPU, with the same code, configs and outputs as `train`:

```bash
make train-gpu CONFIG=configs/experiments/e2_dilated_cnn.yaml
scripts\run.cmd train-gpu -Config configs/experiments/e2_dilated_cnn.yaml
```

> **Current status: it works, but it isn't much faster yet.** On an RTX 5090, E2 runs at ~116 ms
> per training step vs ~170 ms on a 16-core CPU: about **7.6 vs 11 min per epoch** (~1.5×). The
> E2 model is small and uses batches of 64, so the GPU spends much of its time waiting. Speeding
> this up (larger batches, mixed precision, input pipeline) is still to investigate. Until then
> the CPU is fine for E1–E4, and `train-gpu` mainly frees your CPU while training.
>
> Benchmark notes for whoever picks this up: XLA compilation matters (it's on by default; turning
> it off makes steps ~1.8× slower), and the progress/backup callbacks cost only ~4%.

**Requirements:** an NVIDIA GPU with a recent driver, and Docker Desktop. CUDA and cuDNN come
inside the image (locked versions, dependency group `gpu`). Nothing else to install. There is no
GPU path on macOS, where training runs on the CPU.

**Why Docker:** TensorFlow dropped native Windows GPU support after version 2.10. On Windows, GPU
training runs in a Linux container through Docker Desktop's GPU passthrough
(`docker/gpu.Dockerfile`, compose service `trainer-gpu`).

What's the same, and what differs, from `train`:

- Same: models go to `artifacts/models/`, reports to `reports/experiments/`, and `status`,
  `compare`, `redact`, `decode-sweep` and pause/resume all work.
- The MLflow run goes to the **Docker MLflow store** (<http://localhost:5001> while Airflow is up,
  experiment `pii-redaction-docker`): a container can't share the host's SQLite store. The
  `tracking_uri` in each summary JSON says which store a run is in.
- The run is tagged `hardware=gpu:<name>`. GPU and CPU results differ slightly (different
  floating-point kernels, see section 13), so compare experiments trained on the same hardware.

**First run on a new GPU generation:** TensorFlow 2.21 ships no precompiled kernels for the newest
cards (e.g. RTX 50xx, compute capability 12.0). CUDA compiles them on first use (a minute or two
of apparent idling, plus a warning saying it "could take 30 minutes"). The result is cached in the
`cuda-cache` Docker volume, so later runs start immediately.

---

## 13. Reproducibility notes (for the report)

| Observation | Explanation |
| --- | --- |
| Data validation reports are identical across Windows, macOS and Linux | Pinned dataset revision + deterministic preprocessing + `data_version` hashes source files with line endings normalised |
| Repeated E1 runs **on the same platform** give identical metrics (0.5446) | Seeds (`keras.utils.set_random_seed`) + seeded tf.data shuffling |
| A resumed run differs slightly from an uninterrupted one (E1: 0.5472 vs 0.5446) | The shuffle order restarts after a resume. Evidence runs should run uninterrupted, or be labelled `resumed=true` |
| E1 in Linux/Docker: recall 0.5445, macro-F1 0.596 vs Windows 0.5446 / 0.584 | TensorFlow's CPU kernels (oneDNN) differ between OS builds, so floating-point results differ slightly. Document this as a source of nondeterminism: compare experiments on one platform |
| Linux writes reports with LF endings into a Windows checkout | Content identical. `git status` shows them as modified on Windows only. Discard with `git checkout reports/` |

---

## 14. Where everything goes

| Path | Content | In Git? |
| --- | --- | --- |
| `data/raw/`, `data/processed/` | dataset + clean splits | no (reproduce with `data`) |
| `reports/validation/`, `reports/baseline/`, `reports/experiments/`, `reports/evaluation/`, `reports/deployment/`, `reports/monitoring/`, `reports/registry/` | evidence for the report | **yes** |
| `artifacts/models/<model_version>/` | trained models | no (also in MLflow) |
| `artifacts/web_models/<model_version>/` | TF.js exports (`export-web`) | no (re-export any time) |
| `web/node_modules/` | JavaScript dependencies (`web-setup`) | no |
| `artifacts/telemetry/events.jsonl` | telemetry received by `serve` (statistics only) | no |
| `artifacts/checkpoints/` | backups of unfinished training runs (removed when a run completes) | no |
| `mlflow.db`, `mlartifacts/` | local MLflow runs | no |
| Docker volume `airflow-state` | Airflow DB/logs, container MLflow runs, models, reports | no |
| `.airflow/` | native Airflow state (macOS/Linux) | no |

### Moving to another computer

A fresh clone has all the code, configs, locked dependencies and committed evidence. Everything
in the "no" rows above stays on the old machine. What to do about each:

| Not in the clone | What to do |
| --- | --- |
| `data/` | `make data`. The dataset revision is pinned, so you get the same `data_version` (`658e29cded93`); `make validate` confirms it |
| `artifacts/models/`, `artifacts/web_models/` | **The selected model:** `make fetch-model` (Windows: `scripts\run.cmd fetch-model`) downloads it from its GitHub Release and checks its SHA-256 (see below). Other models: copy their folders (`<experiment>-<first 8 chars of run_id>`), or retrain |
| `mlflow.db`, `mlartifacts/` | Leave them. The committed reports (including epoch history) are the snapshot. The database stores absolute paths to its artifacts, so it doesn't move cleanly. The new machine starts its own run history |
| `docs/IMPLEMENTATION_PLAN.md` | Gitignored: copy it by hand if you want it there |

Results differ slightly between platforms (section 13). Retrain the runs you compare on one
machine: E1 takes seconds, so retrain it there before comparing it to new experiments.

### The selected model as a GitHub Release: `fetch-model`

Models are never committed (size, and every version would stay in Git history). The selected
model is published as a **GitHub Release** instead: tag `model-<model_version>`, one zip with
`models/<model_version>/` (trained model, for `redact`, `evaluate`, `export-web`) and
`web_models/<model_version>/` (the browser bundle with the tuned decoding, parity fixtures and
monitoring reference, ready for `serve`, `web-docker-up` and `azure-deploy`).

```bash
make fetch-model               # Windows: scripts\run.cmd fetch-model
make serve MODEL=e2_dilated_cnn-c248229c
```

`reports/registry/release.json` (committed) names the release, its URL and the zip's SHA-256.
The download is checked against it and unpacked only into those two folders. The repository is
public, so no GitHub login is needed.

To publish a newly selected model (after `make promote`):

```bash
uv run python -m src.serving.model_release pack --model <model_version>   # zip + release.json
gh release create model-<model_version> artifacts/releases/<model_version>.zip --target <branch> \
  --title "Model <model_version>" --notes "..."
git add reports/registry/release.json && git commit -m "Release <model_version>"
```

---

## 15. Troubleshooting

| Problem | Fix |
| --- | --- |
| `processed data is version X but ... give Y; re-run preprocess` | Data, split config or data code changed. Run `data` again. |
| `... not found; run the preprocess step first` | Run `data` first. |
| `raw file ... does not match` the manifest | `data/raw/` was modified. Delete it and run `data`. |
| `docker: ... cannot find the file specified` / `failed to connect to the docker API` | Docker Desktop isn't running. Start it and wait until it says "Engine running". |
| `port is already allocated` (8080 / 5001) | Another app uses the port. Stop it, or change the left side of `ports:` in `docker-compose.yml`. |
| Airflow UI doesn't load right after `airflow-docker-up` | It needs ~30 s. `airflow-docker-logs` shows progress. |
| `No module named 'fcntl'` | Native Airflow on Windows. Use `airflow-docker-*` instead. |
| Lots of TensorFlow `oneDNN` / CUDA messages | Harmless. (`cuInit` errors in Docker just mean "no GPU".) |
| `make: command not found` (Windows) | Use `scripts\run.cmd <task>`. |
| A step crashed half-way | Steps are re-runnable. Fix the cause and re-run the same task. `train` resumes from its last completed epoch (section 6). |
| Commit fails with `error: unknown option 'deduplicate'` | Git is older than 2.31, which the pre-commit hooks need. Upgrade Git (section 2). |
| `has no decode-sweep recommendation` (`evaluate DECODE=best`) | No decoding setting met the precision target, or the model predates the sweep. Run `decode-sweep` for it, or drop `DECODE=best`. |
| `brew: command not found` (macOS) | Install uv with `curl -LsSf https://astral.sh/uv/install.sh \| sh` instead. |
| Training resumes when you wanted a fresh start | Delete `artifacts/checkpoints/<experiment>-<hash>/` (or set `train.resume: false`). |
