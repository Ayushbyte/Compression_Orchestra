"""Brotli codec backend."""

from __future__ import annotations

import brotli

from cacf.models import CodecName


class BrotliCodec:
    name = CodecName.BROTLI

    def __init__(self, quality: int = 5) -> None:
        self.quality = quality

    def compress(self, data: bytes) -> bytes:
        return brotli.compress(data, quality=self.quality)

    def decompress(self, data: bytes) -> bytes:
        return brotli.decompress(data)
