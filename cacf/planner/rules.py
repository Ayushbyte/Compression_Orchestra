"""Rule-based codec planner."""

from __future__ import annotations

from cacf.analyzer.classify import ALREADY_COMPRESSED_MAGIC
from cacf.logging_util import get_logger
from cacf.models import (
    CodecName,
    CodecProfile,
    DecisionKind,
    FileCategory,
    FileMeta,
    PlanDecision,
)

log = get_logger(__name__)

# Categories that are typically already compressed
_MEDIA_OR_ARCHIVE = {
    FileCategory.IMAGE,
    FileCategory.AUDIO,
    FileCategory.VIDEO,
    FileCategory.ARCHIVE,
}

_TEXTISH = {FileCategory.TEXT, FileCategory.CODE}

_DECISION_FOR_CODEC = {
    CodecName.RAW: DecisionKind.STORE_RAW,
    CodecName.ZSTD: DecisionKind.ZSTD,
    CodecName.BROTLI: DecisionKind.BROTLI,
    CodecName.LZMA: DecisionKind.LZMA,
}


def _thresholds(profile: CodecProfile) -> tuple[float, float]:
    """Return (raw_entropy_floor, brotli_entropy_ceiling) biased by profile."""
    if profile == CodecProfile.TEXT_HEAVY:
        return 7.6, 6.5
    if profile == CodecProfile.MEDIA_HEAVY:
        return 7.2, 5.5
    if profile == CodecProfile.MIXED:
        return 7.4, 6.0
    if profile == CodecProfile.MAX_EFFORT:
        # Rarely skip; competitive encode decides raw vs compressed
        return 7.95, 7.0
    # auto
    return 7.5, 6.2


def plan_file(
    meta: FileMeta,
    profile: CodecProfile | str = CodecProfile.AUTO,
    chunk_size: int = 1_048_576,
) -> PlanDecision:
    """Choose lossless codec strategy for one file."""
    if isinstance(profile, str):
        profile = CodecProfile(profile)

    raw_floor, brotli_ceiling = _thresholds(profile)
    should_chunk = meta.size > chunk_size

    # max-effort: still try compressing media/archives; store layer picks best/raw
    if profile == CodecProfile.MAX_EFFORT:
        if meta.category in _TEXTISH:
            return PlanDecision(
                decision=DecisionKind.BROTLI,
                codec=CodecName.BROTLI,
                reason=f"max-effort text-like ({meta.category.value}); competitive encode",
                chunk=should_chunk,
            )
        return PlanDecision(
            decision=DecisionKind.LZMA,
            codec=CodecName.LZMA,
            reason=f"max-effort competitive (cat={meta.category.value}, magic={meta.magic})",
            chunk=should_chunk,
        )

    # Fast rejection: known compressed formats / media / archives
    if meta.magic in ALREADY_COMPRESSED_MAGIC or meta.category in _MEDIA_OR_ARCHIVE:
        return PlanDecision(
            decision=DecisionKind.STORE_RAW,
            codec=CodecName.RAW,
            reason=f"already-compressed/media (magic={meta.magic}, cat={meta.category.value})",
            chunk=should_chunk,
        )

    # High entropy → raw
    if meta.entropy >= raw_floor:
        return PlanDecision(
            decision=DecisionKind.STORE_RAW,
            codec=CodecName.RAW,
            reason=f"high entropy {meta.entropy:.2f} >= {raw_floor}",
            chunk=should_chunk,
        )

    # Text / code → brotli
    if meta.category in _TEXTISH and meta.entropy <= brotli_ceiling:
        return PlanDecision(
            decision=DecisionKind.BROTLI,
            codec=CodecName.BROTLI,
            reason=f"text-like ({meta.category.value}) entropy {meta.entropy:.2f}",
            chunk=should_chunk,
        )

    if profile == CodecProfile.TEXT_HEAVY and meta.entropy <= brotli_ceiling + 0.5:
        return PlanDecision(
            decision=DecisionKind.BROTLI,
            codec=CodecName.BROTLI,
            reason=f"text-heavy profile entropy {meta.entropy:.2f}",
            chunk=should_chunk,
        )

    # Large low-entropy blobs → lzma
    if meta.size >= 256 * 1024 and meta.entropy <= 5.5:
        return PlanDecision(
            decision=DecisionKind.LZMA,
            codec=CodecName.LZMA,
            reason=f"large low-entropy blob size={meta.size} ent={meta.entropy:.2f}",
            chunk=should_chunk,
        )

    # Documents / unknown / binary with moderate entropy → zstd
    if meta.category == FileCategory.DOCUMENT:
        return PlanDecision(
            decision=DecisionKind.ZSTD,
            codec=CodecName.ZSTD,
            reason="document -> zstd",
            chunk=should_chunk,
        )

    if meta.category in _TEXTISH:
        return PlanDecision(
            decision=DecisionKind.BROTLI,
            codec=CodecName.BROTLI,
            reason=f"text-like fallback ({meta.category.value})",
            chunk=should_chunk,
        )

    return PlanDecision(
        decision=DecisionKind.ZSTD,
        codec=CodecName.ZSTD,
        reason=f"default zstd (cat={meta.category.value}, ent={meta.entropy:.2f})",
        chunk=should_chunk,
    )


def plan_chunk_bytes(
    data: bytes,
    entropy: float,
    profile: CodecProfile | str = CodecProfile.AUTO,
    parent_codec: CodecName | None = None,
) -> PlanDecision:
    """Per-chunk override: very high-entropy chunks stay raw (unless max-effort)."""
    if isinstance(profile, str):
        profile = CodecProfile(profile)

    if profile == CodecProfile.MAX_EFFORT:
        codec = parent_codec or CodecName.LZMA
        return PlanDecision(
            decision=_DECISION_FOR_CODEC[codec],
            codec=codec,
            reason=f"max-effort chunk competitive ({codec.value})",
            chunk=True,
        )

    raw_floor, _ = _thresholds(profile)
    if entropy >= raw_floor:
        return PlanDecision(
            decision=DecisionKind.STORE_RAW,
            codec=CodecName.RAW,
            reason=f"chunk high entropy {entropy:.2f}",
            chunk=True,
        )
    codec = parent_codec or CodecName.ZSTD
    return PlanDecision(
        decision=_DECISION_FOR_CODEC[codec],
        codec=codec,
        reason=f"chunk inherits {codec.value}",
        chunk=True,
    )
