"""Metadata extraction: extension, magic bytes, SHA-256."""

from __future__ import annotations

import hashlib
from pathlib import Path

# (offset, magic_bytes, label) — checked in order
_MAGIC_SIGNATURES: list[tuple[int, bytes, str]] = [
    (0, b"\x89PNG\r\n\x1a\n", "png"),
    (0, b"\xff\xd8\xff", "jpeg"),
    (0, b"GIF87a", "gif"),
    (0, b"GIF89a", "gif"),
    (0, b"BM", "bmp"),
    (0, b"RIFF", "riff"),  # wav/webp/avi — refined below
    (0, b"%PDF", "pdf"),
    (0, b"PK\x03\x04", "zip"),  # also docx/xlsx/odt
    (0, b"Rar!\x1a\x07", "rar"),
    (0, b"7z\xbc\xaf\x27\x1c", "7z"),
    (0, b"\x1f\x8b", "gzip"),
    (0, b"BZh", "bzip2"),
    (0, b"\xfd7zXZ\x00", "xz"),
    (0, b"fLaC", "flac"),
    (0, b"ID3", "mp3"),
    (0, b"\xff\xfb", "mp3"),
    (0, b"\xff\xf3", "mp3"),
    (0, b"\xff\xf2", "mp3"),
    (0, b"OggS", "ogg"),
    (0, b"\x00\x00\x00\x18ftyp", "mp4"),
    (0, b"\x00\x00\x00\x1cftyp", "mp4"),
    (0, b"\x00\x00\x00 ftyp", "mp4"),
    (0, b"SQLite format 3\x00", "sqlite"),
    (0, b"MZ", "pe"),
    (0, b"\x7fELF", "elf"),
]


def read_prefix(path: str | Path, n: int = 64) -> bytes:
    with open(path, "rb") as f:
        return f.read(n)


def detect_magic(header: bytes) -> str:
    """Return a short magic label or 'unknown'."""
    if len(header) >= 12 and header[:4] == b"RIFF":
        kind = header[8:12]
        if kind == b"WAVE":
            return "wav"
        if kind == b"WEBP":
            return "webp"
        if kind == b"AVI ":
            return "avi"
        return "riff"
    # MP4/MOV often have ftyp at offset 4
    if len(header) >= 12 and header[4:8] == b"ftyp":
        return "mp4"
    for offset, sig, label in _MAGIC_SIGNATURES:
        if len(header) >= offset + len(sig) and header[offset : offset + len(sig)] == sig:
            return label
    return "unknown"


def file_sha256(path: str | Path, chunk_size: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(chunk_size)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extension_of(path: str | Path) -> str:
    return Path(path).suffix.lower().lstrip(".")
