"""Deploy the web app (redaction demo + chat demo) to Azure Container Apps.

    uv run python scripts/azure_deploy.py deploy --model e2 [--min-replicas 1] [--dry-run]
    uv run python scripts/azure_deploy.py telemetry   # events.jsonl for `make monitor`
    uv run python scripts/azure_deploy.py url

What `deploy` does (idempotent: re-running updates in place, each deploy is a new revision):

1. Builds the image from the `deploy` target of docker/web.Dockerfile, with the exported
   model baked in, and pushes it to Azure Container Registry. Tag: <git commit>-<model
   version>. Built with local Docker for linux/amd64 by default (Azure for Students does not
   allow registry builds, ACR Tasks); --build acr builds in the registry instead.
   Refuses a dirty working tree (as evidence runs do), unless --allow-dirty.
2. Creates (once) the resource group, the registry, a storage account with a file share for
   telemetry, a Container Apps environment, and a managed identity that may pull from the
   registry (no registry passwords).
3. Creates or updates the container app: HTTPS-only ingress on port 8000, health probes on
   /api/health, the OpenRouter key as a secret (read from .env or the environment, never put
   in the image), the telemetry share mounted at /telemetry, rate limits that trust Azure's
   proxy for the client address, and 0..1 replicas (one writer for the telemetry file; use
   --min-replicas 1 on demo day to avoid a cold start).

Needs the Azure CLI (`brew install azure-cli`, then `az login`) with the containerapp
extension (`az extension add -n containerapp`). Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.serving.llm import load_dotenv  # noqa: E402
from src.serving.server import find_web_model  # noqa: E402

SECRET_ENV = ("OPENROUTER_API_KEY", "PII_MONITOR_TOKEN")  # stored as Container Apps secrets
PASSTHROUGH_ENV = (
    "OPENROUTER_MODEL",
    "OPENROUTER_MODELS",
    "OPENROUTER_REASONING",
    "OPENROUTER_REASONING_ON",
    "OPENROUTER_PROVIDER",
    "OPENROUTER_ALLOW_FALLBACKS",
    "PII_CHAT_PER_MINUTE",
    "PII_CHAT_GLOBAL_PER_MINUTE",
    "PII_CHAT_CONCURRENCY",
    "PII_TELEMETRY_PER_MINUTE",
)
CONTAINER_UID = 10001  # the image's `app` user (docker/web.Dockerfile)


class Az:
    """Runs `az`, or only prints the commands with --dry-run (secrets masked)."""

    def __init__(self, dry_run: bool, secrets: tuple[str, ...] = ()):
        self.dry_run = dry_run
        self.secrets = [s for s in secrets if s]
        self.exe = shutil.which("az") or "az"
        if not dry_run and not shutil.which("az"):
            sys.exit(
                "Azure CLI not found: `brew install azure-cli` (or aka.ms/azcli), then `az login`"
            )

    def _show(self, args: list[str]) -> str:
        text = shlex.join(["az", *args])
        for s in self.secrets:
            text = text.replace(s, "***")
        return text

    def run(self, *args: str, query: str | None = None, check: bool = True) -> str:
        args = [*args, *(["--query", query, "-o", "tsv"] if query else ["-o", "none"])]
        print(f"$ {self._show(args)}", flush=True)
        if self.dry_run:
            return f"<{query or 'ok'}>"
        proc = subprocess.run([self.exe, *args], capture_output=True, text=True)
        if check and proc.returncode != 0:
            sys.exit(f"az failed ({proc.returncode}):\n{proc.stderr.strip()}")
        return proc.stdout.strip() if proc.returncode == 0 else ""

    def exists(self, *args: str) -> bool:
        if self.dry_run:
            return False
        proc = subprocess.run([self.exe, *args, "-o", "none"], capture_output=True, text=True)
        return proc.returncode == 0


def run_local(dry_run: bool, *args: str) -> None:
    print(f"$ {shlex.join(args)}", flush=True)
    if dry_run:
        return
    if subprocess.run(args, cwd=ROOT).returncode != 0:
        sys.exit(f"{args[0]} {args[1]} failed")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def unique_suffix(subscription: str, group: str) -> str:
    """Registry and storage names are global: derive a stable suffix from subscription + group."""
    return hashlib.sha1(f"{subscription}/{group}".encode()).hexdigest()[:8]


def app_spec(a, *, location, env_id, identity_id, registry, image, env_vars, secrets) -> dict:
    """The container app as `az containerapp create/update --yaml` takes it (JSON is YAML)."""
    return {
        "location": location,
        "identity": {"type": "UserAssigned", "userAssignedIdentities": {identity_id: {}}},
        "properties": {
            "managedEnvironmentId": env_id,
            "configuration": {
                "activeRevisionsMode": "Single",
                "ingress": {
                    "external": True,
                    "targetPort": 8000,
                    "allowInsecure": False,  # HTTP is redirected to HTTPS
                    "transport": "http",
                },
                "registries": [{"server": registry, "identity": identity_id}],
                "secrets": [{"name": k.lower().replace("_", "-"), "value": v} for k, v in secrets],
            },
            "template": {
                "containers": [
                    {
                        "name": "web",
                        "image": image,
                        "resources": {"cpu": 0.5, "memory": "1Gi"},
                        "env": [
                            *(
                                {"name": k, "secretRef": k.lower().replace("_", "-")}
                                for k, _ in secrets
                            ),
                            *({"name": k, "value": v} for k, v in env_vars),
                        ],
                        "probes": [
                            {
                                "type": "Liveness",
                                "httpGet": {"path": "/api/health", "port": 8000},
                                "initialDelaySeconds": 3,
                                "periodSeconds": 30,
                            },
                            {
                                "type": "Readiness",
                                "httpGet": {"path": "/api/health", "port": 8000},
                                "periodSeconds": 10,
                            },
                        ],
                        "volumeMounts": [{"volumeName": "telemetry", "mountPath": "/telemetry"}],
                    }
                ],
                # One replica at most: the telemetry file has a single writer, and the rate
                # limits are per replica.
                "scale": {"minReplicas": a.min_replicas, "maxReplicas": 1},
                "volumes": [
                    {
                        "name": "telemetry",
                        "storageType": "AzureFile",
                        "storageName": "telemetry",
                        # The share is SMB: make it writable by the container's non-root user.
                        "mountOptions": f"uid={CONTAINER_UID},gid={CONTAINER_UID},"
                        "dir_mode=0750,file_mode=0640,nobrl",
                    }
                ],
            },
        },
    }


def names(a, az: Az) -> dict:
    sub = az.run("account", "show", query="id")
    suffix = unique_suffix(sub, a.group)
    return {
        "registry": a.registry or f"piiredact{suffix}",
        "storage": a.storage or f"piiredact{suffix}",
    }


def deploy(a) -> None:
    load_dotenv(ROOT / ".env")
    secrets = [(k, os.environ.get(k, "").strip()) for k in SECRET_ENV]
    if not secrets[0][1]:
        print("warning: OPENROUTER_API_KEY not set: the chat will be disabled", file=sys.stderr)
    if not secrets[1][1]:
        print(
            "warning: PII_MONITOR_TOKEN not set: the /monitor dashboard data is public "
            "(statistics only)",
            file=sys.stderr,
        )
    secrets = [(k, v) for k, v in secrets if v]
    az = Az(a.dry_run, tuple(v for _, v in secrets))

    model_dir = find_web_model(ROOT / "artifacts" / "web_models", a.model)
    model = model_dir.name
    if git("status", "--porcelain", "--", ".", ":!reports") and not a.allow_dirty:
        sys.exit(
            "uncommitted changes: commit first (the image tag names the commit), or --allow-dirty"
        )
    commit = git("rev-parse", "--short", "HEAD") + ("-dirty" if a.allow_dirty else "")
    n = names(a, az)
    image_name = f"pii-redaction-web:{commit}-{model}"
    image = f"{n['registry']}.azurecr.io/{image_name}"
    print(f"Model {model}, image {image}")

    g, loc = a.group, a.location
    az.run("group", "create", "-n", g, "-l", loc)
    if not az.exists("acr", "show", "-n", n["registry"], "-g", g):
        az.run("acr", "create", "-n", n["registry"], "-g", g, "-l", loc, "--sku", "Basic")
    build_args = ["--build-arg", f"MODEL_VERSION={model}", "--build-arg", f"GIT_COMMIT={commit}"]
    dockerfile = ["-f", "docker/web.Dockerfile", "--target", "deploy"]
    if a.build == "acr":  # cloud build: not allowed on Azure for Students subscriptions
        az.run(
            "acr",
            "build",
            "-r",
            n["registry"],
            "-t",
            image_name,
            *dockerfile,
            *build_args,
            str(ROOT),
        )
    else:  # local Docker, for Azure's platform (linux/amd64, also from an Apple silicon Mac)
        az.run("acr", "login", "-n", n["registry"])
        run_local(a.dry_run, "docker", "build", "--platform", "linux/amd64", *dockerfile,
                  *build_args, "-t", image, str(ROOT))  # fmt: skip
        run_local(a.dry_run, "docker", "push", image)

    if not az.exists("storage", "account", "show", "-n", n["storage"], "-g", g):
        az.run(
            "storage", "account", "create", "-n", n["storage"], "-g", g, "-l", loc,
            "--sku", "Standard_LRS", "--kind", "StorageV2", "--min-tls-version", "TLS1_2",
        )  # fmt: skip
    az.run(
        "storage", "share-rm", "create", "--storage-account", n["storage"], "-g", g,
        "-n", "telemetry", "--quota", "5",
    )  # fmt: skip
    storage_key = az.run(
        "storage", "account", "keys", "list", "-n", n["storage"], "-g", g, query="[0].value"
    )
    az.secrets.append(storage_key)

    # ConsumptionOnly: the classic serverless environment. Without a mode, new environments
    # can be "Express", which cannot mount storage (the telemetry share).
    if not az.exists("containerapp", "env", "show", "-n", a.environment, "-g", g):
        az.run(
            "containerapp", "env", "create", "-n", a.environment, "-g", g, "-l", loc,
            "--environment-mode", "ConsumptionOnly",
        )  # fmt: skip
    elif az.run(
        "containerapp", "env", "show", "-n", a.environment, "-g", g,
        query="properties.environmentMode",
    ) == "Express":  # fmt: skip
        sys.exit(
            f"environment {a.environment} is an Express environment, which cannot mount the "
            f"telemetry share: delete it (az containerapp env delete -n {a.environment} -g {g}) "
            "and deploy again"
        )
    az.run(
        "containerapp", "env", "storage", "set", "-n", a.environment, "-g", g,
        "--storage-name", "telemetry", "--azure-file-account-name", n["storage"],
        "--azure-file-account-key", storage_key, "--azure-file-share-name", "telemetry",
        "--access-mode", "ReadWrite",
    )  # fmt: skip
    env_id = az.run("containerapp", "env", "show", "-n", a.environment, "-g", g, query="id")

    identity = f"{a.app}-pull"
    if not az.exists("identity", "show", "-n", identity, "-g", g):
        az.run("identity", "create", "-n", identity, "-g", g, "-l", loc)
    identity_id = az.run("identity", "show", "-n", identity, "-g", g, query="id")
    principal = az.run("identity", "show", "-n", identity, "-g", g, query="principalId")
    registry_id = az.run("acr", "show", "-n", n["registry"], "-g", g, query="id")
    az.run(
        "role", "assignment", "create", "--assignee-object-id", principal,
        "--assignee-principal-type", "ServicePrincipal", "--role", "AcrPull",
        "--scope", registry_id,
    )  # fmt: skip

    env_vars = [("PII_TRUSTED_PROXIES", "1")]  # Container Apps ingress appends the client address
    env_vars += [
        (k, os.environ[k].strip()) for k in PASSTHROUGH_ENV if os.environ.get(k, "").strip()
    ]
    spec = app_spec(
        a,
        location=loc,
        env_id=env_id,
        identity_id=identity_id,
        registry=f"{n['registry']}.azurecr.io",
        image=image,
        env_vars=env_vars,
        secrets=secrets,
    )
    if a.dry_run:
        shown = json.dumps(spec, indent=1)
        for _, value in secrets:
            shown = shown.replace(value, "***")
        print(f"container app spec:\n{shown}")
    action = "update" if az.exists("containerapp", "show", "-n", a.app, "-g", g) else "create"
    # The spec holds the API key: a private temp file, removed right after.
    fd, spec_path = tempfile.mkstemp(suffix=".yaml")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(spec, f, indent=1)
        for attempt in range(4):  # a new AcrPull role assignment takes a minute to apply
            try:
                az.run("containerapp", action, "-n", a.app, "-g", g, "--yaml", spec_path)
                break
            except SystemExit:
                if attempt == 3 or a.dry_run:
                    raise
                print("retrying in 30 s (registry permission still propagating)…")
                time.sleep(30)
    finally:
        os.unlink(spec_path)
    fqdn = az.run(
        "containerapp", "show", "-n", a.app, "-g", g, query="properties.configuration.ingress.fqdn"
    )
    print(f"\nDeployed {model} ({commit}): https://{fqdn}  (chat: https://{fqdn}/chat)")


def pull_telemetry(a) -> None:
    az = Az(a.dry_run)
    n = names(a, az)
    key = az.run(
        "storage", "account", "keys", "list", "-n", n["storage"], "-g", a.group, query="[0].value"
    )
    az.secrets.append(key)
    dest = ROOT / "artifacts" / "telemetry" / "azure"
    dest.mkdir(parents=True, exist_ok=True)
    names_tsv = az.run(
        "storage", "file", "list", "--account-name", n["storage"], "--account-key", key,
        "--share-name", "telemetry", query="[].name",
    )  # fmt: skip
    files = [f for f in names_tsv.split() if f.startswith("events.jsonl")] or ["events.jsonl"]
    for name in files:
        az.run(
            "storage", "file", "download", "--account-name", n["storage"], "--account-key", key,
            "--share-name", "telemetry", "--path", name, "--dest", str(dest / name),
        )  # fmt: skip
    print(f"\nDownloaded to {dest}. Report: make monitor TELEMETRY={dest / 'events.jsonl'}")


def show_url(a) -> None:
    az = Az(a.dry_run)
    fqdn = az.run(
        "containerapp", "show", "-n", a.app, "-g", a.group,
        query="properties.configuration.ingress.fqdn",
    )  # fmt: skip
    print(f"https://{fqdn}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", choices=["deploy", "telemetry", "url"])
    parser.add_argument("--model", default=os.environ.get("MODEL"), help="exported model (prefix)")
    parser.add_argument("--group", default="pii-redaction-rg", help="resource group")
    parser.add_argument("--location", default="canadacentral")
    parser.add_argument("--app", default="pii-redaction-web")
    parser.add_argument("--environment", default="pii-redaction-env")
    parser.add_argument("--registry", help="registry name (default: derived, globally unique)")
    parser.add_argument("--storage", help="storage account name (default: derived)")
    parser.add_argument("--min-replicas", type=int, default=0, choices=[0, 1])
    parser.add_argument(
        "--build",
        choices=["local", "acr"],
        default="local",
        help="build with local Docker and push (default), or in the registry (ACR Tasks)",
    )
    parser.add_argument("--allow-dirty", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="print the az commands only")
    a = parser.parse_args(argv)
    {"deploy": deploy, "telemetry": pull_telemetry, "url": show_url}[a.command](a)


if __name__ == "__main__":
    main()
