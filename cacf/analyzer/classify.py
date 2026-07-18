"""Heuristic file type classification."""

from __future__ import annotations

from cacf.models import FileCategory

_CODE_EXT = {
    "py", "js", "ts", "tsx", "jsx", "java", "c", "cpp", "h", "hpp", "cs", "go",
    "rs", "rb", "php", "swift", "kt", "scala", "sh", "bash", "ps1", "sql",
    "html", "htm", "css", "scss", "vue", "svelte", "r", "m", "mm",
}

_TEXT_EXT = {
    "txt", "md", "markdown", "rst", "log", "csv", "tsv", "json", "xml", "yaml",
    "yml", "toml", "ini", "cfg", "conf", "properties", "gitignore", "env",
}

_DOC_EXT = {
    "pdf", "doc", "docx", "ppt", "pptx", "xls", "xlsx", "odt", "ods", "odp",
    "rtf", "epub",
}

_IMAGE_EXT = {
    "png", "jpg", "jpeg", "gif", "bmp", "webp", "tiff", "tif", "ico", "svg",
    "heic", "avif",
}

_AUDIO_EXT = {"mp3", "flac", "wav", "ogg", "aac", "m4a", "wma", "aiff"}

_VIDEO_EXT = {"mp4", "mkv", "avi", "mov", "webm", "wmv", "m4v", "flv"}

_ARCHIVE_EXT = {
    "zip", "rar", "7z", "tar", "gz", "tgz", "bz2", "xz", "lz4", "zst", "cab",
}

_BINARY_EXT = {
    "exe", "dll", "so", "dylib", "bin", "iso", "img", "dat", "db", "sqlite",
    "wasm", "class", "o", "a", "lib",
}

_MAGIC_TO_CATEGORY: dict[str, FileCategory] = {
    "png": FileCategory.IMAGE,
    "jpeg": FileCategory.IMAGE,
    "gif": FileCategory.IMAGE,
    "bmp": FileCategory.IMAGE,
    "webp": FileCategory.IMAGE,
    "wav": FileCategory.AUDIO,
    "flac": FileCategory.AUDIO,
    "mp3": FileCategory.AUDIO,
    "ogg": FileCategory.AUDIO,
    "mp4": FileCategory.VIDEO,
    "avi": FileCategory.VIDEO,
    "pdf": FileCategory.DOCUMENT,
    "zip": FileCategory.ARCHIVE,
    "rar": FileCategory.ARCHIVE,
    "7z": FileCategory.ARCHIVE,
    "gzip": FileCategory.ARCHIVE,
    "bzip2": FileCategory.ARCHIVE,
    "xz": FileCategory.ARCHIVE,
    "sqlite": FileCategory.BINARY,
    "pe": FileCategory.BINARY,
    "elf": FileCategory.BINARY,
}

# Magic labels that usually mean already-compressed / poor candidates
ALREADY_COMPRESSED_MAGIC = frozenset({
    "png", "jpeg", "gif", "webp", "mp3", "flac", "ogg", "mp4", "avi",
    "zip", "rar", "7z", "gzip", "bzip2", "xz",
})


def classify(extension: str, magic: str, header: bytes | None = None) -> FileCategory:
    """Classify using extension first, then magic, then a weak text heuristic."""
    ext = extension.lower().lstrip(".")
    if ext in _CODE_EXT:
        return FileCategory.CODE
    if ext in _TEXT_EXT:
        return FileCategory.TEXT
    if ext in _DOC_EXT:
        return FileCategory.DOCUMENT
    if ext in _IMAGE_EXT:
        return FileCategory.IMAGE
    if ext in _AUDIO_EXT:
        return FileCategory.AUDIO
    if ext in _VIDEO_EXT:
        return FileCategory.VIDEO
    if ext in _ARCHIVE_EXT:
        return FileCategory.ARCHIVE
    if ext in _BINARY_EXT:
        return FileCategory.BINARY

    if magic in _MAGIC_TO_CATEGORY:
        return _MAGIC_TO_CATEGORY[magic]

    if header is not None and _looks_like_text(header):
        return FileCategory.TEXT

    return FileCategory.UNKNOWN


def _looks_like_text(data: bytes) -> bool:
    if not data:
        return True
    sample = data[:4096]
    if b"\x00" in sample:
        return False
    # Allow common whitespace / printable ASCII + some high bytes for UTF-8
    printable = sum(1 for b in sample if 9 <= b <= 13 or 32 <= b <= 126 or b >= 128)
    return (printable / len(sample)) >= 0.85
