"""GlyphScript v0.2 script language.

A script is a list of statements. The simple form is one scene:

    canvas 48 24
    background " "
    rect 0 0 48 1 "*"
    circle 24 7 7 "#"
    text "GLYPHSCRIPT" 3 18 "3x5"
    render ascii

Positional arguments keep the syntax short: rect takes x y width height,
circle takes cx cy radius, and the optional final value is the fill glyph.
Comments start with // (or with # at the start of a line).

For reusable artwork, name scenes with "scene NAME W H ... end" and compose
them with let expressions:

    scene base 24 8
      background " "
      rect 2 2 8 4 "#"
    end

    let combined = overlay base accent 8 0
    render ascii combined
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass, replace
from typing import Union

from . import parser as m1
from .engine import evaluate
from .model import Art, Profile
from .ops import crop, overlay, pad, tile
from .render import render


class ScriptError(ValueError):
    pass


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


Shape = Union[Rect, Circle, Text]


@dataclass(frozen=True)
class Scene:
    name: str
    width: int
    height: int
    background: str
    layers: tuple[Shape, ...]
    line: int


@dataclass(frozen=True)
class ComposeExpr:
    op: str
    args: tuple[str, ...]
    line: int


Expr = Union[Scene, ComposeExpr]


@dataclass(frozen=True)
class Let:
    name: str
    expr: Expr
    line: int


@dataclass(frozen=True)
class Render:
    mode: str
    target: str | None
    line: int


@dataclass(frozen=True)
class Program:
    implicit: Scene | None
    scenes: tuple[Scene, ...]
    lets: tuple[Let, ...]
    render: Render


def _strip_comment(line: str) -> str:
    """Remove a // comment, ignoring // inside quoted strings."""
    in_string = False
    escaped = False
    for index, char in enumerate(line):
        if escaped:
            escaped = False
            continue
        if char == "\\" and in_string:
            escaped = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if char == "/" and index + 1 < len(line) and line[index + 1] == "/":
            return line[:index]
    return line


def _tokens(line: str) -> list[str]:
    return shlex.split(_strip_comment(line), posix=True)


def _require_count(tokens: list[str], minimum: int, maximum: int, line: int) -> None:
    if not minimum <= len(tokens) <= maximum:
        raise ScriptError(
            f"line {line}: expected {minimum - 1}-{maximum - 1} arguments, got {len(tokens) - 1}"
        )


def _integer(value: str, line: int, name: str) -> int:
    try:
        return int(value, 10)
    except ValueError as exc:
        raise ScriptError(f"line {line}: {name} must be an integer, got {value!r}") from exc


def _fill(value: str, line: int, name: str) -> str:
    if len(value) != 1:
        raise ScriptError(f"line {line}: {name} must be a single cell, got {value!r}")
    return value


def _parse_canvas(line: str, line_number: int) -> tuple[int, int]:
    tokens = _tokens(line)
    if len(tokens) == 3:
        return _integer(tokens[1], line_number, "width"), _integer(tokens[2], line_number, "height")
    if len(tokens) == 2:
        value = tokens[1].lower()
        if "x" in value:
            width, height = value.split("x", 1)
            return _integer(width, line_number, "width"), _integer(height, line_number, "height")
    raise ScriptError(f"line {line_number}: expected 'canvas W H' or 'canvas WxH'")


def _parse_background(line: str, line_number: int) -> str:
    tokens = _tokens(line)
    if len(tokens) != 2:
        raise ScriptError(f"line {line_number}: expected 'background FILL'")
    return _fill(tokens[1], line_number, "background fill")


def _parse_shape(line: str, line_number: int) -> Shape:
    tokens = _tokens(line)
    kind = tokens[0]
    if kind == "rect":
        _require_count(tokens, 5, 6, line_number)
        x = _integer(tokens[1], line_number, "x")
        y = _integer(tokens[2], line_number, "y")
        width = _integer(tokens[3], line_number, "width")
        height = _integer(tokens[4], line_number, "height")
        fill = _fill(tokens[5], line_number, "fill") if len(tokens) == 6 else "#"
        return Rect(x=x, y=y, width=width, height=height, fill=fill, line=line_number)
    if kind == "circle":
        _require_count(tokens, 4, 5, line_number)
        cx = _integer(tokens[1], line_number, "cx")
        cy = _integer(tokens[2], line_number, "cy")
        radius = _integer(tokens[3], line_number, "radius")
        fill = _fill(tokens[4], line_number, "fill") if len(tokens) == 5 else "#"
        return Circle(cx=cx, cy=cy, radius=radius, fill=fill, line=line_number)
    if kind == "text":
        _require_count(tokens, 4, 5, line_number)
        text = tokens[1]
        x = _integer(tokens[2], line_number, "x")
        y = _integer(tokens[3], line_number, "y")
        font = tokens[4] if len(tokens) == 5 else "3x5"
        return Text(text=text, x=x, y=y, font=font, line=line_number)
    raise ScriptError(f"line {line_number}: expected rect, circle, or text")


