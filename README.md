# PII Redaction

Redact personal information from LLM prompts **in the browser**, before the prompt reaches the
provider.

> Hi, I'm `[FIRST_NAME_1]` – reach me at `[PHONE_NUMBER_1]` or `[EMAIL_1]`

DTI 6302 – Machine Learning Operations · Fall 2026 · Andrei Sburlan · Jean-Gabriel de Montigny

A character-level Keras CNN, trained on [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII),
tags PII spans (55 types) and runs client-side with TF.js. The server only receives the redacted
text.

**Live demo:** <https://pii-redaction-web.kindstone-a4b41926.canadacentral.azurecontainerapps.io/chat>
(the first request after a quiet period takes a few seconds while the container starts).

The full write-up (problem, data, experiments, monitoring, limitations) is the final report:
[PDF](docs/DTI%206302-Final%20Report-PII%20Redaction.pdf) · [Word](docs/DTI%206302%20-%20Final%20Report%20-%20PII%20Redaction.docx).
Every command in detail: [`docs/HOW_TO_RUN.md`](docs/HOW_TO_RUN.md).

## Problem

People paste names, phone numbers, health IDs and passwords into LLM prompts, and that data then
sits with a third party. Regex catches fixed formats such as emails, but not names, addresses or
occupations: our regex baseline fully redacts only 31.5% of PII entities on the test split. Filtering
on a server still means sending the raw text there, so this project redacts on the user's device.

---

## Quick start: run the demo locally (~5 min)

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20+. No training, no dataset download.

```bash
git clone https://github.com/JeanGabrieldeMontigny/dti_6302_pii_redaction.git
cd dti_6302_pii_redaction
make setup
make web-setup
make fetch-model
```

This installs the Python environment and the JavaScript dependencies, then downloads the selected
model from its GitHub Release.

**Optional, for `/chat`:** run `cp .env.example .env` and set `OPENROUTER_API_KEY=sk-or-...` before
starting the server, which reads the key at startup. The default model is free.

```bash
make serve MODEL=e2_dilated_cnn-c248229c
```

Then open <http://localhost:8000>.

| Page | What it shows |
| --- | --- |
| `/` | Type a prompt: PII is highlighted locally and you see exactly what the provider would get. Threshold slider = the recall/precision trade-off. |
| `/chat` | A real LLM chat. The provider sees `[LAST_NAME_1]`, you see the real name. Toggle between the two views. Needs an OpenRouter key (above). |
| `/monitor` | Live monitoring dashboard over the collected telemetry (statistics only, never text). |

**On a phone (same Wi-Fi):** `make serve MODEL=e2_dilated_cnn-c248229c HOST=0.0.0.0`, then open
`http://<your-LAN-IP>:8000/chat`.

**Windows:** run the `make` tasks shown here as `scripts\run.cmd <task>`, one task per call, with
variables as flags (`scripts\run.cmd serve -Model e2_dilated_cnn-c248229c`). There is no `-Host`
flag. For a phone, use PowerShell:

```powershell
$env:PII_HOST="0.0.0.0"; scripts\run.cmd serve -Model e2_dilated_cnn-c248229c
```

**Docker instead of Node.js:** after `make setup` and `make fetch-model`, run
`make web-docker-up MODEL=e2_dilated_cnn-c248229c`.

---

## Reproduce the ML pipeline

After `make setup`:

```bash
make data
make baseline
make train CONFIG=configs/experiments/e2_dilated_cnn.yaml
make compare
```

| Command | What it does |
| --- | --- |
| `make data` | download (pinned revision) → validate → split → validate |
| `make baseline` | regex baseline (E0) |
| `make train` | train and evaluate one model. E2 takes ~3 hrs on CPU, E1 ~2 min |
| `make compare` | every model side by side → `reports/experiments/` and `reports/evaluation/` |

In a second terminal, `make status` shows the epoch and ETA of a running training, and `make mlflow`
opens the MLflow UI on <http://localhost:5000>.

Then, for a trained model:

```bash
make evaluate MODEL=e2 DECODE=best
make web-setup
make export-web MODEL=e2 DECODE=best
make serve MODEL=e2
```

`evaluate` includes the unseen-value slice; `export-web` builds the TF.js bundle and checks parity
with Keras. For the final selected model only, evaluate once on the test split:

```bash
make evaluate MODEL=e2 DECODE=best SPLIT=test
```

