"""Benchmark report generation."""

from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path
from typing import Any

from cacf.container.reader import extract_archive
from cacf.container.writer import create_archive
from cacf.logging_util import get_logger
from cacf.models import ArchiveManifest

log = get_logger(__name__)


def decision_summary(manifest: ArchiveManifest) -> dict[str, int]:
    counts: dict[str, int] = {}
    for f in manifest.files:
        counts[f.decision] = counts.get(f.decision, 0) + 1
    return counts


def build_report(
    manifest: ArchiveManifest,
    *,
    decompression_time_s: float | None = None,
    archive_path: str | None = None,
) -> dict[str, Any]:
    stats = manifest.stats
    decomp = (
        decompression_time_s
        if decompression_time_s is not None
        else stats.decompression_time_s
    )
    return {
        "archive_path": archive_path,
        "original_size": stats.original_size,
        "compressed_size": stats.compressed_size,
        "compression_ratio": stats.ratio,
        "compression_time_s": stats.compression_time_s,
        "decompression_time_s": decomp,
        "file_count": stats.file_count,
        "unique_chunk_count": stats.unique_chunk_count,
        "chunk_refs": stats.chunk_count,
        "codec_profile": manifest.codec_profile,
        "chunk_size": manifest.chunk_size,
        "enable_dedupe": manifest.enable_dedupe,
        "decisions": decision_summary(manifest),
        "files": [
            {
                "path": f.path,
                "size": f.size,
                "category": f.category,
                "entropy": round(f.entropy, 3),
                "decision": f.decision,
                "codec": f.codec,
                "reason": f.reason,
                "chunks": len(f.chunk_ids),
            }
            for f in manifest.files
        ],
    }


def run_benchmark(
    input_path: str | Path,
    report_path: str | Path | None = None,
    *,
    codec_profile: str = "auto",
    chunk_size: int = 1_048_576,
    enable_dedupe: bool = True,
    manifest_format: str = "json",
) -> dict[str, Any]:
    """Create archive to a temp file, extract, and return a benchmark dict."""
    input_path = Path(input_path)
    with tempfile.TemporaryDirectory(prefix="cacf_bench_") as tmp:
        tmp_path = Path(tmp)
        archive = tmp_path / "bench.cacf"
        extract_dir = tmp_path / "out"

        manifest = create_archive(
            input_path,
            archive,
            codec_profile=codec_profile,
            chunk_size=chunk_size,
            enable_dedupe=enable_dedupe,
            manifest_format=manifest_format,
        )
        t0 = time.perf_counter()
        extract_archive(archive, extract_dir)
        decomp = time.perf_counter() - t0
        manifest.stats.decompression_time_s = decomp
        # Refresh compressed size from file
        manifest.stats.compressed_size = archive.stat().st_size

        report = build_report(
            manifest,
            decompression_time_s=decomp,
            archive_path=str(archive),
        )

    if report_path:
        report_path = Path(report_path)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        log.info("Wrote benchmark report to %s", report_path)

    return report


def format_report_text(report: dict[str, Any]) -> str:
    lines = [
        "=== CACF Benchmark ===",
        f"Original size:      {report['original_size']:,} bytes",
        f"Compressed size:    {report['compressed_size']:,} bytes",
        f"Compression ratio:  {report['compression_ratio']:.4f}",
        f"Compression time:   {report['compression_time_s']:.3f} s",
        f"Decompression time: {report['decompression_time_s']:.3f} s",
        f"Files:              {report['file_count']}",
        f"Unique chunks:      {report['unique_chunk_count']}",
        f"Profile:            {report['codec_profile']}",
        f"Dedupe:             {report['enable_dedupe']}",
        "Decisions:",
    ]
    for k, v in sorted(report.get("decisions", {}).items()):
        lines.append(f"  {k}: {v}")
    lines.append("Per-file:")
    for f in report.get("files", []):
        lines.append(
            f"  {f['path']}: {f['decision']}/{f['codec']} "
            f"(ent={f['entropy']}, {f['reason']})"
        )
    return "\n".join(lines)
