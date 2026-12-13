"""GlyphScript: a first-class DSL for ASCII art.

This is the M0 foundation: canonical values, serialization, and hashing.
"""

from .canonical import CanonicalError, canonical_bytes, canonical_json, sha256_canonical, sha256_hex
from .engine import evaluate
from .model import Art, Cell, Manifest, Profile
from .ops import crop, flip_horizontal, flip_vertical, overlay, pad, tile
from .parser import Program, parse_file, parse_source
from .render import render, render_ascii

__all__ = [
    "Art",
    "CanonicalError",
    "Cell",
    "Manifest",
    "Profile",
    "Program",
    "canonical_bytes",
    "canonical_json",
    "crop",
    "evaluate",
    "flip_horizontal",
    "flip_vertical",
    "overlay",
    "pad",
    "parse_file",
    "parse_source",
    "render",
    "render_ascii",
    "sha256_canonical",
    "sha256_hex",
    "tile",
]
