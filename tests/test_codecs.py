"""Codec round-trip unit tests."""

from __future__ import annotations

import pytest

from cacf.codecs import available_codecs, compress, decompress
from cacf.models import CodecName


@pytest.mark.parametrize("codec", available_codecs())
@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"hello",
        b"x" * 10_000,
        bytes(range(256)) * 40,
    ],
)
def test_codec_roundtrip(codec: CodecName, payload: bytes) -> None:
    stored = compress(codec, payload)
    restored = decompress(codec, stored)
    assert restored == payload
