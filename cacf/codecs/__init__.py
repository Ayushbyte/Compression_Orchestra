"""Codec registry with normal and max-effort backends."""

from __future__ import annotations

from cacf.codecs.brotli_codec import BrotliCodec
from cacf.codecs.lzma_codec import LzmaCodec
from cacf.codecs.raw import RawCodec
from cacf.codecs.zstd import ZstdCodec
from cacf.models import CodecName

_RAW = RawCodec()

_NORMAL: dict[CodecName, object] = {
    CodecName.RAW: _RAW,
    CodecName.ZSTD: ZstdCodec(level=3),
    CodecName.BROTLI: BrotliCodec(quality=5),
    CodecName.LZMA: LzmaCodec(preset=6),
}

_MAX_EFFORT: dict[CodecName, object] = {
    CodecName.RAW: _RAW,
    CodecName.ZSTD: ZstdCodec(level=19),
    CodecName.BROTLI: BrotliCodec(quality=11),
    CodecName.LZMA: LzmaCodec(preset=9),
}

# Codecs to race in max-effort competitive mode (exclude raw; raw is always a candidate)
_COMPETE: tuple[CodecName, ...] = (CodecName.ZSTD, CodecName.BROTLI, CodecName.LZMA)


def _registry(effort: str = "normal") -> dict[CodecName, object]:
    return _MAX_EFFORT if effort == "max" else _NORMAL


def get_codec(name: CodecName | str, *, effort: str = "normal"):
    if isinstance(name, str):
        name = CodecName(name)
    reg = _registry(effort)
    try:
        return reg[name]
    except KeyError as exc:
        raise KeyError(f"Unknown codec: {name}") from exc


def compress(name: CodecName | str, data: bytes, *, effort: str = "normal") -> bytes:
    return get_codec(name, effort=effort).compress(data)  # type: ignore[attr-defined]


def decompress(name: CodecName | str, data: bytes) -> bytes:
    # Decompressors are format-compatible across levels
    return get_codec(name, effort="normal").decompress(data)  # type: ignore[attr-defined]


def available_codecs() -> list[CodecName]:
    return list(_NORMAL.keys())


def compress_best(
    data: bytes,
    *,
    preferred: CodecName | None = None,
    min_savings: float = 0.01,
) -> tuple[CodecName, bytes, str]:
    """Try max-effort codecs and return (codec, stored_bytes, reason).

    Keeps raw unless compression saves at least *min_savings* (fraction of size).
    """
    if not data:
        return CodecName.RAW, data, "empty payload"

    best_name = CodecName.RAW
    best_data = data
    best_len = len(data)

    order: list[CodecName] = []
    if preferred and preferred != CodecName.RAW and preferred in _COMPETE:
        order.append(preferred)
    for c in _COMPETE:
        if c not in order:
            order.append(c)

    tried: list[str] = []
    for name in order:
        stored = compress(name, data, effort="max")
        tried.append(f"{name.value}={len(stored)}")
        if len(stored) < best_len:
            best_name = name
            best_data = stored
            best_len = len(stored)

    if best_name == CodecName.RAW:
        return CodecName.RAW, data, f"no gain ({', '.join(tried)})"

    savings = 1.0 - (best_len / len(data))
    if savings < min_savings:
        return (
            CodecName.RAW,
            data,
            f"savings {savings:.2%} < {min_savings:.0%} threshold ({', '.join(tried)})",
        )

    return (
        best_name,
        best_data,
        f"best {best_name.value} savings={savings:.2%} ({', '.join(tried)})",
    )
