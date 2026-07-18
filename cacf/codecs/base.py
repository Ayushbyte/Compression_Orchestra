"""Codec protocol."""

from __future__ import annotations

from typing import Protocol

from cacf.models import CodecName


class Codec(Protocol):
    name: CodecName

    def compress(self, data: bytes) -> bytes:
        ...

    def decompress(self, data: bytes) -> bytes:
        ...
