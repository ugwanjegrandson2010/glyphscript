"""Rendering for GlyphScript M0/M1."""

from __future__ import annotations

from .model import Art, Profile


def render_ascii(art: Art) -> str:
    """Render art as plain ASCII text, one line per row."""
    return "\n".join("".join(cell.glyph for cell in row) for row in art.cells)


def render(art: Art, profile: Profile | None = None) -> str:
    if profile is not None and profile.mode not in ("ascii", "unicode"):
        raise ValueError(f"M1 renderer does not support mode {profile.mode!r}")
    return render_ascii(art)
