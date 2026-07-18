"""Tests for max-effort competitive lossless encoding."""

from __future__ import annotations

from pathlib import Path

from cacf.codecs import compress_best
from cacf.container import create_archive, verify_archive
from cacf.models import CodecName, FileCategory, FileMeta
from cacf.planner import plan_file


def test_compress_best_on_text() -> None:
    data = (b"hello world\n" * 5000)
    codec, stored, reason = compress_best(data)
    assert codec != CodecName.RAW
    assert len(stored) < len(data) * 0.5
    assert "best" in reason or "savings" in reason


def test_compress_best_on_random_stays_raw() -> None:
    import os

    data = os.urandom(8000)
    codec, stored, _reason = compress_best(data)
    assert codec == CodecName.RAW
    assert stored == data


def test_max_effort_plans_media_competitively() -> None:
    meta = FileMeta(
        path="a.png",
        abs_path="a.png",
        size=1000,
        mtime=0,
        extension="png",
        magic="png",
        sha256="0" * 64,
        entropy=7.9,
        category=FileCategory.IMAGE,
    )
    d = plan_file(meta, profile="max-effort")
    assert d.codec != CodecName.RAW
    assert "max-effort" in d.reason


def test_max_effort_roundtrip(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "notes.txt").write_text("repeatable text " * 2000, encoding="utf-8")
    archive = tmp_path / "out.cacf"
    manifest = create_archive(src, archive, codec_profile="max-effort")
    assert archive.is_file()
    assert any(f.decision in ("brotli", "zstd", "lzma") for f in manifest.files)
    ok, errors = verify_archive(archive, src)
    assert ok, errors
