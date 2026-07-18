"""Analyzer and planner unit tests."""

from __future__ import annotations

from cacf.analyzer.classify import classify
from cacf.analyzer.entropy import shannon_entropy
from cacf.analyzer.metadata import detect_magic
from cacf.models import CodecName, DecisionKind, FileCategory, FileMeta
from cacf.planner import plan_file


def test_shannon_entropy_bounds() -> None:
    assert shannon_entropy(b"") == 0.0
    assert shannon_entropy(b"aaaa") < 1.0
    assert shannon_entropy(bytes(range(256))) > 7.9


def test_magic_png() -> None:
    assert detect_magic(b"\x89PNG\r\n\x1a\nxxxx") == "png"


def test_classify_code() -> None:
    assert classify("py", "unknown") == FileCategory.CODE
    assert classify("txt", "unknown") == FileCategory.TEXT
    assert classify("jpg", "jpeg") == FileCategory.IMAGE


def test_plan_media_raw() -> None:
    meta = FileMeta(
        path="a.jpg",
        abs_path="a.jpg",
        size=1000,
        mtime=0,
        extension="jpg",
        magic="jpeg",
        sha256="0" * 64,
        entropy=7.9,
        category=FileCategory.IMAGE,
    )
    d = plan_file(meta)
    assert d.codec == CodecName.RAW
    assert d.decision == DecisionKind.STORE_RAW


def test_plan_text_brotli() -> None:
    meta = FileMeta(
        path="a.txt",
        abs_path="a.txt",
        size=1000,
        mtime=0,
        extension="txt",
        magic="unknown",
        sha256="0" * 64,
        entropy=4.0,
        category=FileCategory.TEXT,
    )
    d = plan_file(meta, profile="text-heavy")
    assert d.codec == CodecName.BROTLI
