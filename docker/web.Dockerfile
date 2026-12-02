# syntax=docker/dockerfile:1
# Web app image: the in-browser redaction app, its static files, TF.js, and the telemetry
# collector (src/serving/server.py). The model runs in the user's browser; this container only
# serves files and stores privacy-safe statistics.
#
#   make web-docker-up MODEL=e2          (Windows: scripts\run.cmd web-docker-up -Model e2)
#   -> http://localhost:8000
#
# Two targets:
# - `web` (docker compose): the model is NOT baked in. Export it first (make export-web
#   MODEL=e2); the exported bundles in artifacts/web_models/ are mounted read-only at /models
#   (docker-compose.yml, service `web`).
# - `deploy` (Azure, scripts/azure_deploy.py): one exported bundle baked in, so the image is
#   one exact (code, model) version and a rollback is the previous image. Telemetry is written to /telemetry/events.jsonl, mounted from artifacts/telemetry/ so
# `make monitor` on the host can read it.
#
# The server and the telemetry schema use only the Python standard library, so the image has no
# Python packages to install (tests/test_serving.py checks the copied files import without
# site-packages). Image size: ~210 MB.

# --- TF.js, from the locked web dependencies (dev tools such as Playwright are left out) --------
FROM node:22-bookworm-slim AS tfjs
WORKDIR /build
COPY web/package.json web/package-lock.json ./
RUN npm ci --omit=dev --ignore-scripts --no-audit --no-fund

# --- Runtime --------------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS web
WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PII_HOST=0.0.0.0 \
    PII_PORT=8000 \
    PII_WEB_MODELS=/models \
    PII_TELEMETRY=/telemetry/events.jsonl

RUN useradd --create-home --uid 10001 app \
    && mkdir -p /models /telemetry \
    && chown app /telemetry

# Server code: exactly the modules the serving path imports.
COPY src/__init__.py src/
COPY src/data/__init__.py src/data/schema.py src/data/
COPY src/monitoring/__init__.py src/monitoring/telemetry.py src/monitoring/profile.py src/monitoring/report.py src/monitoring/
COPY src/serving/__init__.py src/serving/server.py src/serving/llm.py src/serving/limits.py src/serving/
# Web app (plain ES modules, no build step) and the one TF.js bundle it imports.
COPY web/index.html web/app.css web/chat.html web/chat.css web/monitor.html web/monitor.css web/
COPY web/src web/src
COPY --from=tfjs /build/node_modules/@tensorflow/tfjs/dist/tf.fesm.min.js web/node_modules/@tensorflow/tfjs/dist/

# The image has no .git: the commit is recorded as a label (docker inspect).
ARG GIT_COMMIT=unknown
LABEL org.opencontainers.image.title="pii-redaction-web" \
      org.opencontainers.image.revision=$GIT_COMMIT

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/api/health' % os.environ['PII_PORT'], timeout=2)"
CMD ["python", "-m", "src.serving.server"]

# --- Deploy image: the selected model baked in -------------------------------------------------
#   docker build -f docker/web.Dockerfile --target deploy \
#     --build-arg MODEL_VERSION=e2_dilated_cnn-c248229c --build-arg GIT_COMMIT=$(git rev-parse --short HEAD) .
# Only the bundle files the server serves are copied, plus the monitoring reference profile
# (per-document counts, no text) for the /monitor dashboard. parity_fixture.json, which holds
# validation text, is left out.
FROM web AS deploy
ARG MODEL_VERSION
RUN test -n "$MODEL_VERSION" || { echo "build arg MODEL_VERSION is required" >&2; exit 1; }
COPY artifacts/web_models/${MODEL_VERSION}/model.json artifacts/web_models/${MODEL_VERSION}/group1-shard1of1.bin artifacts/web_models/${MODEL_VERSION}/preprocessing.json artifacts/web_models/${MODEL_VERSION}/model_card.json artifacts/web_models/${MODEL_VERSION}/monitoring_reference.json /models/${MODEL_VERSION}/
ENV PII_MODEL=${MODEL_VERSION}
LABEL org.opencontainers.image.version=$MODEL_VERSION
