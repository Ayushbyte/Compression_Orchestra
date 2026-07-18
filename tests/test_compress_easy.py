"""Tests for easy path helpers and compress command."""

from __future__ import annotations

from pathlib import Path

from click.testing import CliRunner

from cacf.cli import main
from cacf.paths import resolve_archive_path


def test_resolve_archive_path(tmp_path: Path) -> None:
    src = tmp_path / "My Photos"
    src.mkdir()
    out = tmp_path / "archives"
    archive = resolve_archive_path(src, out)
    assert archive == out / "My Photos.cacf"
    assert out.is_dir()


def test_compress_cli(tmp_path: Path) -> None:
    src = tmp_path / "docs"
    src.mkdir()
    (src / "a.txt").write_text("hello " * 50, encoding="utf-8")
    out = tmp_path / "out"
    runner = CliRunner()
    result = runner.invoke(
        main,
        ["compress", "--input", str(src), "--output-dir", str(out)],
    )
    assert result.exit_code == 0, result.output
    assert (out / "docs.cacf").is_file()
    assert "Created" in result.output
