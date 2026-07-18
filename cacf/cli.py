"""CACF command-line interface."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from cacf import __version__
from cacf.benchmark import build_report, format_report_text, run_benchmark
from cacf.container import create_archive, extract_archive, list_archive, verify_archive
from cacf.logging_util import setup_logging
from cacf.paths import prompt_path, resolve_archive_path


def _common_options(fn):
    fn = click.option(
        "--log-level",
        type=click.Choice(["info", "debug"], case_sensitive=False),
        default="info",
        show_default=True,
        help="Logging verbosity.",
    )(fn)
    return fn


def _print_create_summary(output_path: Path | str, manifest) -> None:
    click.echo(f"Created {output_path}")
    click.echo(
        f"  files={manifest.stats.file_count} "
        f"original={manifest.stats.original_size} "
        f"archive={manifest.stats.compressed_size} "
        f"ratio={manifest.stats.ratio:.4f} "
        f"time={manifest.stats.compression_time_s:.3f}s"
    )


@click.group()
@click.version_option(__version__, prog_name="cacf")
def main() -> None:
    """Content-Aware Compression Framework — lossless archival CLI.

    Easy path:

      cacf compress --input C:\\MyFolder --output-dir C:\\Archives
      cacf restore  --archive C:\\Archives\\MyFolder.cacf --output C:\\Restored\\MyFolder
      cacf restore  --archive C:\\Archives\\MyFolder.cacf --to-original

    Or run with no flags and type the paths when prompted:

      cacf compress
      cacf restore
    """


@main.command("compress")
@click.option(
    "--input",
    "input_path",
    default=None,
    type=click.Path(exists=True, file_okay=False),
    help="Folder to compress. Omit to be prompted.",
)
@click.option(
    "--output-dir",
    "output_dir",
    default=None,
    type=click.Path(file_okay=False),
    help="Folder where the .cacf archive will be written. Omit to be prompted.",
)
@click.option(
    "--codec-profile",
    type=click.Choice(
        ["auto", "text-heavy", "mixed", "media-heavy", "max-effort"],
        case_sensitive=False,
    ),
    default="auto",
    show_default=True,
)
@click.option("--chunk-size", default=1_048_576, show_default=True, type=int)
@click.option("--enable-dedupe/--no-enable-dedupe", default=True, show_default=True)
@click.option(
    "--manifest-format",
    type=click.Choice(["json", "sqlite"], case_sensitive=False),
    default="json",
    show_default=True,
)
@_common_options
def compress_cmd(
    input_path: str | None,
    output_dir: str | None,
    codec_profile: str,
    chunk_size: int,
    enable_dedupe: bool,
    manifest_format: str,
    log_level: str,
) -> None:
    """Compress a folder into an output folder (easiest entry point).

    Writes ``<output-dir>/<folder-name>.cacf``. If --input / --output-dir
    are omitted, you will be asked for the paths interactively.
    """
    setup_logging(log_level)

    if not input_path:
        click.echo("CACF compress — paste or type your folder paths.")
        click.echo("(You can paste paths copied from File Explorer.)")
        input_folder = prompt_path("Input folder to compress", must_exist=True, is_dir=True)
    else:
        input_folder = Path(input_path).resolve()

    if not output_dir:
        out_folder = prompt_path("Output folder for the archive", must_exist=False, is_dir=True)
    else:
        out_folder = Path(output_dir).expanduser().resolve()

    archive_path = resolve_archive_path(input_folder, out_folder)
    click.echo(f"Compressing:\n  {input_folder}\n-> {archive_path}")

    manifest = create_archive(
        input_folder,
        archive_path,
        codec_profile=codec_profile.lower(),
        chunk_size=chunk_size,
        enable_dedupe=enable_dedupe,
        manifest_format=manifest_format.lower(),
    )
    _print_create_summary(archive_path, manifest)


@main.command("create")
@click.option("--input", "input_path", required=True, type=click.Path(exists=True, file_okay=False), help="Folder to compress.")
@click.option("--output", "output_path", required=True, type=click.Path(dir_okay=False), help="Archive file to create (.cacf).")
@click.option(
    "--codec-profile",
    type=click.Choice(
        ["auto", "text-heavy", "mixed", "media-heavy", "max-effort"],
        case_sensitive=False,
    ),
    default="auto",
    show_default=True,
)
@click.option("--chunk-size", default=1_048_576, show_default=True, type=int, help="Fixed chunk size in bytes.")
@click.option("--enable-dedupe/--no-enable-dedupe", default=True, show_default=True)
@click.option("--enable-benchmark/--no-enable-benchmark", default=False, show_default=True, help="Print benchmark summary after create.")
@click.option(
    "--manifest-format",
    type=click.Choice(["json", "sqlite"], case_sensitive=False),
    default="json",
    show_default=True,
)
@_common_options
def create_cmd(
    input_path: str,
    output_path: str,
    codec_profile: str,
    chunk_size: int,
    enable_dedupe: bool,
    enable_benchmark: bool,
    manifest_format: str,
    log_level: str,
) -> None:
    """Create a .cacf archive from a folder (explicit archive file path)."""
    setup_logging(log_level)
    manifest = create_archive(
        input_path,
        output_path,
        codec_profile=codec_profile.lower(),
        chunk_size=chunk_size,
        enable_dedupe=enable_dedupe,
        manifest_format=manifest_format.lower(),
    )
    _print_create_summary(output_path, manifest)
    if enable_benchmark:
        report = build_report(manifest, archive_path=output_path)
        click.echo(format_report_text(report))


@main.command("list")
@click.argument("archive", type=click.Path(exists=True, dir_okay=False))
@_common_options
def list_cmd(archive: str, log_level: str) -> None:
    """List archive contents and per-file pipeline decisions."""
    setup_logging(log_level)
    manifest = list_archive(archive)
    click.echo(f"Archive: {archive}")
    click.echo(
        f"Profile={manifest.codec_profile} chunk_size={manifest.chunk_size} "
        f"dedupe={manifest.enable_dedupe} files={len(manifest.files)} "
        f"unique_chunks={len(manifest.chunks)}"
    )
    click.echo("-" * 72)
    for f in manifest.files:
        click.echo(
            f"{f.path}\t{f.size}\t{f.category}\t{f.decision}/{f.codec}\t"
            f"ent={f.entropy:.2f}\t{f.reason}"
        )


@main.command("restore")
@click.option(
    "--archive",
    default=None,
    type=click.Path(exists=True, dir_okay=False),
    help="Path to the .cacf archive. Omit to be prompted.",
)
@click.option(
    "--output",
    "extract_path",
    default=None,
    type=click.Path(file_okay=False),
    help="Folder to restore files into. Omit to be prompted (or use --to-original).",
)
@click.option(
    "--to-original",
    is_flag=True,
    default=False,
    help="Restore into the original folder path recorded when the archive was created.",
)
@click.option(
    "--verify/--no-verify",
    default=True,
    show_default=True,
    help="After restore, verify SHA-256 hashes against the archive.",
)
@_common_options
def restore_cmd(
    archive: str | None,
    extract_path: str | None,
    to_original: bool,
    verify: bool,
    log_level: str,
) -> None:
    """Restore a .cacf archive back to a folder (extraction pipeline).

    Examples:

      cacf restore --archive archives\\MyFolder.cacf --output C:\\Restored\\MyFolder

      cacf restore --archive archives\\MyFolder.cacf --to-original

      cacf restore
    """
    setup_logging(log_level)

    if not archive:
        click.echo("CACF restore — paste or type your paths.")
        click.echo("(You can paste paths copied from File Explorer.)")
        archive_path = prompt_path("Archive file (.cacf)", must_exist=True, is_dir=False)
    else:
        archive_path = Path(archive).resolve()

    from cacf.container.reader import ArchiveReader

    reader = ArchiveReader(archive_path)
    source_root = reader.manifest.source_root

    if to_original:
        if not source_root:
            click.echo(
                "This archive has no recorded original path. "
                "Re-compress with a newer CACF, or pass --output.",
                err=True,
            )
            sys.exit(2)
        out = Path(source_root)
        click.echo(f"Restoring to original folder:\n  {out}")
    elif extract_path:
        out = Path(extract_path).expanduser().resolve()
    else:
        if source_root:
            click.echo(f"Original folder recorded in archive:\n  {source_root}")
            choice = input(
                "Restore to original folder? [Y=original / N=choose another]: "
            ).strip().lower()
            if choice in ("", "y", "yes"):
                out = Path(source_root)
            else:
                out = prompt_path("Output folder to restore into", must_exist=False, is_dir=True)
        else:
            out = prompt_path("Output folder to restore into", must_exist=False, is_dir=True)

    out.mkdir(parents=True, exist_ok=True)
    click.echo(f"Extracting:\n  {archive_path}\n-> {out}")
    elapsed = reader.extract(out)
    click.echo(
        f"Restored {len(reader.manifest.files)} files to {out} in {elapsed:.3f}s"
    )

    if verify:
        # Verify reconstructed files on disk against manifest hashes
        from cacf.analyzer.metadata import file_sha256

        errors: list[str] = []
        for entry in reader.manifest.files:
            dest = out / entry.path
            if not dest.is_file():
                errors.append(f"MISSING after restore: {entry.path}")
                continue
            digest = file_sha256(dest)
            if digest != entry.sha256:
                errors.append(f"HASH MISMATCH: {entry.path}")
        if errors:
            click.echo("RESTORE VERIFY FAILED:", err=True)
            for e in errors:
                click.echo(f"  {e}", err=True)
            sys.exit(1)
        click.echo("RESTORE OK — all file hashes match the archive.")


@main.command("extract")
@click.option("--archive", default=None, type=click.Path(exists=True, dir_okay=False), help="Archive file. Omit to be prompted.")
@click.option("--output", "extract_path", default=None, type=click.Path(file_okay=False), help="Folder to restore into. Omit to be prompted.")
@_common_options
def extract_cmd(archive: str | None, extract_path: str | None, log_level: str) -> None:
    """Extract an archive (same as restore, without --to-original helpers)."""
    setup_logging(log_level)
    if not archive:
        click.echo("CACF extract — paste or type your paths.")
        archive_path = prompt_path("Archive file (.cacf)", must_exist=True, is_dir=False)
    else:
        archive_path = Path(archive).resolve()
    if not extract_path:
        out = prompt_path("Output folder to restore into", must_exist=False, is_dir=True)
    else:
        out = Path(extract_path).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    manifest = extract_archive(archive_path, out)
    click.echo(
        f"Extracted {len(manifest.files)} files to {out} "
        f"in {manifest.stats.decompression_time_s:.3f}s"
    )


@main.command("verify")
@click.option("--archive", required=True, type=click.Path(exists=True, dir_okay=False))
@click.option("--source", "source_path", required=True, type=click.Path(exists=True, file_okay=False), help="Original folder to compare against.")
@_common_options
def verify_cmd(archive: str, source_path: str, log_level: str) -> None:
    """Verify archive hashes and exact reconstruction against original files."""
    setup_logging(log_level)
    ok, errors = verify_archive(archive, source_path)
    if ok:
        click.echo("VERIFY OK — all file hashes and bytes match.")
        sys.exit(0)
    click.echo("VERIFY FAILED:", err=True)
    for e in errors:
        click.echo(f"  {e}", err=True)
    sys.exit(1)


@main.command("benchmark")
@click.option("--input", "input_path", required=True, type=click.Path(exists=True, file_okay=False))
@click.option("--output", "report_path", required=True, type=click.Path(dir_okay=False), help="JSON report path.")
@click.option(
    "--codec-profile",
    type=click.Choice(
        ["auto", "text-heavy", "mixed", "media-heavy", "max-effort"],
        case_sensitive=False,
    ),
    default="auto",
    show_default=True,
)
@click.option("--chunk-size", default=1_048_576, show_default=True, type=int)
@click.option("--enable-dedupe/--no-enable-dedupe", default=True, show_default=True)
@click.option(
    "--manifest-format",
    type=click.Choice(["json", "sqlite"], case_sensitive=False),
    default="json",
    show_default=True,
)
@_common_options
def benchmark_cmd(
    input_path: str,
    report_path: str,
    codec_profile: str,
    chunk_size: int,
    enable_dedupe: bool,
    manifest_format: str,
    log_level: str,
) -> None:
    """Run create+extract timing and write a JSON benchmark report."""
    setup_logging(log_level)
    report = run_benchmark(
        input_path,
        report_path,
        codec_profile=codec_profile.lower(),
        chunk_size=chunk_size,
        enable_dedupe=enable_dedupe,
        manifest_format=manifest_format.lower(),
    )
    click.echo(format_report_text(report))
    click.echo(f"Report written to {report_path}")


if __name__ == "__main__":
    main()
