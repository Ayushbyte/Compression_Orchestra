#!/usr/bin/env python3
"""Generate sample test datasets under testdata/."""

from __future__ import annotations

import json
import os
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "testdata"


def _write(path: Path, data: bytes | str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        path.write_text(data, encoding="utf-8")
    else:
        path.write_bytes(data)


def _minimal_png(width: int = 8, height: int = 8) -> bytes:
    """Tiny valid PNG (solid gray)."""

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    raw = b""
    for _ in range(height):
        raw += b"\x00" + bytes([128, 128, 128]) * width
    idat = chunk(b"IDAT", zlib.compress(raw, 9))
    iend = chunk(b"IEND", b"")
    return sig + ihdr + idat + iend


def _minimal_jpeg() -> bytes:
    """Minimal JPEG-like header + high-entropy body (not a full decoder-valid JPEG)."""
    # SOI + APP0-ish + random-ish payload so entropy is high
    header = bytes([0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10]) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    body = bytes((i * 37 + 11) % 256 for i in range(2048))
    return header + body + bytes([0xFF, 0xD9])


def generate_text_code() -> None:
    base = ROOT / "text_code"
    _write(base / "readme.md", "# Hello\n\nThis is a **markdown** file for CACF tests.\n" * 20)
    _write(
        base / "data.json",
        json.dumps({"name": "cacf", "items": list(range(50)), "nested": {"a": 1, "b": [1, 2, 3]}}, indent=2),
    )
    _write(
        base / "app.py",
        'def main():\n    print("hello")\n\nif __name__ == "__main__":\n    main()\n' * 30,
    )
    _write(base / "logs" / "app.log", "INFO starting\n" * 100 + "ERROR boom\n" * 10)
    _write(base / "notes.txt", "plain text " * 200)


def generate_documents() -> None:
    base = ROOT / "documents"
    # PDF-like magic + compressible text payload
    _write(base / "report.pdf", b"%PDF-1.4\n" + (b"1 0 obj\n<< /Type /Catalog >>\nendobj\n" * 40))
    _write(base / "table.csv", "id,name,value\n" + "\n".join(f"{i},item{i},{i * 3}" for i in range(80)))
    _write(base / "config.xml", '<?xml version="1.0"?>\n<root>\n' + "  <item>x</item>\n" * 60 + "</root>\n")
    # ZIP magic (docx-like) with compressible store
    _write(base / "sheet.xlsx", b"PK\x03\x04" + b"fake-office-xml-content-" * 40)


def generate_media() -> None:
    base = ROOT / "media"
    _write(base / "tile.png", _minimal_png())
    _write(base / "photo.jpg", _minimal_jpeg())
    # Fake MP4 ftyp header + noise
    mp4 = b"\x00\x00\x00\x18ftypmp42" + bytes((i * 91) % 256 for i in range(1500))
    _write(base / "clip.mp4", mp4)
    _write(base / "sound.mp3", b"ID3" + bytes((i * 17) % 256 for i in range(1000)))


def generate_mixed() -> None:
    base = ROOT / "mixed"
    _write(base / "code" / "util.py", "x = 1\n" * 50)
    _write(base / "docs" / "note.txt", "mixed folder text\n" * 40)
    _write(base / "assets" / "icon.png", _minimal_png(4, 4))
    _write(base / "data" / "blob.bin", bytes(range(256)) * 4)


def generate_duplicates() -> None:
    base = ROOT / "duplicates"
    payload = ("duplicate payload content for CACF\n" * 100).encode("utf-8")
    _write(base / "a" / "copy1.txt", payload)
    _write(base / "b" / "copy2.txt", payload)
    _write(base / "c" / "copy3.txt", payload)
    _write(base / "unique.txt", b"I am unique\n" * 20)


def main() -> None:
    generate_text_code()
    generate_documents()
    generate_media()
    generate_mixed()
    generate_duplicates()
    print(f"Generated testdata under {ROOT}")
    for dirpath, _, filenames in os.walk(ROOT):
        for name in filenames:
            p = Path(dirpath) / name
            print(f"  {p.relative_to(ROOT)} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
