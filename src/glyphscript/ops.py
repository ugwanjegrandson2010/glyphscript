"""Composition operations for GlyphScript art values."""

from __future__ import annotations

from .model import Art


def overlay(base: Art, top: Art, x: int = 0, y: int = 0) -> Art:
    """Place *top* on *base* at (x, y), clipping outside the base."""
    result = base
    for ty, row in enumerate(top.cells):
        for tx, cell in enumerate(row):
            nx, ny = x + tx, y + ty
            if 0 <= nx < base.width and 0 <= ny < base.height:
                result = result.put(nx, ny, cell)
    return result


def tile(art: Art, columns: int, rows: int) -> Art:
    if columns <= 0 or rows <= 0:
        raise ValueError("columns and rows must be positive")
    width = art.width * columns
    height = art.height * rows
    result = Art.empty(width, height)
    for ry in range(rows):
        for rx in range(columns):
            result = overlay(result, art, rx * art.width, ry * art.height)
    return result


def crop(art: Art, x: int, y: int, width: int, height: int) -> Art:
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    if x < 0 or y < 0 or x + width > art.width or y + height > art.height:
        raise ValueError("crop rectangle is outside the art")
    result = Art.empty(width, height)
    for dy in range(height):
        for dx in range(width):
            result = result.put(dx, dy, art.get(x + dx, y + dy))
    return result


def pad(art: Art, width: int, height: int, fill: str = " ") -> Art:
    if width < art.width or height < art.height:
        raise ValueError("pad dimensions must be at least the art dimensions")
    result = Art.empty(width, height, fill)
    return overlay(result, art, 0, 0)


def flip_horizontal(art: Art) -> Art:
    rows = []
    for row in art.cells:
        rows.append(tuple(reversed(row)))
    return Art(width=art.width, height=art.height, cells=tuple(rows))


def flip_vertical(art: Art) -> Art:
    return Art(width=art.width, height=art.height, cells=tuple(reversed(art.cells)))
