"""Parser for the GlyphScript v0 scene syntax."""

from __future__ import annotations

import re
from dataclasses import dataclass


class ParseError(ValueError):
    def __init__(self, line: int, message: str) -> None:
        super().__init__(f"line {line}: {message}")
        self.line = line
        self.message = message


@dataclass(frozen=True)
class Canvas:
    width: int
    height: int
    line: int


@dataclass(frozen=True)
class Background:
    glyph: str
    line: int


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    width: int
    height: int
    fill: str
    line: int


@dataclass(frozen=True)
class Circle:
    cx: int
    cy: int
    radius: int
    fill: str
    line: int


@dataclass(frozen=True)
class Text:
    text: str
    x: int
    y: int
    font: str
    line: int


Shape = Rect | Circle | Text


@dataclass(frozen=True)
class Program:
    canvas: Canvas
    background: Background
    layers: tuple[Shape, ...]
    render_mode: str = "ascii"


_KEY_VALUE = re.compile(r'(\w+)=(?:"([^"]*)"|(\S+))')
_SPLIT_FILL = re.compile(r'\b(fill|font|s)\s+("(?:[^"\\]|\\.)*")')


def _normalize(line: str) -> str:
    return _SPLIT_FILL.sub(r'\1=\2', line)


def _pairs(line: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for match in _KEY_VALUE.finditer(line):
        key = match.group(1)
        value = match.group(2) if match.group(2) is not None else match.group(3)
        if key in result:
            raise ParseError(0, f"duplicate key {key!r}")
        result[key] = value or ""
    return result


def _int(pairs: dict[str, str], key: str, line: int) -> int:
    if key not in pairs:
        raise ParseError(line, f"missing {key}")
    try:
        return int(pairs[key], 10)
    except ValueError as exc:
        raise ParseError(line, f"{key} must be an integer") from exc


def _string(pairs: dict[str, str], key: str, line: int, default: str | None = None) -> str:
    if key in pairs:
        return pairs[key]
    if default is not None:
        return default
    raise ParseError(line, f"missing {key}")


def _parse_canvas(line: str, line_number: int) -> Canvas:
    match = re.fullmatch(r"canvas\s+(\d+)x(\d+)", line)
    if not match:
        raise ParseError(line_number, "expected 'canvas WxH'")
    width, height = int(match.group(1)), int(match.group(2))
    if width <= 0 or height <= 0:
        raise ParseError(line_number, "canvas dimensions must be positive")
    return Canvas(width=width, height=height, line=line_number)


def _parse_background(line: str, line_number: int) -> Background:
    if not line.startswith("background"):
        raise ParseError(line_number, "expected 'background fill ...'")
    normalized = _normalize(line)
    pairs = _pairs(normalized)
    glyph = _string(pairs, "fill", line_number)
    if len(glyph) != 1:
        raise ParseError(line_number, "background fill must be one cell")
    return Background(glyph=glyph, line=line_number)


def _parse_layer(line: str, line_number: int) -> Shape:
    normalized = _normalize(line)
    pairs = _pairs(normalized)
    kind = normalized.split(None, 1)[0] if normalized.split(None, 1) else ""
    if kind != "layer":
        raise ParseError(line_number, "expected 'layer ...'")
    if "rect" in normalized.split():
        return Rect(
            x=_int(pairs, "x", line_number),
            y=_int(pairs, "y", line_number),
            width=_int(pairs, "w", line_number),
            height=_int(pairs, "h", line_number),
            fill=_string(pairs, "fill", line_number, "#"),
            line=line_number,
        )
    if "circle" in normalized.split():
        return Circle(
            cx=_int(pairs, "cx", line_number),
            cy=_int(pairs, "cy", line_number),
            radius=_int(pairs, "r", line_number),
            fill=_string(pairs, "fill", line_number, "#"),
            line=line_number,
        )
    if "text" in normalized.split():
        return Text(
            text=_string(pairs, "s", line_number),
            x=_int(pairs, "x", line_number),
            y=_int(pairs, "y", line_number),
            font=_string(pairs, "font", line_number, "3x5"),
            line=line_number,
        )
    raise ParseError(line_number, "layer must be rect, circle, or text")


def parse_source(source: str) -> Program:
    canvas: Canvas | None = None
    background: Background | None = None
    layers: list[Shape] = []
    render_mode = "ascii"

    for line_number, raw in enumerate(source.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("canvas"):
            canvas = _parse_canvas(line, line_number)
            continue
        if line.startswith("background"):
            background = _parse_background(line, line_number)
            continue
        if line.startswith("layer"):
            layers.append(_parse_layer(line, line_number))
            continue
        if line.startswith("render"):
            parts = line.split()
            if len(parts) != 3 or parts[2] != "art":
                raise ParseError(line_number, "expected 'render ascii|ansi art'")
            if parts[1] not in ("ascii", "ansi"):
                raise ParseError(line_number, f"unsupported render mode {parts[1]!r}")
            render_mode = parts[1]
            continue
        raise ParseError(line_number, f"unexpected line: {line!r}")

    if canvas is None:
        raise ParseError(1, "missing canvas declaration")
    if background is None:
        background = Background(glyph=" ", line=canvas.line)
    return Program(
        canvas=canvas,
        background=background,
        layers=tuple(layers),
        render_mode=render_mode,
    )


def parse_file(path: str) -> Program:
    from pathlib import Path

    return parse_source(Path(path).read_text(encoding="utf-8"))
