"""Path helpers for easy compress / restore flows."""

from __future__ import annotations

from pathlib import Path


def resolve_archive_path(input_folder: str | Path, output_dir: str | Path) -> Path:
    """Build ``output_dir/<input_folder_name>.cacf``."""
    input_folder = Path(input_folder).resolve()
    output_dir = Path(output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir / f"{input_folder.name}.cacf"


def prompt_path(label: str, *, must_exist: bool = False, is_dir: bool = True) -> Path:
    """Ask the user for a path on stdin (strips quotes from Explorer paste)."""
    while True:
        raw = input(f"{label}: ").strip().strip('"').strip("'")
        if not raw:
            print("  Please enter a path.")
            continue
        path = Path(raw).expanduser()
        if must_exist and not path.exists():
            print(f"  Path not found: {path}")
            continue
        if must_exist and is_dir and not path.is_dir():
            print(f"  Not a folder: {path}")
            continue
        if must_exist and not is_dir and not path.is_file():
            print(f"  Not a file: {path}")
            continue
        return path.resolve() if path.exists() else path.expanduser().resolve()
