"""Display-width helpers for terminal cells."""

from __future__ import annotations

import unicodedata


def char_width(char: str, ambiguous_width: int = 1) -> int:
    """Return the terminal cell width of a single character.

    Combining marks and zero-width characters are 0; East Asian Wide/Fullwidth
    characters are 2; East Asian Ambiguous characters use *ambiguous_width*.
    """
    if not char:
        return 0
    if len(char) != 1:
        return sum(char_width(item, ambiguous_width) for item in char)
    if unicodedata.combining(char):
        return 0
    if unicodedata.east_asian_width(char) in ("W", "F"):
        return 2
    if unicodedata.east_asian_width(char) == "A":
        return ambiguous_width
    return 1


def text_width(text: str, ambiguous_width: int = 1) -> int:
    """Return the display width of a string in terminal cells."""
    return sum(char_width(char, ambiguous_width) for char in text)
