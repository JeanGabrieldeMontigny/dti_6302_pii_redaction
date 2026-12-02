"""Share a trained model through a GitHub Release instead of Git (models are never committed).

- ``pack``: zips ``artifacts/models/<version>/`` (trained model) and
  ``artifacts/web_models/<version>/`` (browser bundle) deterministically, and writes
  ``reports/registry/release.json`` (tag, download URL, SHA-256). Attach the zip to the release.
- ``fetch``: downloads the zip named in ``release.json``, checks its SHA-256 and unpacks it into
  ``artifacts/``. The repository is public, so no GitHub login is needed.

    uv run python -m src.serving.model_release pack --model e2_dilated_cnn-c248229c
    gh release create <tag> artifacts/releases/<version>.zip ...
    uv run python -m src.serving.model_release fetch        # make fetch-model
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

REPO = "JeanGabrieldeMontigny/dti_6302_pii_redaction"
RELEASE_FILE = "reports/registry/release.json"
PARTS = ("models", "web_models")  # folders under artifacts/ that hold a model version
_EPOCH = (1980, 1, 1, 0, 0, 0)  # fixed timestamps: the same files give the same zip


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pack(artifacts: Path, version: str, out_dir: Path, repo: str = REPO) -> dict:
    """Write ``<out_dir>/<version>.zip`` and return the release record."""
    files = []
    for part in PARTS:
        src = artifacts / part / version
        if not src.is_dir():
            raise FileNotFoundError(f"{src} not found (train and export-web the model first)")
        files += sorted(p for p in src.rglob("*") if p.is_file())
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{version}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in files:
            info = zipfile.ZipInfo(p.relative_to(artifacts).as_posix(), _EPOCH)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, p.read_bytes())
    tag = f"model-{version}"
    return {
        "model_version": version,
        "tag": tag,
        "asset": zip_path.name,
        "url": f"https://github.com/{repo}/releases/download/{tag}/{zip_path.name}",
        "sha256": sha256(zip_path),
        "bytes": zip_path.stat().st_size,
        "contents": [f"{part}/{version}/" for part in PARTS],
    }


def _safe_members(zf: zipfile.ZipFile, version: str) -> list[zipfile.ZipInfo]:
    """Only ``models/<version>/...`` and ``web_models/<version>/...``: no absolute paths,
    ``..`` or other folders (a zip must not write outside its model folders)."""
    members = []
    for info in zf.infolist():
        if info.is_dir():
            continue
        path = PurePosixPath(info.filename)
        if path.is_absolute() or ".." in path.parts or "\\" in info.filename:
            raise ValueError(f"unsafe path in release zip: {info.filename}")
        if len(path.parts) < 3 or path.parts[0] not in PARTS or path.parts[1] != version:
            raise ValueError(f"unexpected file in release zip: {info.filename}")
        members.append(info)
    return members


def fetch(record: dict, artifacts: Path, force: bool = False) -> list[Path]:
    """Download, verify and unpack a release into ``artifacts``. Returns the model folders."""
    version = record["model_version"]
    targets = [artifacts / part / version for part in PARTS]
    if not force and all((t / "model_card.json").exists() for t in targets):
        print(f"{version} is already in {artifacts} (--force to download again)")
        return targets
    with tempfile.TemporaryDirectory() as tmp:
        zip_path = Path(tmp) / record["asset"]
        print(f"Downloading {record['url']} ({record['bytes'] / 1e6:.1f} MB)")
        with urllib.request.urlopen(record["url"], timeout=120) as resp, zip_path.open("wb") as f:
            shutil.copyfileobj(resp, f)
        digest = sha256(zip_path)
        if digest != record["sha256"]:
            raise ValueError(f"SHA-256 mismatch: expected {record['sha256']}, got {digest}")
        with zipfile.ZipFile(zip_path) as zf:
            members = _safe_members(zf, version)
            for t in targets:
                if t.exists():
                    shutil.rmtree(t)
            for info in members:
                dest = artifacts / info.filename
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(zf.read(info))
    print(f"{version}: {', '.join(str(t) for t in targets)}")
    return targets


def main(argv: list[str] | None = None) -> None:
    from src.config import load_config, resolve_path

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack", help="zip a model version and write reports/registry/release.json")
    p.add_argument("--model", required=True, help="model version (e2_dilated_cnn-c248229c)")
    f = sub.add_parser("fetch", help="download the release in release.json into artifacts/")
    f.add_argument("--force", action="store_true", help="download even if already present")
    args = parser.parse_args(argv)

    artifacts = resolve_path(load_config()["artifacts"]["dir"])
    release_file = resolve_path(RELEASE_FILE)
    if args.cmd == "pack":
        record = pack(artifacts, args.model, artifacts / "releases")
        release_file.parent.mkdir(parents=True, exist_ok=True)
        release_file.write_text(json.dumps(record, indent=2) + "\n")
        print(json.dumps(record, indent=2))
    else:
        fetch(json.loads(release_file.read_text()), artifacts, force=args.force)


if __name__ == "__main__":
    main()
