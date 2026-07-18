"""SQLite manifest serialization (stored as a complete DB blob in the archive)."""

from __future__ import annotations

import json
import sqlite3
import tempfile
from pathlib import Path

from cacf.models import ArchiveManifest, ArchiveStats, ChunkRecord, FileEntry


def dumps_manifest(manifest: ArchiveManifest) -> bytes:
    with tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False) as tmp:
        path = Path(tmp.name)
    try:
        conn = sqlite3.connect(str(path))
        try:
            cur = conn.cursor()
            cur.executescript(
                """
                CREATE TABLE meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE files (
                    path TEXT PRIMARY KEY,
                    size INTEGER,
                    mtime REAL,
                    sha256 TEXT,
                    category TEXT,
                    entropy REAL,
                    decision TEXT,
                    codec TEXT,
                    chunk_ids TEXT,
                    reason TEXT
                );
                CREATE TABLE chunks (
                    id INTEGER PRIMARY KEY,
                    sha256 TEXT,
                    raw_size INTEGER,
                    stored_size INTEGER,
                    codec TEXT,
                    payload_offset INTEGER,
                    payload_length INTEGER
                );
                """
            )
            meta = {
                "version": manifest.version,
                "created_at": manifest.created_at,
                "codec_profile": manifest.codec_profile,
                "chunk_size": str(manifest.chunk_size),
                "enable_dedupe": "1" if manifest.enable_dedupe else "0",
                "source_root": manifest.source_root,
                "stats": json.dumps(manifest.stats.to_dict()),
            }
            cur.executemany(
                "INSERT INTO meta(key, value) VALUES (?, ?)",
                list(meta.items()),
            )
            for f in manifest.files:
                cur.execute(
                    """
                    INSERT INTO files(
                        path, size, mtime, sha256, category, entropy,
                        decision, codec, chunk_ids, reason
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        f.path,
                        f.size,
                        f.mtime,
                        f.sha256,
                        f.category,
                        f.entropy,
                        f.decision,
                        f.codec,
                        json.dumps(f.chunk_ids),
                        f.reason,
                    ),
                )
            for c in manifest.chunks:
                cur.execute(
                    """
                    INSERT INTO chunks(
                        id, sha256, raw_size, stored_size, codec,
                        payload_offset, payload_length
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        c.id,
                        c.sha256,
                        c.raw_size,
                        c.stored_size,
                        c.codec.value,
                        c.payload_offset,
                        c.payload_length,
                    ),
                )
            conn.commit()
        finally:
            conn.close()
        return path.read_bytes()
    finally:
        path.unlink(missing_ok=True)


def loads_manifest(data: bytes) -> ArchiveManifest:
    with tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False) as tmp:
        path = Path(tmp.name)
        path.write_bytes(data)
    try:
        conn = sqlite3.connect(str(path))
        try:
            cur = conn.cursor()
            meta_rows = dict(cur.execute("SELECT key, value FROM meta").fetchall())
            files: list[FileEntry] = []
            for row in cur.execute(
                """
                SELECT path, size, mtime, sha256, category, entropy,
                       decision, codec, chunk_ids, reason
                FROM files ORDER BY path
                """
            ):
                files.append(
                    FileEntry(
                        path=row[0],
                        size=int(row[1]),
                        mtime=float(row[2]),
                        sha256=row[3],
                        category=row[4],
                        entropy=float(row[5]),
                        decision=row[6],
                        codec=row[7],
                        chunk_ids=json.loads(row[8]),
                        reason=row[9],
                    )
                )
            chunks: list[ChunkRecord] = []
            for row in cur.execute(
                """
                SELECT id, sha256, raw_size, stored_size, codec,
                       payload_offset, payload_length
                FROM chunks ORDER BY id
                """
            ):
                chunks.append(
                    ChunkRecord.from_dict(
                        {
                            "id": row[0],
                            "sha256": row[1],
                            "raw_size": row[2],
                            "stored_size": row[3],
                            "codec": row[4],
                            "payload_offset": row[5],
                            "payload_length": row[6],
                        }
                    )
                )
            stats = ArchiveStats.from_dict(json.loads(meta_rows.get("stats", "{}")))
            return ArchiveManifest(
                version=meta_rows.get("version", "1"),
                created_at=meta_rows.get("created_at", ""),
                codec_profile=meta_rows.get("codec_profile", "auto"),
                chunk_size=int(meta_rows.get("chunk_size", "1048576")),
                enable_dedupe=meta_rows.get("enable_dedupe", "1") == "1",
                source_root=meta_rows.get("source_root", ""),
                files=files,
                chunks=chunks,
                stats=stats,
            )
        finally:
            conn.close()
    finally:
        path.unlink(missing_ok=True)
