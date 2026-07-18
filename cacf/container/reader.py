"""Archive reader — list, extract, and verify .cacf archives."""

from __future__ import annotations

import hashlib
import time
from pathlib import Path

from cacf.analyzer.metadata import file_sha256
from cacf.codecs import decompress
from cacf.container import format as fmt
from cacf.container import manifest_json, manifest_sqlite
from cacf.logging_util import get_logger
from cacf.models import ArchiveManifest, ChunkRecord, FileEntry

log = get_logger(__name__)


class ArchiveReader:
    """Lazy reader over a .cacf file."""

    def __init__(self, archive_path: str | Path) -> None:
        self.archive_path = Path(archive_path)
        self.manifest: ArchiveManifest
        self._payload: bytes
        self._flags: int
        self._load()

    def _load(self) -> None:
        data = self.archive_path.read_bytes()
        if len(data) < 20 + 8 + fmt.FOOTER_HASH_LEN:
            raise ValueError("Archive too small")
        flags, manifest_len = fmt.unpack_header(data[:20])
        end_manifest = 20 + manifest_len
        if end_manifest + 8 + fmt.FOOTER_HASH_LEN > len(data):
            raise ValueError("Archive truncated (manifest)")
        manifest_bytes = data[20:end_manifest]
        payload_len = fmt.LENGTH_STRUCT.unpack_from(data, end_manifest)[0]
        payload_start = end_manifest + 8
        payload_end = payload_start + payload_len
        if payload_end + fmt.FOOTER_HASH_LEN != len(data):
            # Allow trailing? Strict equality for integrity.
            if payload_end + fmt.FOOTER_HASH_LEN > len(data):
                raise ValueError("Archive truncated (payload)")
            # If longer, still take exact footer at end
            if len(data) - payload_end < fmt.FOOTER_HASH_LEN:
                raise ValueError("Missing footer hash")
        payload = data[payload_start:payload_end]
        footer = data[payload_end : payload_end + fmt.FOOTER_HASH_LEN]
        expected = hashlib.sha256(manifest_bytes + payload).digest()
        if footer != expected:
            raise ValueError("Archive integrity check failed (footer SHA-256 mismatch)")

        if flags & fmt.FLAG_MANIFEST_SQLITE:
            self.manifest = manifest_sqlite.loads_manifest(manifest_bytes)
        else:
            self.manifest = manifest_json.loads_manifest(manifest_bytes)
        self._payload = payload
        self._flags = flags
        log.debug(
            "Loaded archive %s: %d files, %d chunks",
            self.archive_path,
            len(self.manifest.files),
            len(self.manifest.chunks),
        )

    def _chunk_map(self) -> dict[int, ChunkRecord]:
        return {c.id: c for c in self.manifest.chunks}

    def read_chunk(self, chunk: ChunkRecord) -> bytes:
        blob = self._payload[chunk.payload_offset : chunk.payload_offset + chunk.payload_length]
        if len(blob) != chunk.payload_length:
            raise ValueError(f"Chunk {chunk.id} payload truncated")
        raw = decompress(chunk.codec, blob)
        if len(raw) != chunk.raw_size:
            raise ValueError(
                f"Chunk {chunk.id} size mismatch after decompress "
                f"({len(raw)} != {chunk.raw_size})"
            )
        digest = hashlib.sha256(raw).hexdigest()
        if digest != chunk.sha256:
            raise ValueError(f"Chunk {chunk.id} SHA-256 mismatch")
        return raw

    def reconstruct_file(self, entry: FileEntry) -> bytes:
        cmap = self._chunk_map()
        parts: list[bytes] = []
        for cid in entry.chunk_ids:
            if cid not in cmap:
                raise KeyError(f"Missing chunk id {cid} for {entry.path}")
            parts.append(self.read_chunk(cmap[cid]))
        data = b"".join(parts)
        if len(data) != entry.size:
            raise ValueError(
                f"File {entry.path} size mismatch ({len(data)} != {entry.size})"
            )
        digest = hashlib.sha256(data).hexdigest()
        if digest != entry.sha256:
            raise ValueError(f"File {entry.path} SHA-256 mismatch after reconstruct")
        return data

    def extract(self, output_path: str | Path) -> float:
        """Extract all files under *output_path*. Returns decompression time seconds."""
        out_root = Path(output_path)
        out_root.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter()
        for entry in self.manifest.files:
            dest = out_root / entry.path
            dest.parent.mkdir(parents=True, exist_ok=True)
            data = self.reconstruct_file(entry)
            dest.write_bytes(data)
            try:
                import os

                os.utime(dest, (entry.mtime, entry.mtime))
            except OSError:
                pass
            log.debug("Extracted %s (%d bytes)", entry.path, entry.size)
        elapsed = time.perf_counter() - t0
        self.manifest.stats.decompression_time_s = elapsed
        log.info("Extracted %d files to %s in %.2fs", len(self.manifest.files), out_root, elapsed)
        return elapsed


def list_archive(archive_path: str | Path) -> ArchiveManifest:
    return ArchiveReader(archive_path).manifest


def extract_archive(archive_path: str | Path, output_path: str | Path) -> ArchiveManifest:
    reader = ArchiveReader(archive_path)
    reader.extract(output_path)
    return reader.manifest


def verify_archive(
    archive_path: str | Path,
    source_path: str | Path,
) -> tuple[bool, list[str]]:
    """Compare archive file hashes against files under *source_path*.

    Returns (ok, list of error messages).
    """
    reader = ArchiveReader(archive_path)
    source_root = Path(source_path).resolve()
    errors: list[str] = []

    for entry in reader.manifest.files:
        src = source_root / entry.path
        if not src.is_file():
            errors.append(f"MISSING: {entry.path}")
            continue
        digest = file_sha256(src)
        if digest != entry.sha256:
            errors.append(
                f"HASH MISMATCH: {entry.path} (source={digest[:12]}… archive={entry.sha256[:12]}…)"
            )
            continue
        # Also round-trip reconstruct vs source
        try:
            reconstructed = reader.reconstruct_file(entry)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"RECONSTRUCT FAIL: {entry.path}: {exc}")
            continue
        src_bytes = src.read_bytes()
        if reconstructed != src_bytes:
            errors.append(f"BYTE MISMATCH: {entry.path}")

    ok = not errors
    if ok:
        log.info("Verify OK: %d files match", len(reader.manifest.files))
    else:
        log.error("Verify FAILED: %d issues", len(errors))
    return ok, errors
