"""Logging helpers for CACF."""

from __future__ import annotations

import logging
import sys


def setup_logging(level: str = "info") -> None:
    """Configure root logger for CLI use."""
    lvl = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=lvl,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
        force=True,
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
