"""Passthrough (store raw) codec."""

from __future__ import annotations

from cacf.models import CodecName


class RawCodec:
    name = CodecName.RAW

    def compress(self, data: bytes) -> bytes:
        return data

    def decompress(self, data: bytes) -> bytes:
        return data
