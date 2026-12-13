"""Evaluate a parsed scene into an immutable art grid."""

from __future__ import annotations

import math

from .font import FONT_WIDTH, glyph
from .model import Art, Cell
from .parser import Circle, Program, Rect, Text


def _draw_bitmap(art: Art, x: int, y: int, bitmap: tuple[str, ...]) -> Art:
    for row_index, row in enumerate(bitmap):
        for col_index, char in enumerate(row):
            if char == " ":
                continue
            nx, ny = x + col_index, y + row_index
            if 0 <= nx < art.width and 0 <= ny < art.height:
                art = art.put(nx, ny, Cell(char))
    return art


def _validate_positive(value: int, name: str) -> None:
    if value <= 0:
        raise ValueError(f"{name} must be positive")


def evaluate(program: Program) -> Art:
    art = Art.empty(program.canvas.width, program.canvas.height, program.background.glyph)

    for layer in program.layers:
        if isinstance(layer, Rect):
            _validate_positive(layer.width, "rectangle width")
            _validate_positive(layer.height, "rectangle height")
            for y in range(layer.y, layer.y + layer.height):
                for x in range(layer.x, layer.x + layer.width):
                    if 0 <= x < art.width and 0 <= y < art.height:
                        art = art.put(x, y, Cell(layer.fill))
        elif isinstance(layer, Circle):
            _validate_positive(layer.radius, "circle radius")
            for y in range(art.height):
                for x in range(art.width):
                    if math.hypot(x - layer.cx, y - layer.cy) <= layer.radius:
                        art = art.put(x, y, Cell(layer.fill))
        elif isinstance(layer, Text):
            if layer.font != "3x5":
                raise ValueError(f"unsupported font {layer.font!r} for M1")
            for index, char in enumerate(layer.text):
                bitmap = glyph(char)
                art = _draw_bitmap(
                    art,
                    layer.x + index * (FONT_WIDTH + 1),
                    layer.y,
                    bitmap,
                )
        else:
            raise TypeError(f"unsupported layer type: {type(layer).__name__}")
    return art
