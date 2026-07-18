"""Archive writer — build .cacf from an input folder."""

from __future__ import annotations

import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path

from cacf.analyzer import analyze_file
from cacf.container import format as fmt
from cacf.container import manifest_json, manifest_sqlite
from cacf.dedupe import ChunkStore, FileDedupeIndex
from cacf.logging_util import get_logger
from cacf.models import (
    ArchiveManifest,
    ArchiveStats,
    CodecProfile,
    DecisionKind,
    FileEntry,
    ManifestFormat,
)
from cacf.planner import plan_file
from cacf.scanner import scan_directory

log = get_logger(__name__)


def create_archive(
    input_path: str | Path,
    output_path: str | Path,
    *,
    codec_profile: str = "auto",
    chunk_size: int = 1_048_576,
    enable_dedupe: bool = True,
    manifest_format: str = "json",
) -> ArchiveManifest:
    """Scan, plan, compress, and write a .cacf archive. Returns the manifest."""
    input_path = Path(input_path).resolve()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    profile = CodecProfile(codec_profile)
    mfmt = ManifestFormat(manifest_format)

    t0 = time.perf_counter()
    scanned = scan_directory(input_path)
    store = ChunkStore(enable_dedupe=enable_dedupe)
    file_index = FileDedupeIndex()
    # Map content hash → list of chunk ids (for file-level dedupe)
    hash_to_chunks: dict[str, list[int]] = {}
    hash_to_decision: dict[str, tuple[str, str, str]] = {}  # decision, codec, reason

    files: list[FileEntry] = []
    original_size = 0
    total_chunk_refs = 0

    for scanned_file in scanned:
        meta = analyze_file(scanned_file)
        original_size += meta.size
        decision = plan_file(meta, profile=profile, chunk_size=chunk_size)

        if enable_dedupe and meta.sha256 in hash_to_chunks:
            chunk_ids = hash_to_chunks[meta.sha256]
            prev = hash_to_decision[meta.sha256]
            entry = FileEntry(
                path=meta.path,
                size=meta.size,
                mtime=meta.mtime,
                sha256=meta.sha256,
                category=meta.category.value,
                entropy=meta.entropy,
                decision=DecisionKind.DEDUPE_REF.value,
                codec=prev[1],
                chunk_ids=list(chunk_ids),
                reason=f"file-level dedupe of {file_index.seen(meta) or 'prior file'}",
            )
            files.append(entry)
            total_chunk_refs += len(chunk_ids)
            file_index.register(meta)
            log.debug("Deduped file %s -> %s", meta.path, entry.reason)
            continue

        with open(meta.abs_path, "rb") as f:
            data = f.read()

        if decision.chunk:
            pieces = store.split_file(data, chunk_size)
        else:
            pieces = [data]

        chunk_ids: list[int] = []
        for piece in pieces:
            cid = store.add_bytes(piece, decision, profile=profile.value)
            chunk_ids.append(cid)

        entry = FileEntry(
            path=meta.path,
            size=meta.size,
            mtime=meta.mtime,
            sha256=meta.sha256,
            category=meta.category.value,
            entropy=meta.entropy,
            decision=decision.decision.value,
            codec=decision.codec.value,
            chunk_ids=chunk_ids,
            reason=decision.reason,
        )
        # Reflect actual stored codecs (esp. max-effort competitive / raw fallback)
        if chunk_ids:
            used = [store.chunks[cid] for cid in chunk_ids]
            codecs_used = {c.codec.value for c in used}
            if len(codecs_used) == 1:
                only = used[0].codec.value
                entry.codec = only
                entry.decision = "store_raw" if only == "raw" else only
            if profile.value == "max-effort" and len(used) == 1:
                # Prefer the competitive reason from the chunk path
                entry.reason = f"{decision.reason}; {used[0].codec.value} stored"
        files.append(entry)
        total_chunk_refs += len(chunk_ids)
        hash_to_chunks[meta.sha256] = chunk_ids
        hash_to_decision[meta.sha256] = (
            entry.decision,
            entry.codec,
            entry.reason,
        )
        file_index.register(meta)
        log.info(
            "%s -> %s (%s)",
            meta.path,
            entry.decision,
            entry.reason,
        )

    compression_time = time.perf_counter() - t0
    payload = bytes(store.payload)

    stats = ArchiveStats(
        original_size=original_size,
        compressed_size=0,  # filled after write
        file_count=len(files),
        chunk_count=total_chunk_refs,
        unique_chunk_count=len(store.chunks),
        compression_time_s=compression_time,
    )

    manifest = ArchiveManifest(
        version="1",
        created_at=datetime.now(timezone.utc).isoformat(),
        codec_profile=profile.value,
        chunk_size=chunk_size,
        enable_dedupe=enable_dedupe,
        source_root=str(input_path),
        files=files,
        chunks=store.chunks,
        stats=stats,
    )

    if mfmt == ManifestFormat.SQLITE:
        manifest_bytes = manifest_sqlite.dumps_manifest(manifest)
        flags = fmt.FLAG_MANIFEST_SQLITE
    else:
        manifest_bytes = manifest_json.dumps_manifest(manifest)
        flags = 0

    footer = hashlib.sha256(manifest_bytes + payload).digest()
    header = fmt.pack_header(flags, len(manifest_bytes))
    payload_len = fmt.LENGTH_STRUCT.pack(len(payload))

    with open(output_path, "wb") as out:
        out.write(header)
        out.write(manifest_bytes)
        out.write(payload_len)
        out.write(payload)
        out.write(footer)

    archive_size = output_path.stat().st_size
    manifest.stats.compressed_size = archive_size
    # Rewrite manifest inside archive with final compressed_size if JSON
    # (SQLite same). Re-serialize and rewrite for accurate stats.
    if mfmt == ManifestFormat.SQLITE:
        manifest_bytes = manifest_sqlite.dumps_manifest(manifest)
        flags = fmt.FLAG_MANIFEST_SQLITE
    else:
        manifest_bytes = manifest_json.dumps_manifest(manifest)
        flags = 0
    footer = hashlib.sha256(manifest_bytes + payload).digest()
    header = fmt.pack_header(flags, len(manifest_bytes))
    payload_len = fmt.LENGTH_STRUCT.pack(len(payload))
    with open(output_path, "wb") as out:
        out.write(header)
        out.write(manifest_bytes)
        out.write(payload_len)
        out.write(payload)
        out.write(footer)

    manifest.stats.compressed_size = output_path.stat().st_size
    log.info(
        "Wrote %s (%d bytes, ratio=%.3f, %.2fs)",
        output_path,
        manifest.stats.compressed_size,
        manifest.stats.ratio,
        compression_time,
    )
    return manifest
