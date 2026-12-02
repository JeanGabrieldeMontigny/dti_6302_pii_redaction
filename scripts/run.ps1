<#
.SYNOPSIS
    Task runner for Windows: the same tasks as the Makefile, without needing `make`.

.DESCRIPTION
    Run through the wrapper (no execution-policy changes needed), from the repository root:
        scripts\run.cmd <task> [-Config <path>]

    Examples:
        scripts\run.cmd help
        scripts\run.cmd data
        scripts\run.cmd train -Config configs/experiments/e1_small_cnn_subset.yaml
        scripts\run.cmd airflow-docker-up
        scripts\run.cmd airflow-docker-run -Config configs/experiments/e1_small_cnn_subset.yaml
        scripts\run.cmd redact -Text "Hi, I'm Joseph Zarecki, call me at 727-360-0442"
        scripts\run.cmd redact -Model e2 -WordSnap -Text "..."
        scripts\run.cmd train-gpu -Config configs/experiments/e2_dilated_cnn.yaml
        scripts\run.cmd evaluate -Model e2 -Decode best -Split test
#>
[CmdletBinding()]
param(
    [Parameter(Position = 0)] [string] $Task = "help",
    [string] $Config = "configs/default.yaml",
    [string] $Text,
    [string] $Model,
    [string] $Split,
    [string] $Decode,
    [string] $MinReplicas,
    [switch] $WordSnap
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$env:MLFLOW_DISABLE_AGENT_HINT = "1"
if (-not $env:TF_CPP_MIN_LOG_LEVEL) { $env:TF_CPP_MIN_LOG_LEVEL = "2" }

function Invoke-Native {
    param([string] $Exe, [string[]] $Arguments)
    Write-Host "> $Exe $($Arguments -join ' ')" -ForegroundColor DarkGray
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "'$Exe $($Arguments -join ' ')' failed (exit code $LASTEXITCODE)" }
}

function Invoke-Pipeline {
    param([string[]] $Steps, [string] $Cfg = $Config)
    Invoke-Native "uv" (@("run", "python", "-m", "pipelines.cli", "--config", $Cfg) + $Steps)
}

function Get-GitLineage {
    $commit = (git rev-parse --short HEAD 2>$null)
    if (-not $commit) { $commit = "unknown" }
    $status = (git status --porcelain --untracked-files=no -- . ':(exclude)reports' 2>$null)  # reports/ are outputs
    $dirty = if ($status) { "true" } else { "false" }
    return @{ Commit = $commit; Dirty = $dirty }
}

