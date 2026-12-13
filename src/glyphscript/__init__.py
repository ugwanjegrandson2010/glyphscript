"""GlyphScript: a first-class DSL for ASCII art.

M0 foundations plus M2 rendering/calibration/diff/animation helpers.
"""

from .animation import Film, film_from_frames
from .ansi import style_sgr
from .calibration import Calibration, calibrate, calibration_hash, ramp
from .canonical import CanonicalError, canonical_bytes, canonical_json, sha256_canonical, sha256_hex
from .diff import CellUpdate, diff_count, diff_frames
from .engine import evaluate
from .model import Art, Cell, Manifest, Profile
from .ops import crop, flip_horizontal, flip_vertical, overlay, pad, tile
from .parser import Program, parse_file, parse_source
from .render import render, render_ansi, render_ascii, render_unicode
from .width import char_width, text_width

__all__ = [
    "Art",
    "Calibration",
    "CanonicalError",
    "Cell",
    "CellUpdate",
    "Film",
    "Manifest",
    "Profile",
    "Program",
    "calibrate",
    "canonical_bytes",
    "canonical_json",
    "char_width",
    "crop",
    "calibration_hash",
    "diff_count",
    "diff_frames",
    "evaluate",
    "film_from_frames",
    "flip_horizontal",
    "flip_vertical",
    "overlay",
    "pad",
    "parse_file",
    "parse_source",
    "ramp",
    "render",
    "render_ansi",
    "render_ascii",
    "render_unicode",
    "sha256_canonical",
    "sha256_hex",
    "style_sgr",
    "text_width",
    "tile",
]
