"""LZMA2-style codec via stdlib lzma."""

from __future__ import annotations

import lzma

from cacf.models import CodecName


class LzmaCodec:
    name = CodecName.LZMA

    def __init__(self, preset: int = 6) -> None:
        self.preset = preset

    def compress(self, data: bytes) -> bytes:
        return lzma.compress(data, format=lzma.FORMAT_XZ, preset=self.preset)

    def decompress(self, data: bytes) -> bytes:
        return lzma.decompress(data)
