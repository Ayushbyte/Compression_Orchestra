"""Zstandard codec backend."""

from __future__ import annotations

import zstandard as zstd

from cacf.models import CodecName


class ZstdCodec:
    name = CodecName.ZSTD

    def __init__(self, level: int = 3) -> None:
        self.level = level
        self._cctx = zstd.ZstdCompressor(level=level)
        self._dctx = zstd.ZstdDecompressor()

    def compress(self, data: bytes) -> bytes:
        return self._cctx.compress(data)

    def decompress(self, data: bytes) -> bytes:
        return self._dctx.decompress(data)
