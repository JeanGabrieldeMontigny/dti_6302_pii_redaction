CONFIG ?= configs/default.yaml
export MLFLOW_DISABLE_AGENT_HINT := 1
RUN := uv run python -m pipelines.cli --config $(CONFIG)

# Local Airflow: state lives in .airflow/ (git-ignored); DAGs are read from pipelines/dags.
AIRFLOW_ENV := AIRFLOW_HOME=$(CURDIR)/.airflow \
	AIRFLOW__CORE__DAGS_FOLDER=$(CURDIR)/pipelines/dags \
	AIRFLOW__CORE__LOAD_EXAMPLES=False \
	NO_PROXY='*' OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES
DAG_ID := pii_redaction_pipeline

.PHONY: help setup lint format test data validate baseline pipeline airflow airflow-run mlflow \
	train experiments evaluate serve monitor airflow-report diagram report clean docker-build docker-train status decode-sweep \
	epoch-history compare promote fetch-model redact hooks train-gpu \
	airflow-docker-up airflow-docker-run airflow-docker-logs airflow-docker-down \
	azure-deploy azure-telemetry

help:  ## List available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

setup:  ## Create .venv and install locked dependencies (dev + airflow groups)
	uv sync

lint:  ## Run code-quality checks
	uv run ruff check .
	uv run ruff format --check .

format:  ## Auto-format code
	uv run ruff format .
	uv run ruff check --fix .

test:  ## Run every test (web tests skip without Node.js/Chromium)
	uv run pytest

test-fast:  ## Tests without the `web` ones (Node.js/TF.js, browser): what CI runs on pull requests
	uv run pytest -m "not web"

data:  ## Download raw data, validate it, build leakage-free splits, validate them
	$(RUN) ingest validate_raw preprocess validate_processed

validate:  ## Re-run data validation on existing raw + processed data
	$(RUN) validate_raw validate_processed

baseline:  ## Evaluate the regex baseline on validation and log it to MLflow
	$(RUN) evaluate_baseline

pipeline:  ## Run the whole pipeline without Airflow
	$(RUN) all

airflow:  ## Start a local Airflow (UI on http://localhost:8080; login printed on start)
	$(AIRFLOW_ENV) uv run airflow standalone

airflow-run:  ## Run the DAG once in-process via `airflow dags test` (no scheduler needed)
	$(AIRFLOW_ENV) uv run airflow db migrate >/dev/null
	$(AIRFLOW_ENV) uv run airflow dags reserialize >/dev/null
	$(AIRFLOW_ENV) uv run airflow dags test $(DAG_ID) -c '{"config": "$(CONFIG)"}'

diagram:  ## Re-render reports/figures/architecture.png from the README's Mermaid diagram
	node web/scripts/render_diagram.mjs README.md reports/figures/architecture.png

report:  ## Render reports/REPORT.md to reports/REPORT.pdf (headless Chromium; needs network) and REPORT.docx
	node web/scripts/render_report.mjs reports/REPORT.md reports/REPORT.pdf
	node web/scripts/render_report_docx.mjs reports/REPORT.md reports/REPORT.docx

airflow-report:  ## reports/pipeline/airflow_run.md: tasks, retries and outputs of the latest airflow-run
	uv run python -m pipelines.run_report

mlflow:  ## Open the MLflow UI on http://localhost:5000
	uv run mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000

train:  ## Train + evaluate one Keras tagger (CONFIG=configs/experiments/<name>.yaml)
	$(RUN) train

status:  ## Progress of running/interrupted trainings (epoch, ETA)
	uv run python -m pipelines.status

decode-sweep:  ## Recall/precision curve over decoding settings for the latest model of CONFIG
	$(RUN) decode_sweep

epoch-history:  ## Loss per epoch (CSV + loss curve) of CONFIG's reported run, from MLflow
	$(RUN) epoch_history

compare:  ## Side-by-side comparison of every model (SPLIT=test: final evaluations)
	$(RUN) compare $(if $(SPLIT),--split $(SPLIT))

redact:  ## Redact TEXT="..." with a trained model (MODEL=e2 optional, WORD_SNAP=1 optional)
	uv run python -m src.serving.redactor $(if $(MODEL),--model $(MODEL)) $(if $(WORD_SNAP),--word-snap) "$(TEXT)"

web-setup:  ## Install the web app's JavaScript dependencies (Node.js 20+; once per clone)
	npm ci --prefix web

export-web:  ## Export MODEL to TF.js + check parity with Keras; DECODE=best deploys the tuned decoding
	uv run python -m src.serving.export_tfjs --check $(if $(MODEL),--model $(MODEL)) $(if $(DECODE),--decode $(DECODE))

hooks:  ## Install the git pre-commit hooks (once per clone)
	uv run pre-commit install

train-gpu:  ## Train CONFIG on an NVIDIA GPU in Docker (Linux/Windows hosts with NVIDIA drivers)
	docker compose --profile gpu run --rm --build trainer-gpu train --config $(CONFIG)

