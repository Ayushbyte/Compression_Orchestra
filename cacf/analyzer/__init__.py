"""Analyzer: combine metadata, entropy, and classification."""

from __future__ import annotations

from pathlib import Path

from cacf.analyzer.classify import classify
from cacf.analyzer.entropy import estimate_file_entropy
from cacf.analyzer.metadata import detect_magic, extension_of, file_sha256, read_prefix
from cacf.logging_util import get_logger
from cacf.models import FileMeta, ScannedFile

log = get_logger(__name__)


def analyze_file(scanned: ScannedFile) -> FileMeta:
    """Extract full metadata for one scanned file."""
    header = read_prefix(scanned.abs_path, 64)
    magic = detect_magic(header)
    ext = extension_of(scanned.rel_path)
    category = classify(ext, magic, header)
    entropy = estimate_file_entropy(scanned.abs_path)
    digest = file_sha256(scanned.abs_path)
    meta = FileMeta(
        path=scanned.rel_path,
        abs_path=scanned.abs_path,
        size=scanned.size,
        mtime=scanned.mtime,
        extension=ext,
        magic=magic,
        sha256=digest,
        entropy=entropy,
        category=category,
    )
    log.debug(
        "Analyzed %s cat=%s ent=%.2f magic=%s",
        meta.path,
        meta.category.value,
        meta.entropy,
        meta.magic,
    )
    return meta


def analyze_all(scanned_files: list[ScannedFile]) -> list[FileMeta]:
    return [analyze_file(s) for s in scanned_files]


def analyze_path(path: str | Path, rel_path: str | None = None) -> FileMeta:
    path = Path(path).resolve()
    st = path.stat()
    scanned = ScannedFile(
        abs_path=str(path),
        rel_path=rel_path or path.name,
        size=int(st.st_size),
        mtime=float(st.st_mtime),
    )
    return analyze_file(scanned)