def _parse_scene_body(body: list[str], name: str, width: int, height: int, line_number: int) -> Scene:
    background = " "
    layers: list[Shape] = []
    for offset, raw in enumerate(body, start=line_number + 1):
        line = _strip_comment(raw).strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("background"):
            background = _parse_background(line, offset)
            continue
        if line.startswith(("rect ", "circle ", "text ")):
            layers.append(_parse_shape(line, offset))
            continue
        raise ScriptError(
            f"line {offset}: expected background, rect, circle, or text inside scene {name!r}"
        )
    return Scene(
        name=name,
        width=width,
        height=height,
        background=background,
        layers=tuple(layers),
        line=line_number,
    )


def _parse_expr(rest: str, line_number: int) -> Expr:
    tokens = _tokens(rest)
    if not tokens:
        raise ScriptError(f"line {line_number}: empty expression")
    op = tokens[0]
    args = tuple(tokens[1:])
    if op == "overlay":
        if len(args) != 4:
            raise ScriptError(f"line {line_number}: overlay expects base top x y")
    elif op == "tile":
        if len(args) != 3:
            raise ScriptError(f"line {line_number}: tile expects art columns rows")
    elif op == "crop":
        if len(args) != 5:
            raise ScriptError(f"line {line_number}: crop expects art x y width height")
    elif op == "pad":
        if len(args) not in (3, 4):
            raise ScriptError(f"line {line_number}: pad expects art width height [fill]")
    else:
        raise ScriptError(f"line {line_number}: unknown composition op {op!r}")
    return ComposeExpr(op=op, args=args, line=line_number)


def _to_m1_shape(shape: Shape) -> m1.Shape:
    if isinstance(shape, Rect):
        return m1.Rect(
            x=shape.x,
            y=shape.y,
            width=shape.width,
            height=shape.height,
            fill=shape.fill,
            line=shape.line,
        )
    if isinstance(shape, Circle):
        return m1.Circle(
            cx=shape.cx,
            cy=shape.cy,
            radius=shape.radius,
            fill=shape.fill,
            line=shape.line,
        )
    if isinstance(shape, Text):
        return m1.Text(
            text=shape.text,
            x=shape.x,
            y=shape.y,
            font=shape.font,
            line=shape.line,
        )
    raise ScriptError(f"unsupported shape {shape!r}")


def _raster(scene: Scene) -> Art:
    program = m1.Program(
        canvas=m1.Canvas(width=scene.width, height=scene.height, line=scene.line),
        background=m1.Background(glyph=scene.background, line=scene.line),
        layers=tuple(_to_m1_shape(shape) for shape in scene.layers),
        render_mode="ascii",
    )
    return evaluate(program)


def _art(env: dict[str, Art], name: str, line: int) -> Art:
    try:
        return env[name]
    except KeyError as exc:
        raise ScriptError(f"line {line}: unknown variable {name!r}") from exc


def _eval(expr: Expr, env: dict[str, Art]) -> Art:
    if isinstance(expr, Scene):
        return _raster(expr)
    if expr.op == "overlay":
        return overlay(
            _art(env, expr.args[0], expr.line),
            _art(env, expr.args[1], expr.line),
            _integer(expr.args[2], expr.line, "x"),
            _integer(expr.args[3], expr.line, "y"),
        )
    if expr.op == "tile":
        return tile(
            _art(env, expr.args[0], expr.line),
            _integer(expr.args[1], expr.line, "columns"),
            _integer(expr.args[2], expr.line, "rows"),
        )
    if expr.op == "crop":
        return crop(
            _art(env, expr.args[0], expr.line),
            _integer(expr.args[1], expr.line, "x"),
            _integer(expr.args[2], expr.line, "y"),
            _integer(expr.args[3], expr.line, "width"),
            _integer(expr.args[4], expr.line, "height"),
        )
    if expr.op == "pad":
        fill = expr.args[3] if len(expr.args) == 4 else " "
        return pad(
            _art(env, expr.args[0], expr.line),
            _integer(expr.args[1], expr.line, "width"),
            _integer(expr.args[2], expr.line, "height"),
            _fill(fill, expr.line, "pad fill"),
        )
    raise ScriptError(f"line {expr.line}: unknown composition op {expr.op!r}")


