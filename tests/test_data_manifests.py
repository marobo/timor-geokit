"""Raw source files are committed and immutable: they must match their manifests byte for byte."""

import hashlib
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "data" / "sources"
RAW = ROOT / "data" / "raw"


def _manifests() -> list[dict[str, Any]]:
    return [yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(SOURCES.glob("*.yaml"))]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def test_manifests_exist() -> None:
    keys = {m["key"] for m in _manifests()}
    assert {"hdx-codab-tls-v01", "legacy-timor-geodata-2023"} <= keys


@pytest.mark.parametrize("manifest", _manifests(), ids=lambda m: m["key"])
def test_files_match_checksums(manifest: dict[str, Any]) -> None:
    folder = RAW / manifest["key"]
    for entry in manifest["files"]:
        path = folder / entry["path"]
        assert path.is_file(), f"missing raw file {path}"
        assert _sha256(path) == entry["sha256"], f"checksum mismatch: {path}"


@pytest.mark.parametrize("manifest", _manifests(), ids=lambda m: m["key"])
def test_no_unlisted_files(manifest: dict[str, Any]) -> None:
    folder = RAW / manifest["key"]
    listed = {entry["path"] for entry in manifest["files"]}
    present = {p.name for p in folder.iterdir() if p.is_file()}
    assert present == listed, f"unlisted files in {folder}: {present - listed}"


def test_aldeia_points_not_committed() -> None:
    """Decision Q4 (2026-12-11): aldeia points are excluded from the repository."""
    assert not list(RAW.rglob("Aldeia.*"))


@pytest.mark.parametrize("manifest", _manifests(), ids=lambda m: m["key"])
def test_manifest_records_license_position(manifest: dict[str, Any]) -> None:
    assert "license" in manifest
