"""JSON manifest serialization."""

from __future__ import annotations

import json

from cacf.models import ArchiveManifest


def dumps_manifest(manifest: ArchiveManifest) -> bytes:
    return json.dumps(manifest.to_dict(), indent=2, sort_keys=True).encode("utf-8")


def loads_manifest(data: bytes) -> ArchiveManifest:
    return ArchiveManifest.from_dict(json.loads(data.decode("utf-8")))
