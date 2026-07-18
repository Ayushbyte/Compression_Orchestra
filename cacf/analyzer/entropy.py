"""Shannon entropy estimation on a byte sample."""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path


def shannon_entropy(data: bytes) -> float:
    """Return Shannon entropy in bits/byte (0..8)."""
    if not data:
        return 0.0
    counts = Counter(data)
    length = len(data)
    ent = 0.0
    for c in counts.values():
        p = c / length
        ent -= p * math.log2(p)
    return ent


def estimate_file_entropy(path: str | Path, sample_size: int = 65536) -> float:
    """Estimate entropy from up to *sample_size* bytes (start + middle + end)."""
    path = Path(path)
    size = path.stat().st_size
    if size == 0:
        return 0.0
    with open(path, "rb") as f:
        if size <= sample_size:
            return shannon_entropy(f.read())
        third = sample_size // 3
        start = f.read(third)
        mid_pos = max(0, (size // 2) - (third // 2))
        f.seek(mid_pos)
        mid = f.read(third)
        f.seek(max(0, size - third))
        end = f.read(third)
    return shannon_entropy(start + mid + end)
