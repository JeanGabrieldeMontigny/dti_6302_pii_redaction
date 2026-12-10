# PII Redaction

Redact personal information from LLM prompts **in the browser**, before the prompt reaches the
provider.

> Hi, I'm `[FIRST_NAME_1]` – reach me at `[PHONE_NUMBER_1]` or `[EMAIL_1]`

DTI 6302 – Machine Learning Operations · Fall 2026 · Andrei Sburlan · Jean-Gabriel de Montigny

A character-level Keras CNN, trained on [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII),
tags PII spans (55 types) and runs client-side with TF.js. The server never sees prompt text.

**Live demo:** <https://pii-redaction-web.kindstone-a4b41926.canadacentral.azurecontainerapps.io/chat>
(the first request after a quiet period takes a few seconds while the container starts).

The full write-up (problem, data, experiments, monitoring, limitations) is the final report in
[`docs/final_report/`](docs/final_report/) ([PDF](docs/final_report/DTI%206302%20-%20Final%20Report%20-%20PII%20Redaction.pdf) · [Word](docs/final_report/DTI%206302%20-%20Final%20Report%20-%20PII%20Redaction.docx)). Every command in detail: [`docs/HOW_TO_RUN.md`](docs/HOW_TO_RUN.md).

---

## Quick start: run the demo locally (~5 min)

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20+. No training, no dataset download.

```bash
git clone https://github.com/JeanGabrieldeMontigny/dti_6302_pii_redaction.git
cd dti_6302_pii_redaction

make setup                                  # Python env from uv.lock
make web-setup                              # JavaScript deps (TF.js)
make fetch-model                            # selected model from its GitHub Release
make serve MODEL=e2_dilated_cnn-c248229c    # → http://localhost:8000
```

| Page | What it shows |
| --- | --- |
| `/` | Type a prompt: PII is highlighted locally and you see exactly what the provider would get. Threshold slider = the recall/precision trade-off. |
| `/chat` | A real LLM chat. The provider sees `[LAST_NAME_1]`, you see the real name. Toggle between the two views. Needs an OpenRouter key (below). |
| `/monitor` | Live monitoring dashboard over the collected telemetry (statistics only, never text). |

**Chat:** `cp .env.example .env` and set `OPENROUTER_API_KEY=sk-or-...`. The default model is free.

**On a phone (same Wi-Fi):** `make serve MODEL=... HOST=0.0.0.0`, then open `http://<your-LAN-IP>:8000/chat`.

**Windows:** every `make <task>` is `scripts\run.cmd <task>`, with variables as flags
(`scripts\run.cmd serve -Model e2_dilated_cnn-c248229c`).

**Docker instead of Python:** `make web-docker-up MODEL=e2_dilated_cnn-c248229c` (after
`fetch-model`).

---

## Reproduce the ML pipeline

```bash
make data                                   # download (pinned revision) → validate → split → validate
make baseline                               # regex baseline (E0)
make train CONFIG=configs/experiments/e2_dilated_cnn.yaml   # ~3hrs on CPU; E1 takes ~2 min
make status                                 # epoch + ETA of a running training
make compare                                # every model side by side → reports/experiments/
make mlflow                                 # MLflow UI → http://localhost:5000
```

Then, for a trained model:

```bash
make evaluate MODEL=e2 DECODE=best [SPLIT=test]   # final evaluation + unseen-value slice
make export-web MODEL=e2 DECODE=best              # TF.js bundle + parity check with Keras
make serve MODEL=e2
```

**Orchestrated:** the same steps as an Airflow DAG: `make airflow-docker-up` (UI on
<http://localhost:8080>), then `make airflow-docker-run CONFIG=...`.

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

Recall = share of PII entities fully redacted; tuned decoding (threshold 0.05 + whole-word
snapping). Test split, used once: 0.979 recall / 0.856 precision. Details and per-label results:
[`reports/evaluation/validation/comparison.md`](reports/evaluation/validation/comparison.md).

---

## How it fits together

```text
Nemotron-PII ─► data + validation ─► train (Keras) ─► evaluate ─► promote (MLflow registry)
                                                                         │
                                         export-web (TF.js) ◄────────────┘
                                                 │
 browser: prompt ─► redact locally ─► [PLACEHOLDERS] ─► LLM provider
              └──► telemetry (statistics only) ─► /monitor alerts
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
| `docs/final_report/` | final project report (PDF and Word) |
| `reports/` | committed evidence: validation, experiments, evaluation, monitoring |

Tracking: MLflow (`mlflow.db`) records params, metrics, git commit, data version and hardware.
`data/`, `artifacts/` and MLflow runs stay local; the selected model ships as a GitHub Release.

---

## Deploy to Azure

```bash
az login
make azure-deploy MODEL=e2_dilated_cnn-c248229c [MIN_REPLICAS=1]   # Min Replicas is 0 by default, set to 1 for no cold starts
make azure-telemetry                                                  # download production telemetry
```

Container Apps with the model baked into the image, telemetry on Azure Files, open access with
per-client rate limits. Reads `OPENROUTER_API_KEY` and `PII_MONITOR_TOKEN` from `.env` and stores
them as secrets. Open the dashboard with `/monitor#token=<token>`.

---

## Development

```bash
make lint test      # same checks as CI (make test-fast skips the Node/browser tests)
make hooks          # pre-commit hooks (Git 2.31+)
```

## Acknowledgements

- Dataset: A. Steier, A. Manoel, A. Haushalter, and M. Van Segbroeck, "Nemotron-PII: Synthesized
  Data for Privacy-Preserving AI." NVIDIA, 2025. CC BY 4.0.
- AI-assisted development: TODO.

## Contributions

TODO
