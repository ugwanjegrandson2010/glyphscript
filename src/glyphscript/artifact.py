"""File and artifact helpers for GlyphScript."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .canonical import canonical_json


def load_json(path: str | Path) -> Any:
    """Load a UTF-8 JSON document."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json_canonical(path: str | Path, value: Any) -> None:
    """Write compact canonical JSON plus a trailing newline."""
    Path(path).write_text(canonical_json(value) + "\n", encoding="utf-8")


def sha256_file(path: str | Path) -> str:
    """Return the SHA-256 hex digest of a file's raw bytes."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
