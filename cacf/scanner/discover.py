"""File discovery — recursive directory scan."""

from __future__ import annotations

import os
from pathlib import Path

from cacf.logging_util import get_logger
from cacf.models import ScannedFile

log = get_logger(__name__)


def scan_directory(input_path: str | Path) -> list[ScannedFile]:
    """Recursively discover files under *input_path*.

    Returns paths relative to the input root, using forward slashes.
    Symlinks are not followed. Empty directories are ignored (no entries).
    """
    root = Path(input_path).resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Input path is not a directory: {root}")

    files: list[ScannedFile] = []
    for dirpath, _dirnames, filenames in os.walk(root, followlinks=False):
        for name in filenames:
            abs_path = Path(dirpath) / name
            try:
                st = abs_path.stat()
            except OSError as exc:
                log.warning("Skipping unreadable file %s: %s", abs_path, exc)
                continue
            if not abs_path.is_file():
                continue
            rel = abs_path.relative_to(root).as_posix()
            files.append(
                ScannedFile(
                    abs_path=str(abs_path),
                    rel_path=rel,
                    size=int(st.st_size),
                    mtime=float(st.st_mtime),
                )
            )

    files.sort(key=lambda f: f.rel_path)
    log.info("Scanned %d files under %s", len(files), root)
    return files
