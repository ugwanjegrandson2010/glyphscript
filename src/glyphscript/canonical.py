"""Canonical serialization and content hashing for GlyphScript.

Canonical form is compact JSON with sorted object keys, UTF-8 encoding,
and no insignificant whitespace. Hashes are SHA-256 over those bytes.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any


class CanonicalError(ValueError):
    """Raised when a value cannot be represented canonically."""


def _validate(value: Any, path: str = "$") -> None:
    if value is None:
        return
    if isinstance(value, (str, bool, int)):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise CanonicalError(f"{path}: non-finite float is not canonical")
        return
    if isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _validate(item, f"{path}[{index}]")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise CanonicalError(f"{path}: object keys must be strings")
            _validate(item, f"{path}.{key}")
        return
    raise CanonicalError(f"{path}: unsupported type {type(value).__name__}")


def canonical_bytes(value: Any) -> bytes:
    """Return the canonical UTF-8 JSON bytes for *value*."""
    _validate(value)
    try:
        text = json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise CanonicalError(str(exc)) from exc
    return text.encode("utf-8")


def canonical_json(value: Any) -> str:
    """Return canonical JSON text."""
    return canonical_bytes(value).decode("utf-8")


def sha256_hex(data: bytes | str) -> str:
    """Return the lowercase SHA-256 hex digest of bytes or a UTF-8 string."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def sha256_canonical(value: Any) -> str:
    """Return the SHA-256 of the canonical representation of *value*."""
    return sha256_hex(canonical_bytes(value))
