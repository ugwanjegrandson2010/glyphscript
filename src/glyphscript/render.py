"""Rendering for GlyphScript M0/M1/M2."""

from __future__ import annotations

from typing import Any

from .ansi import style_sgr
from .model import Art, Profile
from .width import text_width


def _usable_text(glyph: str, mode: str, ambiguous_width: int) -> str:
    width = text_width(glyph, ambiguous_width)
    if mode == "ascii":
        if all(32 <= ord(char) < 127 for char in glyph):
            return glyph
        return "?"
    if width == 1:
        return glyph
    if width == 2:
        return "?"
    if width == 0:
        return glyph
    return "?"


def _flatten_row(
    cells: tuple,
    mode: str,
    ambiguous_width: int,
) -> list[tuple[str, dict[str, Any] | None]]:
    result: list[tuple[str, dict[str, Any] | None]] = []
    for cell in cells:
        glyph = cell.glyph
        width = text_width(glyph, ambiguous_width)
        if width == 0:
            text = glyph
            if mode == "ascii" and any(ord(char) > 126 for char in glyph):
                text = "?"
            if result:
                previous_text, previous_style = result[-1]
                result[-1] = (previous_text + text, previous_style)
            else:
                result.append((text, cell.style))
            continue
        result.append((_usable_text(glyph, mode, ambiguous_width), cell.style))
    return result


def render_ascii(art: Art, ambiguous_width: int = 1) -> str:
    """Render art as plain ASCII text, one line per row."""
    rows = []
    for row in art.cells:
        rows.append("".join(str(text) for text, _ in _flatten_row(row, "ascii", ambiguous_width)))
    return "\n".join(rows)


def render_unicode(art: Art, ambiguous_width: int = 1) -> str:
    """Render art as plain Unicode text, one line per row."""
    rows = []
    for row in art.cells:
        rows.append("".join(str(text) for text, _ in _flatten_row(row, "unicode", ambiguous_width)))
    return "\n".join(rows)


def render_ansi(art: Art, profile: Profile, ambiguous_width: int = 1) -> str:
    """Render art with ANSI color/attributes according to the profile."""
    rows = []
    for row in art.cells:
        parts = []
        for text, style in _flatten_row(row, "ansi", ambiguous_width):
            prefix = style_sgr(style, profile.color)
            if prefix:
                parts.append(prefix + str(text) + "\x1b[0m")
            else:
                parts.append(str(text))
        rows.append("".join(parts))
    return "\n".join(rows)


def render(art: Art, profile: Profile | None = None, ambiguous_width: int = 1) -> str:
    profile = profile or Profile()
    if profile.mode == "ansi":
        if profile.color == "none":
            return render_ascii(art, ambiguous_width)
        return render_ansi(art, profile, ambiguous_width)
    if profile.mode == "unicode":
        return render_unicode(art, ambiguous_width)
    if profile.mode == "ascii":
        return render_ascii(art, ambiguous_width)
    raise ValueError(f"unsupported profile mode {profile.mode!r}")
