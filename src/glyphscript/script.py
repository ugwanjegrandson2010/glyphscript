"""Script language with named scenes and composition operations.

This is the v0.1 whole-language surface on top of the M0/M1 model:
named scene values, overlay/tile/crop/pad, and a final render.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from typing import Union

from .engine import evaluate
from .model import Art, Profile
from .ops import crop, overlay, pad, tile
from .parser import Program, parse_source
from .render import render


class ScriptError(ValueError):
    pass


@dataclass(frozen=True)
class SceneExpr:
    program: Program


@dataclass(frozen=True)
class ComposeExpr:
    op: str
    args: tuple[str, ...]


Expr = Union[SceneExpr, ComposeExpr]


@dataclass(frozen=True)
class Let:
    name: str
    expr: Expr


@dataclass(frozen=True)
class Render:
    name: str
    mode: str


@dataclass(frozen=True)
class Script:
    lets: tuple[Let, ...]
    render: Render


_LET = re.compile(r"^let\s+(\w+)\s*=\s*(.*)$")
_RENDER = re.compile(r"^render\s+(\w+)\s+(ascii|ansi)\s+art$")


def _parse_compose(rest: str) -> ComposeExpr:
    parts = shlex.split(rest)
    if not parts:
        raise ScriptError("empty composition expression")
    op = parts[0]
    args = tuple(parts[1:])
    if op not in {"overlay", "tile", "crop", "pad"}:
        raise ScriptError(f"unknown composition op {op!r}")
    if op == "pad":
        if len(args) not in (3, 4):
            raise ScriptError("pad expects art width height [fill]")
    else:
        required = {"overlay": 4, "tile": 3, "crop": 5}[op]
        if len(args) != required:
            raise ScriptError(f"{op} expects {required} arguments")
    return ComposeExpr(op=op, args=args)


def parse_script(source: str) -> Script:
    lets: list[Let] = []
    render: Render | None = None
    index = 0
    lines = source.splitlines()

    while index < len(lines):
        line_number = index + 1
        raw = lines[index]
        line = raw.strip()
        if not line or line.startswith("#"):
            index += 1
            continue

        let_match = _LET.match(line)
        if let_match:
            name = let_match.group(1)
            rest = let_match.group(2).strip()
            if rest == "scene":
                block: list[str] = []
                index += 1
                while index < len(lines) and lines[index].strip() != "end":
                    block.append(lines[index])
                    index += 1
                if index >= len(lines):
                    raise ScriptError(f"line {line_number}: unclosed scene")
                program = parse_source("\n".join(block))
                expr: Expr = SceneExpr(program)
            else:
                expr = _parse_compose(rest)
            lets.append(Let(name=name, expr=expr))
            index += 1
            continue

        render_match = _RENDER.match(line)
        if render_match:
            if render is not None:
                raise ScriptError(f"line {line_number}: multiple render statements")
            render = Render(name=render_match.group(1), mode=render_match.group(2))
            index += 1
            continue

        raise ScriptError(f"line {line_number}: unexpected line {line!r}")

    if render is None:
        raise ScriptError("missing render statement")
    return Script(lets=tuple(lets), render=render)


def parse_script_file(path: str) -> Script:
    from pathlib import Path

    return parse_script(Path(path).read_text(encoding="utf-8"))


def _variable(name: str, env: dict[str, Art]) -> Art:
    try:
        return env[name]
    except KeyError as exc:
        raise ScriptError(f"unknown variable {name!r}") from exc


def _integer(value: str) -> int:
    try:
        return int(value, 10)
    except ValueError as exc:
        raise ScriptError(f"expected integer, got {value!r}") from exc


def _eval(expr: Expr, env: dict[str, Art]) -> Art:
    if isinstance(expr, SceneExpr):
        return evaluate(expr.program)
    if expr.op == "overlay":
        if len(expr.args) != 4:
            raise ScriptError("overlay expects base top x y")
        left = _variable(expr.args[0], env)
        right = _variable(expr.args[1], env)
        return overlay(left, right, _integer(expr.args[2]), _integer(expr.args[3]))
    if expr.op == "tile":
        if len(expr.args) != 3:
            raise ScriptError("tile expects art columns rows")
        art = _variable(expr.args[0], env)
        return tile(art, _integer(expr.args[1]), _integer(expr.args[2]))
    if expr.op == "crop":
        if len(expr.args) != 5:
            raise ScriptError("crop expects art x y width height")
        art = _variable(expr.args[0], env)
        return crop(
            art,
            _integer(expr.args[1]),
            _integer(expr.args[2]),
            _integer(expr.args[3]),
            _integer(expr.args[4]),
        )
    if expr.op == "pad":
        if len(expr.args) not in (3, 4):
            raise ScriptError("pad expects art width height [fill]")
        art = _variable(expr.args[0], env)
        fill = expr.args[3] if len(expr.args) == 4 else " "
        return pad(art, _integer(expr.args[1]), _integer(expr.args[2]), fill)
    raise ScriptError(f"unknown composition op {expr.op!r}")


def evaluate_script(script: Script) -> dict[str, Art]:
    env: dict[str, Art] = {}
    for statement in script.lets:
        env[statement.name] = _eval(statement.expr, env)
    return env


def render_script(
    script: Script,
    env: dict[str, Art] | None = None,
    ambiguous_width: int = 1,
) -> str:
    env = env if env is not None else evaluate_script(script)
    if script.render.name not in env:
        raise ScriptError(f"unknown render target {script.render.name!r}")
    art = env[script.render.name]
    profile = (
        Profile(mode="ansi", color="16")
        if script.render.mode == "ansi"
        else Profile(mode="ascii")
    )
    return render(art, profile, ambiguous_width)
