"""Model releases: deterministic zip, checksum, safe unpacking."""

import json
import zipfile

import pytest

from src.serving.model_release import fetch, pack

VERSION = "e2_dilated_cnn-abcd1234"


def _artifacts(root):
    for part, files in (
        ("models", {"model.keras": b"keras", "preprocessing.json": b"{}"}),
        ("web_models", {"model.json": b"{}", "group1-shard1of1.bin": b"\x00\x01"}),
    ):
        d = root / part / VERSION
        d.mkdir(parents=True)
        for name, data in files.items():
            (d / name).write_bytes(data)
        (d / "model_card.json").write_text(json.dumps({"model_version": VERSION}))
    return root


def _local(record, zip_path):
    return record | {"url": zip_path.as_uri()}  # urllib reads file:// URLs too


def test_pack_is_deterministic_and_fetch_restores_both_folders(tmp_path):
    src = _artifacts(tmp_path / "src")
    first = pack(src, VERSION, tmp_path / "out1")
    second = pack(src, VERSION, tmp_path / "out2")
    assert first["sha256"] == second["sha256"]  # same files, same zip
    assert first["url"].endswith(f"/releases/download/model-{VERSION}/{VERSION}.zip")

    dest = tmp_path / "dest"
    fetch(_local(first, tmp_path / "out1" / f"{VERSION}.zip"), dest)
    assert (dest / "models" / VERSION / "model.keras").read_bytes() == b"keras"
    assert (dest / "web_models" / VERSION / "group1-shard1of1.bin").read_bytes() == b"\x00\x01"


def test_fetch_rejects_a_corrupted_download(tmp_path):
    src = _artifacts(tmp_path / "src")
    record = pack(src, VERSION, tmp_path / "out")
    with pytest.raises(ValueError, match="SHA-256"):
        fetch(
            _local(record, tmp_path / "out" / f"{VERSION}.zip") | {"sha256": "0" * 64},
            tmp_path / "d",
        )


def test_fetch_refuses_paths_outside_the_model_folders(tmp_path):
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as zf:
        zf.writestr(f"models/{VERSION}/../../evil.txt", "x")
    from src.serving.model_release import sha256

    record = {"model_version": VERSION, "asset": "bad.zip", "bytes": 1, "sha256": sha256(bad)}
    with pytest.raises(ValueError, match="unsafe"):
        fetch(record | {"url": bad.as_uri()}, tmp_path / "dest")
    assert not (tmp_path / "evil.txt").exists()
