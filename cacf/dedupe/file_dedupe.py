"""File-level content-hash deduplication helpers."""

from __future__ import annotations

from cacf.models import FileMeta


class FileDedupeIndex:
    """Map content SHA-256 → first path that owns the data."""

    def __init__(self) -> None:
        self._hash_to_path: dict[str, str] = {}

    def seen(self, meta: FileMeta) -> str | None:
        """Return the path of the first file with the same hash, or None."""
        return self._hash_to_path.get(meta.sha256)

    def register(self, meta: FileMeta) -> None:
        if meta.sha256 not in self._hash_to_path:
            self._hash_to_path[meta.sha256] = meta.path

    def is_duplicate(self, meta: FileMeta) -> bool:
        existing = self._hash_to_path.get(meta.sha256)
        return existing is not None and existing != meta.path