EXPERIMENTS ?= $(sort $(wildcard configs/experiments/*.yaml))
experiments:  ## Train every experiment config in configs/experiments/ (one MLflow run each)
	@for c in $(EXPERIMENTS); do echo "=== $$c ==="; uv run python -m pipelines.cli --config $$c train || exit 1; done

evaluate:  ## Evaluate MODEL (regex_baseline | version | experiment) on SPLIT (validation|test), DECODE=best optional
	$(RUN) evaluate $(if $(MODEL),--model $(MODEL)) $(if $(SPLIT),--split $(SPLIT)) $(if $(DECODE),--decode $(DECODE))

fetch-model:  ## Download the released model (reports/registry/release.json) into artifacts/
	uv run python -m src.serving.model_release fetch

promote:  ## Register MODEL in the MLflow registry as pii-redactor@champion (DECODE=best: tuned decoding)
	$(RUN) promote $(if $(MODEL),--model $(MODEL)) $(if $(DECODE),--decode $(DECODE))

serve:  ## Web app on http://localhost:8000 (+ /chat) with the exported MODEL; HOST=0.0.0.0 for phones on the LAN
	uv run python -m src.serving.server $(if $(MODEL),--model $(MODEL)) $(if $(PORT),--port $(PORT)) $(if $(HOST),--host $(HOST))

monitor:  ## Monitoring report over the web app's telemetry -> reports/monitoring/live.* (TELEMETRY=file)
	uv run python -m src.monitoring.report $(if $(TELEMETRY),--telemetry $(TELEMETRY))

azure-deploy:  ## Deploy the web app to Azure Container Apps with MODEL baked in (MIN_REPLICAS=1 on demo day)
	uv run python scripts/azure_deploy.py deploy $(if $(MODEL),--model $(MODEL)) $(if $(MIN_REPLICAS),--min-replicas $(MIN_REPLICAS))

azure-telemetry:  ## Download the deployed app's telemetry to artifacts/telemetry/azure/
	uv run python scripts/azure_deploy.py telemetry

monitor-simulate:  ## Simulated production week (normal, drift, latency) -> reports/monitoring/simulated_incident.*
	uv run python -m src.monitoring.simulate $(if $(MODEL),--model $(MODEL))

# --- Docker (all platforms; the only way to run Airflow on Windows) -------------------------------
GIT_COMMIT := $(shell git rev-parse --short HEAD 2>/dev/null || echo unknown)
# Generated reports/ don't count as dirty (src/tracking.py: OUTPUT_DIRS).
GIT_DIRTY := $(shell test -z "$$(git status --porcelain --untracked-files=no -- . ':(exclude)reports' 2>/dev/null)" && echo false || echo true)
DOCKER_MOUNTS := -v "$(CURDIR)/data:/app/data" -v "$(CURDIR)/reports:/app/reports" \
	-v "$(CURDIR)/artifacts:/app/artifacts"

docker-build:  ## Build the pipeline image (records the git commit for MLflow lineage)
	docker build -t pii-redaction --build-arg GIT_COMMIT=$(GIT_COMMIT) --build-arg GIT_DIRTY=$(GIT_DIRTY) .

docker-train:  ## Train CONFIG inside the pipeline image (MLflow run stays in the container)
	docker run --rm $(DOCKER_MOUNTS) pii-redaction python -m pipelines.cli train --config $(CONFIG)

latency:  ## Browser p50/p95 latency of the exported MODEL (GPU + software WebGL) -> reports/deployment/
	uv run python -m src.serving.latency $(if $(MODEL),--model $(MODEL))

web-docker-up:  ## Web app in Docker on http://localhost:8000 with the exported MODEL (export-web first)
	GIT_COMMIT=$(GIT_COMMIT) MODEL=$(MODEL) docker compose --profile web up -d --build web
	@echo "Web app: http://localhost:8000   (logs: docker compose logs -f web)"

web-docker-down:  ## Stop the web app container
	docker compose --profile web stop web

airflow-docker-up:  ## Start Airflow (http://localhost:8080) + its MLflow UI (:5001) in Docker
	docker compose up -d --build airflow
	@echo "Airflow: http://localhost:8080   MLflow (Docker runs): http://localhost:5001"

airflow-docker-run:  ## Trigger one DAG run in the Docker Airflow and wait for it (CONFIG=...)
	docker compose exec airflow airflow-run $(CONFIG)

airflow-docker-logs:  ## Follow the Docker Airflow logs
	docker compose logs -f airflow

airflow-docker-down:  ## Stop Docker Airflow (keeps its state; add -v to docker compose down to wipe)
	docker compose down

clean:  ## Remove caches (keeps data, MLflow runs and Airflow state)
	rm -rf .pytest_cache .ruff_cache
	find . -name __pycache__ -type d -not -path './.venv/*' -prune -exec rm -rf {} +
