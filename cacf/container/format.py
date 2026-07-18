"""CACF archive binary format constants."""

from __future__ import annotations

import struct

MAGIC = b"CACF0001"
MAGIC_LEN = 8
FLAGS_STRUCT = struct.Struct("<I")  # uint32 little-endian
LENGTH_STRUCT = struct.Struct("<Q")  # uint64 little-endian
FOOTER_HASH_LEN = 32

FLAG_MANIFEST_SQLITE = 0x01


def pack_header(flags: int, manifest_len: int) -> bytes:
    return MAGIC + FLAGS_STRUCT.pack(flags) + LENGTH_STRUCT.pack(manifest_len)


def unpack_header(data: bytes) -> tuple[int, int]:
    """Return (flags, manifest_len). Expects first 20 bytes."""
    if len(data) < 20:
        raise ValueError("Archive header too short")
    if data[:MAGIC_LEN] != MAGIC:
        raise ValueError(f"Bad magic: {data[:MAGIC_LEN]!r}")
    flags = FLAGS_STRUCT.unpack_from(data, MAGIC_LEN)[0]
    manifest_len = LENGTH_STRUCT.unpack_from(data, MAGIC_LEN + 4)[0]
    return flags, manifest_len
