"""Deduplication package."""

from cacf.dedupe.chunk_dedupe import ChunkStore
from cacf.dedupe.file_dedupe import FileDedupeIndex

__all__ = ["ChunkStore", "FileDedupeIndex"]
