"""Tests for restore / extraction pipeline."""

from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from cacf.cli import main
from cacf.container import create_archive, list_archive


def test_source_root_recorded(tmp_path: Path) -> None:
    src = tmp_path / "photos"
    src.mkdir()
    (src / "a.txt").write_text("hello " * 40, encoding="utf-8")
    archive = tmp_path / "photos.cacf"
    create_archive(src, archive)
    manifest = list_archive(archive)
    assert Path(manifest.source_root) == src.resolve()


def test_restore_cli_to_output(tmp_path: Path) -> None:
    src = tmp_path / "docs"
    src.mkdir()
    (src / "note.txt").write_text("restore me " * 30, encoding="utf-8")
    archive = tmp_path / "docs.cacf"
    create_archive(src, archive)

    out = tmp_path / "restored_docs"
    runner = CliRunner()
    result = runner.invoke(
        main,
        ["restore", "--archive", str(archive), "--output", str(out)],
    )
    assert result.exit_code == 0, result.output
    assert (out / "note.txt").read_text(encoding="utf-8") == "restore me " * 30
    assert "RESTORE OK" in result.output


def test_restore_to_original(tmp_path: Path) -> None:
    src = tmp_path / "orig"
    src.mkdir()
    (src / "x.txt").write_text("exact bytes", encoding="utf-8")
    archive = tmp_path / "orig.cacf"
    create_archive(src, archive)

    # Wipe original contents then restore
    (src / "x.txt").unlink()
    runner = CliRunner()
    result = runner.invoke(
        main,
        ["restore", "--archive", str(archive), "--to-original"],
    )
    assert result.exit_code == 0, result.output
    assert (src / "x.txt").read_text(encoding="utf-8") == "exact bytes"