def parse_script(source: str) -> Program:
    lines = source.splitlines()
    implicit: Scene | None = None
    scenes: list[Scene] = []
    lets: list[Let] = []
    render: Render | None = None
    index = 0

    while index < len(lines):
        line_number = index + 1
        raw = lines[index]
        index += 1
        line = _strip_comment(raw).strip()
        if not line or line.startswith("#"):
            continue

        if line.startswith("scene "):
            header = _tokens(line)
            if len(header) != 4:
                raise ScriptError(f"line {line_number}: expected 'scene NAME W H'")
            name = header[1]
            width = _integer(header[2], line_number, "width")
            height = _integer(header[3], line_number, "height")
            if width <= 0 or height <= 0:
                raise ScriptError(f"line {line_number}: scene dimensions must be positive")
            body: list[str] = []
            while index < len(lines) and lines[index].strip() != "end":
                body.append(lines[index])
                index += 1
            if index >= len(lines):
                raise ScriptError(f"line {line_number}: unclosed scene {name!r}")
            index += 1  # skip end
            scenes.append(_parse_scene_body(body, name, width, height, line_number))
            continue

        if line.startswith("let "):
            rest = line[4:]
            if "=" not in rest:
                raise ScriptError(f"line {line_number}: expected 'let NAME = EXPR'")
            name, expression = rest.split("=", 1)
            name = name.strip()
            if not name or not all(char.isalnum() or char == "_" for char in name):
                raise ScriptError(f"line {line_number}: invalid name {name!r}")
            lets.append(Let(name=name, expr=_parse_expr(expression.strip(), line_number), line=line_number))
            continue

        if line.startswith("render "):
            tokens = _tokens(line)
            if len(tokens) not in (2, 3):
                raise ScriptError(f"line {line_number}: expected 'render ascii|ansi [NAME]'")
            mode = tokens[1]
            if mode not in ("ascii", "ansi"):
                raise ScriptError(f"line {line_number}: unsupported render mode {mode!r}")
            target = tokens[2] if len(tokens) == 3 else None
            if render is not None:
                raise ScriptError(f"line {line_number}: multiple render statements")
            render = Render(mode=mode, target=target, line=line_number)
            continue

        if line.startswith("canvas "):
            if implicit is not None:
                raise ScriptError(f"line {line_number}: multiple canvas declarations")
            width, height = _parse_canvas(line, line_number)
            if width <= 0 or height <= 0:
                raise ScriptError(f"line {line_number}: canvas dimensions must be positive")
            implicit = Scene(
                name="",
                width=width,
                height=height,
                background=" ",
                layers=(),
                line=line_number,
            )
            continue

        if line.startswith("background"):
            if implicit is None:
                raise ScriptError(f"line {line_number}: background before canvas")
            implicit = replace(implicit, background=_parse_background(line, line_number))
            continue

        if line.startswith(("rect ", "circle ", "text ")):
            if implicit is None:
                raise ScriptError(f"line {line_number}: shape before canvas")
            shape = _parse_shape(line, line_number)
            implicit = replace(implicit, layers=implicit.layers + (shape,))
            continue

        raise ScriptError(f"line {line_number}: unexpected line {line!r}")

    if render is None:
        raise ScriptError("missing render statement")
    if implicit is None and not scenes:
        raise ScriptError("missing canvas or scene")
    return Program(implicit=implicit, scenes=tuple(scenes), lets=tuple(lets), render=render)


def parse_script_file(path: str) -> Program:
    from pathlib import Path

    return parse_script(Path(path).read_text(encoding="utf-8"))


def evaluate_script(script: Program, env: dict[str, Art] | None = None) -> dict[str, Art]:
    if env is not None:
        return env
    env: dict[str, Art] = {}
    for scene in script.scenes:
        env[scene.name] = _raster(scene)
    for statement in script.lets:
        env[statement.name] = _eval(statement.expr, env)
    return env


def artwork(script: Program, env: dict[str, Art] | None = None) -> Art:
    env = evaluate_script(script, env)
    target = script.render.target
    if target is not None:
        if target not in env:
            raise ScriptError(f"unknown render target {target!r}")
        return env[target]
    if script.implicit is not None:
        return _raster(script.implicit)
    if script.lets:
        return env[script.lets[-1].name]
    raise ScriptError("no artwork to render")


def render_script(
    script: Program,
    env: dict[str, Art] | None = None,
    ambiguous_width: int = 1,
    profile: Profile | None = None,
) -> str:
    art = artwork(script, env)
    if profile is None:
        profile = Profile(mode="ansi", color="16") if script.render.mode == "ansi" else Profile(mode="ascii")
    return render(art, profile, ambiguous_width)