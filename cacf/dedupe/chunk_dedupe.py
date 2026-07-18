"""Fixed-size chunking and chunk-level deduplication."""

from __future__ import annotations

from dataclasses import dataclass

from cacf.analyzer.entropy import shannon_entropy
from cacf.analyzer.metadata import sha256_bytes
from cacf.codecs import compress, compress_best
from cacf.models import ChunkRecord, CodecName, DecisionKind, PlanDecision
from cacf.planner.rules import plan_chunk_bytes


@dataclass
class PreparedChunk:
    """In-memory chunk ready to be written (or referenced)."""

    sha256: str
    raw_data: bytes
    stored_data: bytes
    codec: CodecName
    is_new: bool
    chunk_id: int | None = None


class ChunkStore:
    """Deduplicating store of unique chunks -> compressed payload bytes."""

    def __init__(self, enable_dedupe: bool = True) -> None:
        self.enable_dedupe = enable_dedupe
        self._by_hash: dict[str, int] = {}
        self.chunks: list[ChunkRecord] = []
        self.payload = bytearray()

    def add_bytes(
        self,
        data: bytes,
        decision: PlanDecision,
        profile: str = "auto",
    ) -> int:
        """Compress *data* (or reuse existing chunk) and return chunk id."""
        digest = sha256_bytes(data)
        if self.enable_dedupe and digest in self._by_hash:
            return self._by_hash[digest]

        if profile == "max-effort":
            codec, stored, reason = compress_best(data, preferred=decision.codec)
            chunk_plan = PlanDecision(
                decision=DecisionKind.STORE_RAW
                if codec == CodecName.RAW
                else DecisionKind(codec.value),
                codec=codec,
                reason=reason,
                chunk=True,
            )
        else:
            ent = shannon_entropy(data)
            chunk_plan = plan_chunk_bytes(data, ent, profile, parent_codec=decision.codec)
            if chunk_plan.codec == CodecName.RAW:
                stored = data
            else:
                stored = compress(chunk_plan.codec, data)
                if len(stored) >= len(data):
                    chunk_plan = PlanDecision(
                        decision=DecisionKind.STORE_RAW,
                        codec=CodecName.RAW,
                        reason="compression not beneficial; stored raw",
                        chunk=True,
                    )
                    stored = data

        chunk_id = len(self.chunks)
        offset = len(self.payload)
        self.payload.extend(stored)
        record = ChunkRecord(
            id=chunk_id,
            sha256=digest,
            raw_size=len(data),
            stored_size=len(stored),
            codec=chunk_plan.codec,
            payload_offset=offset,
            payload_length=len(stored),
        )
        self.chunks.append(record)
        if self.enable_dedupe:
            self._by_hash[digest] = chunk_id
        return chunk_id

    def split_file(self, data: bytes, chunk_size: int) -> list[bytes]:
        if chunk_size <= 0:
            return [data]
        if len(data) <= chunk_size:
            return [data]
        return [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)]
