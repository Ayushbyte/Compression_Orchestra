"""Shared data models for the CACF pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class FileCategory(str, Enum):
    TEXT = "text"
    CODE = "code"
    DOCUMENT = "document"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    ARCHIVE = "archive"
    BINARY = "binary"
    UNKNOWN = "unknown"


class CodecName(str, Enum):
    RAW = "raw"
    ZSTD = "zstd"
    BROTLI = "brotli"
    LZMA = "lzma"


class DecisionKind(str, Enum):
    STORE_RAW = "store_raw"
    ZSTD = "zstd"
    BROTLI = "brotli"
    LZMA = "lzma"
    DEDUPE_REF = "dedupe_ref"


class CodecProfile(str, Enum):
    AUTO = "auto"
    TEXT_HEAVY = "text-heavy"
    MIXED = "mixed"
    MEDIA_HEAVY = "media-heavy"
    MAX_EFFORT = "max-effort"


class ManifestFormat(str, Enum):
    JSON = "json"
    SQLITE = "sqlite"


@dataclass
class ScannedFile:
    """A file discovered by the scanner (before full analysis)."""

    abs_path: str
    rel_path: str
    size: int
    mtime: float


@dataclass
class FileMeta:
    """Full metadata after analysis."""

    path: str
    abs_path: str
    size: int
    mtime: float
    extension: str
    magic: str
    sha256: str
    entropy: float
    category: FileCategory

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["category"] = self.category.value
        return d


@dataclass
class PlanDecision:
    """Planner output for a file (or how its chunks should be handled)."""

    decision: DecisionKind
    codec: CodecName
    reason: str
    chunk: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision.value,
            "codec": self.codec.value,
            "reason": self.reason,
            "chunk": self.chunk,
        }


@dataclass
class ChunkRecord:
    """One unique chunk stored in the archive payload."""

    id: int
    sha256: str
    raw_size: int
    stored_size: int
    codec: CodecName
    payload_offset: int
    payload_length: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "sha256": self.sha256,
            "raw_size": self.raw_size,
            "stored_size": self.stored_size,
            "codec": self.codec.value,
            "payload_offset": self.payload_offset,
            "payload_length": self.payload_length,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ChunkRecord:
        return cls(
            id=int(d["id"]),
            sha256=d["sha256"],
            raw_size=int(d["raw_size"]),
            stored_size=int(d["stored_size"]),
            codec=CodecName(d["codec"]),
            payload_offset=int(d["payload_offset"]),
            payload_length=int(d["payload_length"]),
        )


@dataclass
class FileEntry:
    """Manifest entry for one original file."""

    path: str
    size: int
    mtime: float
    sha256: str
    category: str
    entropy: float
    decision: str
    codec: str
    chunk_ids: list[int]
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> FileEntry:
        return cls(
            path=d["path"],
            size=int(d["size"]),
            mtime=float(d["mtime"]),
            sha256=d["sha256"],
            category=d["category"],
            entropy=float(d["entropy"]),
            decision=d["decision"],
            codec=d["codec"],
            chunk_ids=[int(x) for x in d["chunk_ids"]],
            reason=d["reason"],
        )


@dataclass
class ArchiveStats:
    original_size: int = 0
    compressed_size: int = 0
    file_count: int = 0
    chunk_count: int = 0
    unique_chunk_count: int = 0
    compression_time_s: float = 0.0
    decompression_time_s: float = 0.0

    @property
    def ratio(self) -> float:
        if self.original_size <= 0:
            return 0.0
        return self.compressed_size / self.original_size

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["ratio"] = self.ratio
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> ArchiveStats:
        if not d:
            return cls()
        return cls(
            original_size=int(d.get("original_size", 0)),
            compressed_size=int(d.get("compressed_size", 0)),
            file_count=int(d.get("file_count", 0)),
            chunk_count=int(d.get("chunk_count", 0)),
            unique_chunk_count=int(d.get("unique_chunk_count", 0)),
            compression_time_s=float(d.get("compression_time_s", 0.0)),
            decompression_time_s=float(d.get("decompression_time_s", 0.0)),
        )


@dataclass
class ArchiveManifest:
    version: str = "1"
    created_at: str = ""
    codec_profile: str = CodecProfile.AUTO.value
    chunk_size: int = 1_048_576
    enable_dedupe: bool = True
    source_root: str = ""  # absolute path of the folder that was compressed
    files: list[FileEntry] = field(default_factory=list)
    chunks: list[ChunkRecord] = field(default_factory=list)
    stats: ArchiveStats = field(default_factory=ArchiveStats)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "created_at": self.created_at,
            "codec_profile": self.codec_profile,
            "chunk_size": self.chunk_size,
            "enable_dedupe": self.enable_dedupe,
            "source_root": self.source_root,
            "files": [f.to_dict() for f in self.files],
            "chunks": [c.to_dict() for c in self.chunks],
            "stats": self.stats.to_dict(),
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ArchiveManifest:
        return cls(
            version=str(d.get("version", "1")),
            created_at=str(d.get("created_at", "")),
            codec_profile=str(d.get("codec_profile", CodecProfile.AUTO.value)),
            chunk_size=int(d.get("chunk_size", 1_048_576)),
            enable_dedupe=bool(d.get("enable_dedupe", True)),
            source_root=str(d.get("source_root", "")),
            files=[FileEntry.from_dict(f) for f in d.get("files", [])],
            chunks=[ChunkRecord.from_dict(c) for c in d.get("chunks", [])],
            stats=ArchiveStats.from_dict(d.get("stats")),
        )
