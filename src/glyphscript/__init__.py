"""GlyphScript: a first-class DSL for ASCII art.

This is the M0 foundation: canonical values, serialization, and hashing.
"""

from .canonical import CanonicalError, canonical_bytes, canonical_json, sha256_canonical, sha256_hex
from .model import Art, Cell, Manifest, Profile

__all__ = [
    "Art",
    "CanonicalError",
    "Cell",
    "Manifest",
    "Profile",
    "canonical_bytes",
    "canonical_json",
    "sha256_canonical",
    "sha256_hex",
]