**Orchestrated:** the data, baseline and training steps also run as an Airflow DAG:
`make airflow-docker-up` (UI on <http://localhost:8080>), then `make airflow-docker-run CONFIG=...`.

**GPU (NVIDIA, Windows/Linux):** `make train-gpu CONFIG=...`. Training runs pause and resume:
re-run the same `train` command.

---

## Results (validation split)

| Model | Recall | Char precision | Browser p95 (GPU / software) |
| --- | --- | --- | --- |
| E0 regex | 0.329 | 0.993 | – |
| E1 small CNN, 10% data | 0.780 | 0.874 | – |
| **E2 dilated CNN (selected)** | **0.985** | **0.867** | **17 / 181 ms** |
| E3 + BiGRU | 0.985 | 0.883 | 380 / 1,021 ms |
| E4 recall-weighted loss | 0.985 | 0.859 | ≈ E2 |

Recall = share of PII entities fully redacted. Each Keras model uses its own tuned decoding; for E2,
threshold 0.05 + whole-word snapping. Test split, used once: 0.979 recall / 0.856
precision. Details and per-label results:
[`reports/evaluation/validation/comparison.md`](reports/evaluation/validation/comparison.md).

---

## How it fits together

```mermaid
flowchart LR
  HF[("Hugging Face<br/>Nemotron-PII<br/>pinned revision")]

  subgraph PIPE["Training pipeline · Airflow DAG or CLI"]
    direction TB
    ING[ingest] --> VR{{validate_raw<br/>schema · domain · stats}}
    VR --> PRE[preprocess<br/>uid-grouped split]
    PRE --> VP{{validate_processed<br/>zero leakage}}
    VP --> TRAIN[train Keras tagger<br/>+ regex baseline<br/>+ decode sweep]
    TRAIN --> EVAL[evaluate · compare<br/>unseen-value slice<br/>test split once]
    EVAL --> PROM[promote<br/>evidence only]
  end

  subgraph STORE["Versioned storage & tracking"]
    direction TB
    DATA[("data/raw, data/processed<br/>SHA-256 manifests<br/>data_version")]
    MODEL[("artifacts/models/&lt;version&gt;<br/>model.keras · preprocessing.json<br/>model_card.json")]
    MLF[("MLflow runs + registry<br/>pii-redactor@champion<br/>reports/ evidence in Git")]
    REL[("GitHub Release<br/>model zip + SHA-256")]
  end

  subgraph DEPLOY["Deployment · Docker image, local or Azure Container Apps"]
    direction TB
    EXP[export-web DECODE=best<br/>TF.js model · parity checks<br/>reference profile]
    SRV[stdlib server<br/>app + model bundle<br/>/api/telemetry · /api/chat<br/>rate limits]
    EXP --> SRV
  end

  subgraph BROWSER["User's browser"]
    APP[Redaction page · chat<br/>TF.js redactor<br/>placeholder vault]
  end
  LLM[(LLM provider<br/>via OpenRouter)]

  subgraph MON["Monitoring"]
    direction TB
    TEL[("telemetry JSONL<br/>statistics, no text<br/>local or Azure Files")]
    MREP["/monitor live dashboard<br/>+ make monitor reports<br/>proxies vs reference<br/>calibrated alerts → actions"]
    TEL --> MREP
  end

  HF --> ING
  ING -.-> DATA
  PRE -.-> DATA
  TRAIN -.-> MODEL
  TRAIN & EVAL & PROM -.-> MLF
  MODEL --> EXP
  EXP -.-> REL
  SRV -->|model.json, weights,<br/>preprocessing.json| APP
  APP -->|placeholders only| SRV
  SRV -->|placeholders only| LLM
  APP -->|stats only| TEL
  MREP -->|retrain / roll back| TRAIN
```

| Where | What |
| --- | --- |
| `configs/` | `default.yaml` + one file per experiment (E1–E4) |
| `src/data/`, `src/features/` | ingest, validation, leakage-free split, BIO tagging, windows |
| `src/models/` | regex baseline, Keras taggers, decoding, metrics |
| `src/serving/` | TF.js export, web server, chat proxy, rate limits |
| `src/monitoring/` | telemetry schema, drift signals, alert report |
| `pipelines/` | pipeline steps, CLI, Airflow DAG |
| `web/` | browser app (no build step): redactor, chat, dashboard |
| `docs/` | final project report (PDF and Word), how-to-run guide |
| `reports/` | committed evidence: validation, experiments, evaluation, monitoring |

Tracking: MLflow (`mlflow.db`) records params, metrics, git commit, data version and hardware.
`data/`, `artifacts/` and MLflow runs stay local; the selected model ships as a GitHub Release.

---

## Deploy to Azure

Needs the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli), Docker running, a
fetched or exported model, and no uncommitted changes.