# Name -> (description, action). Keep in sync with the Makefile.
$Tasks = [ordered]@{
    "help"                = @("List tasks", { Show-Help })
    "setup"               = @("Create .venv and install locked dependencies (uv sync)", {
            Invoke-Native "uv" @("sync") })
    "lint"                = @("Ruff lint + format check (same as CI)", {
            Invoke-Native "uv" @("run", "ruff", "check", ".")
            Invoke-Native "uv" @("run", "ruff", "format", "--check", ".") })
    "format"              = @("Auto-format code", {
            Invoke-Native "uv" @("run", "ruff", "format", ".")
            Invoke-Native "uv" @("run", "ruff", "check", "--fix", ".") })
    "test"                = @("Unit, integration and smoke tests", {
            Invoke-Native "uv" @("run", "pytest") })
    "test-fast"           = @("Tests without the web ones (what CI runs on pull requests)", {
            Invoke-Native "uv" @("run", "pytest", "-m", "not web") })
    "data"                = @("Download, validate and split the data", {
            Invoke-Pipeline @("ingest", "validate_raw", "preprocess", "validate_processed") })
    "validate"            = @("Re-run data validation", {
            Invoke-Pipeline @("validate_raw", "validate_processed") })
    "baseline"            = @("Evaluate the regex baseline (logs to MLflow)", {
            Invoke-Pipeline @("evaluate_baseline") })
    "train"               = @("Train + evaluate one Keras model (-Config configs/experiments/<name>.yaml)", {
            Invoke-Pipeline @("train") })
    "experiments"         = @("Train every config in configs/experiments/", {
            Get-ChildItem "configs/experiments/*.yaml" | Sort-Object Name | ForEach-Object {
                Write-Host "=== $($_.Name) ===" -ForegroundColor Cyan
                Invoke-Pipeline @("train") ("configs/experiments/" + $_.Name)
            } })
    "pipeline"            = @("Every step without Airflow (trains -Config; default config is slow)", {
            Invoke-Pipeline @("all") })
    "status"              = @("Progress of running/interrupted trainings (epoch, ETA)", {
            Invoke-Native "uv" @("run", "python", "-m", "pipelines.status") })
    "decode-sweep"        = @("Recall/precision curve for the latest model of -Config", {
            Invoke-Pipeline @("decode_sweep") })
    "epoch-history"       = @("Loss per epoch (CSV + loss curve) of -Config's reported run", {
            Invoke-Pipeline @("epoch_history") })
    "compare"             = @("Side-by-side comparison of every model (-Split test: final evaluations)", {
            $cmpArgs = @("compare")
            if ($Split) { $cmpArgs += @("--split", $Split) }
            Invoke-Pipeline $cmpArgs })
    "evaluate"            = @("Evaluate -Model (regex_baseline|version|experiment) on -Split, -Decode best optional", {
            $evalArgs = @("evaluate")
            if ($Model) { $evalArgs += @("--model", $Model) }
            if ($Split) { $evalArgs += @("--split", $Split) }
            if ($Decode) { $evalArgs += @("--decode", $Decode) }
            Invoke-Pipeline $evalArgs })
    "fetch-model"         = @("Download the released model (reports/registry/release.json) into artifacts/", {
            Invoke-Native "uv" @("run", "python", "-m", "src.serving.model_release", "fetch") })
    "promote"             = @("Register -Model in the MLflow registry as pii-redactor@champion (-Decode best: tuned decoding)", {
            $promoteArgs = @("promote")
            if ($Model) { $promoteArgs += @("--model", $Model) }
            if ($Decode) { $promoteArgs += @("--decode", $Decode) }
            Invoke-Pipeline $promoteArgs })
    "redact"              = @("Redact -Text with a trained model (-Model e2, -WordSnap optional)", {
            if (-not $Text) { throw "pass the text to redact: scripts\run.cmd redact -Text `"...`"" }
            $redactArgs = @("run", "python", "-m", "src.serving.redactor")
            if ($Model) { $redactArgs += @("--model", $Model) }
            if ($WordSnap) { $redactArgs += "--word-snap" }
            Invoke-Native "uv" ($redactArgs + @($Text)) })
    "web-setup"           = @("Install the web app's JavaScript dependencies (Node.js 20+)", {
            Invoke-Native "npm" @("ci", "--prefix", "web") })
    "export-web"          = @("Export -Model to TF.js + check parity with Keras; -Decode best deploys the tuned decoding", {
            $exportArgs = @("run", "python", "-m", "src.serving.export_tfjs", "--check")
            if ($Model) { $exportArgs += @("--model", $Model) }
            if ($Decode) { $exportArgs += @("--decode", $Decode) }
            Invoke-Native "uv" $exportArgs })
    "serve"               = @("Web app on http://localhost:8000 (+ /chat) with the exported -Model; `$env:PII_HOST=0.0.0.0 for phones", {
            $serveArgs = @("run", "python", "-m", "src.serving.server")
            if ($Model) { $serveArgs += @("--model", $Model) }
            Invoke-Native "uv" $serveArgs })
    "monitor"             = @("Monitoring report over the web app's telemetry", {
            Invoke-Native "uv" @("run", "python", "-m", "src.monitoring.report") })
    "diagram"             = @("Re-render reports/figures/architecture.png from the README's Mermaid diagram", {
            Invoke-Native "node" @("web/scripts/render_diagram.mjs", "README.md", "reports/figures/architecture.png") })
    "azure-deploy"        = @("Deploy the web app to Azure Container Apps with -Model baked in (-MinReplicas 1 on demo day)", {
            $azArgs = @("run", "python", "scripts/azure_deploy.py", "deploy")
            if ($Model) { $azArgs += @("--model", $Model) }
            if ($MinReplicas) { $azArgs += @("--min-replicas", $MinReplicas) }
            Invoke-Native "uv" $azArgs })
    "azure-telemetry"     = @("Download the deployed app's telemetry to artifacts/telemetry/azure/", {
            Invoke-Native "uv" @("run", "python", "scripts/azure_deploy.py", "telemetry") })
    "monitor-simulate"    = @("Simulated production week (normal, drift, latency) with -Model", {
            $simArgs = @("run", "python", "-m", "src.monitoring.simulate")
            if ($Model) { $simArgs += @("--model", $Model) }
            Invoke-Native "uv" $simArgs })
    "hooks"               = @("Install the git pre-commit hooks (once per clone)", {
            Invoke-Native "uv" @("run", "pre-commit", "install") })
    "train-gpu"           = @("Train -Config on the NVIDIA GPU (Docker); see docs/HOW_TO_RUN.md", {
            Invoke-Native "docker" @("compose", "--profile", "gpu", "run", "--rm", "--build",
                "trainer-gpu", "train", "--config", $Config) })
    "mlflow"              = @("MLflow UI for local runs on http://localhost:5000", {
            Invoke-Native "uv" @("run", "mlflow", "ui", "--backend-store-uri", "sqlite:///mlflow.db", "--port", "5000") })
    "docker-build"        = @("Build the pipeline image (records the git commit)", {
            $git = Get-GitLineage
            Invoke-Native "docker" @("build", "-t", "pii-redaction",
                "--build-arg", "GIT_COMMIT=$($git.Commit)", "--build-arg", "GIT_DIRTY=$($git.Dirty)", ".") })
    "docker-train"        = @("Train -Config inside the pipeline image", {
            Invoke-Native "docker" @("run", "--rm",
                "-v", "$Root\data:/app/data", "-v", "$Root\reports:/app/reports", "-v", "$Root\artifacts:/app/artifacts",
                "pii-redaction", "python", "-m", "pipelines.cli", "train", "--config", $Config) })
    "latency"             = @("Browser p50/p95 latency of the exported -Model -> reports/deployment/", {
            $latArgs = @("run", "python", "-m", "src.serving.latency")
            if ($Model) { $latArgs += @("--model", $Model) }
            Invoke-Native "uv" $latArgs })
    "web-docker-up"       = @("Web app in Docker on http://localhost:8000 with the exported -Model (export-web first)", {
            $git = Get-GitLineage
            $env:GIT_COMMIT = $git.Commit
            $env:MODEL = $Model
            Invoke-Native "docker" @("compose", "--profile", "web", "up", "-d", "--build", "web")
            Write-Host "Web app: http://localhost:8000   (logs: docker compose logs -f web)" -ForegroundColor Green })
    "web-docker-down"     = @("Stop the web app container", {
            Invoke-Native "docker" @("compose", "--profile", "web", "stop", "web") })
    "airflow-docker-up"   = @("Start Airflow (http://localhost:8080) + its MLflow UI (:5001) in Docker", {
            Invoke-Native "docker" @("compose", "up", "-d", "--build", "airflow")
            Write-Host "Airflow: http://localhost:8080   MLflow (Docker runs): http://localhost:5001" -ForegroundColor Green
            Write-Host "Allow ~30 s for Airflow to start." })
    "airflow-docker-run"  = @("Trigger one DAG run in Docker Airflow and wait for it (-Config ...)", {
            Invoke-Native "docker" @("compose", "exec", "airflow", "airflow-run", $Config) })
    "airflow-docker-logs" = @("Follow the Docker Airflow logs (Ctrl+C to stop following)", {
            Invoke-Native "docker" @("compose", "logs", "-f", "airflow") })
    "airflow-docker-down" = @("Stop Docker Airflow (state is kept in a Docker volume)", {
            Invoke-Native "docker" @("compose", "down") })
    "airflow"             = @("Native Airflow: not supported on Windows (use airflow-docker-up)", {
            throw "Airflow cannot run natively on Windows. Use: scripts\run.cmd airflow-docker-up" })
    "airflow-run"         = @("Native Airflow: not supported on Windows (use airflow-docker-run)", {
            throw "Airflow cannot run natively on Windows. Use: scripts\run.cmd airflow-docker-run -Config <path>" })
}

function Show-Help {
    Write-Host "Usage: scripts\run.cmd <task> [-Config <path>]`n"
    foreach ($name in $Tasks.Keys) { Write-Host ("  {0,-20} {1}" -f $name, $Tasks[$name][0]) }
}

if (-not $Tasks.Contains($Task)) {
    Write-Host "Unknown task '$Task'." -ForegroundColor Red
    Show-Help
    exit 2
}
try {
    & $Tasks[$Task][1]
} catch {
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
