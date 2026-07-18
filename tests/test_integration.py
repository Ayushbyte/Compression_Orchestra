"""End-to-end create / list / extract / verify integration tests."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from cacf.container import create_archive, extract_archive, list_archive, verify_archive

ROOT = Path(__file__).resolve().parents[1]
TESTDATA = ROOT / "testdata"


@pytest.fixture(scope="module", autouse=True)
def ensure_testdata() -> None:
    script = ROOT / "scripts" / "generate_testdata.py"
    subprocess.check_call([sys.executable, str(script)])
    assert (TESTDATA / "text_code").is_dir()


@pytest.mark.parametrize(
    "folder",
    ["text_code", "documents", "media", "mixed", "duplicates"],
)
def test_roundtrip_verify(folder: str, tmp_path: Path) -> None:
    src = TESTDATA / folder
    archive = tmp_path / f"{folder}.cacf"
    out = tmp_path / "out"

    manifest = create_archive(src, archive, enable_dedupe=True, codec_profile="auto")
    assert archive.is_file()
    assert len(manifest.files) > 0

    listed = list_archive(archive)
    assert len(listed.files) == len(manifest.files)

    extract_archive(archive, out)
    ok, errors = verify_archive(archive, src)
    assert ok, errors

    # Also verify extracted tree hashes match source via verify against source
    ok2, errors2 = verify_archive(archive, out)
    # Paths in archive are relative; out has same tree — verify compares source_path/entry.path
    assert ok2, errors2


def test_sqlite_manifest(tmp_path: Path) -> None:
    src = TESTDATA / "text_code"
    archive = tmp_path / "sqlite.cacf"
    create_archive(src, archive, manifest_format="sqlite")
    out = tmp_path / "out"
    extract_archive(archive, out)
    ok, errors = verify_archive(archive, src)
    assert ok, errors


def test_dedupe_reduces_chunks(tmp_path: Path) -> None:
    src = TESTDATA / "duplicates"
    with_dedupe = create_archive(src, tmp_path / "d1.cacf", enable_dedupe=True)
    without = create_archive(src, tmp_path / "d0.cacf", enable_dedupe=False)
    assert with_dedupe.stats.unique_chunk_count < without.stats.unique_chunk_count
    # At least one file should be marked dedupe_ref
    assert any(f.decision == "dedupe_ref" for f in with_dedupe.files)