```bash
az login
az extension add -n containerapp
make azure-deploy MODEL=e2_dilated_cnn-c248229c
```

The app scales to zero by default. To avoid cold starts, keep one replica running:

```bash
make azure-deploy MODEL=e2_dilated_cnn-c248229c MIN_REPLICAS=1
```

Download the production telemetry with `make azure-telemetry`.

Container Apps with the model baked into the image, telemetry on Azure Files, open access with
per-client rate limits. Reads `OPENROUTER_API_KEY` and `PII_MONITOR_TOKEN` from `.env` and stores
them as secrets. Open the dashboard with `/monitor#token=<token>`.

---

## Monitoring

Production has no labels and telemetry contains no text, so we monitor proxies against a reference
profile built from 1,000 validation documents:

| Signal | What it can reveal |
| --- | --- |
| Unknown-character rate | new language or script, encoding bug |
| Label mix | a different user population, or a model fault |
| Redactions per 1,000 characters | under-redaction (sharp drop) or over-redaction (sharp rise) |
| Low-confidence share | inputs unlike the training data |
| p95 latency, error rate | slow devices, client or model failures |

A window is checked once it has at least 20 redactions, and each alert comes with an action, such as
rolling back or retraining. `/monitor` shows this live. For a report over local telemetry, or a
simulated week:

```bash
make monitor
make monitor-simulate MODEL=e2
```

The simulation has four normal days (no alerts), two with French-Canadian prompts mixed in (label
drift, over-redaction and low-confidence alerts) and one where browsers fall back to CPU (latency
alert): [incident report](reports/monitoring/simulated_incident.md).

---

## Testing

Tests cover data validation, splitting, features, decoding, metrics, monitoring, the server and the
Airflow DAG, plus a pipeline smoke test on synthetic data. The web tests check that the browser
matches Keras and run the app in headless Chromium.

```bash
make lint
make test-fast
make test
make hooks
```

`make test-fast` leaves out the web tests. `make test` runs everything, but skips the web tests if
Node.js or Chromium is missing. `make hooks` installs the pre-commit hooks (Git 2.31+).

CI runs lint and the fast tests on every pull request. Pushes to `main` also run the web tests, then
build the web Docker image and smoke-test it.

---

## Limitations

- **Missed PII is sent as typed.** About 2% of PII entities in the test split are not fully redacted,
  and monitoring cannot see misses directly. Check *Sent as* before sending.
- **The data is synthetic.** Real prompts (typos, mixed languages, pasted logs) may behave
  differently. Recall is also lower on values never seen in training: 0.906 against 0.959, adjusted
  for label mix.
- **Some labels are weaker.** Test recall is 0.83 for occupation and 0.94 for company name and time.
  Structured documents are harder than free text (0.973 against 0.986).
- **French-Canadian text causes false positives.** "Bonjour" is redacted as a last name. Monitoring
  catches the shift, but only retraining fixes it.
- **The first redaction at a new input size can stall** while TF.js compiles GPU shaders. The p95
  figures exclude this.

---

## Acknowledgements

- Dataset: A. Steier, A. Manoel, A. Haushalter, and M. Van Segbroeck, "Nemotron-PII: Synthesized
  Data for Privacy-Preserving AI." NVIDIA, 2025. CC BY 4.0.
- Built mainly with TensorFlow and Keras, TensorFlow.js, MLflow, Apache Airflow, uv, Ruff, pytest,
  Playwright, Docker and Mermaid. The chat demo calls LLMs through OpenRouter.
- No pretrained model is used. The redaction model is trained from scratch.
- AI-assisted development: Claude was used to help with the code, the formatting and spell-checking
  of the report, and to improve the design of the presentation slides.

## Contributions

We split the work evenly, and all commits were reviewed by both of us.

- **Andrei Sburlan:** Checkpoints 1 and 2, `/chat` and `/monitor`
- **Jean-Gabriel de Montigny:** model training, CI/CD pipeline (lint, tests, scanning)
