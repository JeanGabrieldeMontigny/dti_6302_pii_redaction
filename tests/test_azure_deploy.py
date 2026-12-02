"""Azure deployment script: the container app spec (no Azure access needed)."""

import argparse
import json
import sys

from src.serving.server import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import azure_deploy  # noqa: E402


def test_app_spec_keeps_the_key_secret_and_one_writer():
    spec = azure_deploy.app_spec(
        argparse.Namespace(min_replicas=0),
        location="canadacentral",
        env_id="/env",
        identity_id="/id",
        registry="r.azurecr.io",
        image="r.azurecr.io/pii-redaction-web:abc-e2",
        env_vars=[("PII_TRUSTED_PROXIES", "1")],
        secrets=[("OPENROUTER_API_KEY", "sk-or-secret")],
    )
    props = spec["properties"]
    (container,) = props["template"]["containers"]
    env = {e["name"]: e for e in container["env"]}
    assert env["OPENROUTER_API_KEY"] == {
        "name": "OPENROUTER_API_KEY",
        "secretRef": "openrouter-api-key",
    }
    assert "sk-or-secret" not in json.dumps(container)  # only in configuration.secrets
    assert env["PII_TRUSTED_PROXIES"]["value"] == "1"
    ingress = props["configuration"]["ingress"]
    assert ingress["targetPort"] == 8000 and ingress["allowInsecure"] is False
    assert props["template"]["scale"]["maxReplicas"] == 1  # single telemetry writer
    assert {p["httpGet"]["path"] for p in container["probes"]} == {"/api/health"}
    (volume,) = props["template"]["volumes"]
    assert f"uid={azure_deploy.CONTAINER_UID}" in volume["mountOptions"]
    assert container["volumeMounts"] == [{"volumeName": "telemetry", "mountPath": "/telemetry"}]


def test_names_are_valid_and_stable():
    suffix = azure_deploy.unique_suffix("sub-1", "rg")
    assert (
        suffix
        == azure_deploy.unique_suffix("sub-1", "rg")
        != azure_deploy.unique_suffix("sub-2", "rg")
    )
    name = f"piiredact{suffix}"
    assert name.isalnum() and name.islower() and 3 <= len(name) <= 24  # storage account rules
