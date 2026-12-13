"""Core GlyphScript values: cells, art, profiles, and manifests."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Optional

from .canonical import CanonicalError, canonical_bytes, sha256_hex


def _validate_style(style: Optional[dict[str, Any]]) -> None:
    if style is None:
        return
    if not isinstance(style, dict):
        raise ValueError("style must be an object or null")
    try:
        canonical_bytes(style)
    except CanonicalError as exc:
        raise ValueError(f"invalid style: {exc}") from exc


def _require_hash(value: str, field: str) -> None:
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError(f"{field} must be a 64-character SHA-256 hex digest")
    try:
        int(value, 16)
    except ValueError as exc:
        raise ValueError(f"{field} must be a SHA-256 hex digest") from exc


@dataclass(frozen=True)
class Cell:
    """A terminal cell: a glyph plus optional style."""

    glyph: str
    style: Optional[dict[str, Any]] = None

    def __post_init__(self) -> None:
        if not isinstance(self.glyph, str) or self.glyph == "":
            raise ValueError("glyph must be a non-empty string")
        _validate_style(self.style)

    def to_dict(self) -> list[Any]:
        return [self.glyph, self.style]

    @classmethod
    def from_dict(cls, value: Any) -> "Cell":
        if not isinstance(value, list) or len(value) != 2:
            raise ValueError("cell must be [glyph, style]")
        glyph, style = value
        return cls(glyph=glyph, style=style)


@dataclass(frozen=True)
class Art:
    """An immutable rectangular grid of cells."""

    width: int
    height: int
    cells: tuple[tuple[Cell, ...], ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.width, int)
            or isinstance(self.width, bool)
            or self.width <= 0
        ):
            raise ValueError("width must be a positive integer")
        if (
            not isinstance(self.height, int)
            or isinstance(self.height, bool)
            or self.height <= 0
        ):
            raise ValueError("height must be a positive integer")
        if len(self.cells) != self.height:
            raise ValueError("cells row count must equal height")
        for y, row in enumerate(self.cells):
            if len(row) != self.width:
                raise ValueError(f"row {y} has width {len(row)}, expected {self.width}")
            for x, cell in enumerate(row):
                if not isinstance(cell, Cell):
                    raise ValueError(f"cell at ({x},{y}) must be a Cell")

    @classmethod
    def empty(
        cls,
        width: int,
        height: int,
        glyph: str = " ",
        style: Optional[dict[str, Any]] = None,
    ) -> "Art":
        cell = Cell(glyph=glyph, style=style)
        row = (cell,) * width
        return cls(width=width, height=height, cells=(row,) * height)

    def get(self, x: int, y: int) -> Cell:
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise IndexError(f"cell ({x},{y}) is outside {self.width}x{self.height}")
        return self.cells[y][x]

    def put(self, x: int, y: int, cell: Cell) -> "Art":
        if not isinstance(cell, Cell):
            raise TypeError("cell must be a Cell")
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise IndexError(f"cell ({x},{y}) is outside {self.width}x{self.height}")
        rows = [list(row) for row in self.cells]
        rows[y][x] = cell
        return Art(
            width=self.width,
            height=self.height,
            cells=tuple(tuple(row) for row in rows),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": "glyph-art",
            "version": 1,
            "width": self.width,
            "height": self.height,
            "cells": [cell.to_dict() for row in self.cells for cell in row],
        }

    @classmethod
    def from_dict(cls, value: Any) -> "Art":
        if not isinstance(value, dict):
            raise ValueError("art must be an object")
        if value.get("format") != "glyph-art":
            raise ValueError("art format must be 'glyph-art'")
        if value.get("version") != 1:
            raise ValueError("art version must be 1")
        width = value.get("width")
        height = value.get("height")
        if (
            not isinstance(width, int)
            or isinstance(width, bool)
            or width <= 0
            or not isinstance(height, int)
            or isinstance(height, bool)
            or height <= 0
        ):
            raise ValueError("width and height must be positive integers")
        raw_cells = value.get("cells")
        if not isinstance(raw_cells, list) or len(raw_cells) != width * height:
            raise ValueError("cells must be a row-major list of length width*height")
        cells: list[tuple[Cell, ...]] = []
        index = 0
        for _y in range(height):
            row: list[Cell] = []
            for _x in range(width):
                row.append(Cell.from_dict(raw_cells[index]))
                index += 1
            cells.append(tuple(row))
        return cls(width=width, height=height, cells=tuple(cells))


@dataclass(frozen=True)
class Profile:
    """A rendering profile, independent of the art value."""

    mode: str = "ascii"
    color: str = "none"
    fit: str = "contain"
    ramp: str = " .:-=+*#%@"
    dither: bool = False
    seed: int = 0
    font: str = "built-in-3x5"
    cell_aspect: float = 0.5

    def __post_init__(self) -> None:
        if not isinstance(self.mode, str) or not self.mode:
            raise ValueError("mode must be a non-empty string")
        if not isinstance(self.color, str) or not self.color:
            raise ValueError("color must be a non-empty string")
        if not isinstance(self.fit, str) or not self.fit:
            raise ValueError("fit must be a non-empty string")
        if not isinstance(self.ramp, str) or not self.ramp:
            raise ValueError("ramp must be a non-empty string")
        if not isinstance(self.dither, bool):
            raise ValueError("dither must be a boolean")
        if (
            not isinstance(self.seed, int)
            or isinstance(self.seed, bool)
        ):
            raise ValueError("seed must be an integer")
        if not isinstance(self.font, str) or not self.font:
            raise ValueError("font must be a non-empty string")
        if not isinstance(self.cell_aspect, (int, float)) or isinstance(
            self.cell_aspect, bool
        ):
            raise ValueError("cell_aspect must be a number")
        if not math.isfinite(self.cell_aspect):
            raise ValueError("cell_aspect must be finite")
        if self.cell_aspect <= 0:
            raise ValueError("cell_aspect must be positive")
        try:
            canonical_bytes(self.to_dict())
        except CanonicalError as exc:
            raise ValueError(f"invalid profile: {exc}") from exc

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": "glyph-profile",
            "version": 1,
            "mode": self.mode,
            "color": self.color,
            "fit": self.fit,
            "ramp": self.ramp,
            "dither": self.dither,
            "seed": self.seed,
            "font": self.font,
            "cell_aspect": self.cell_aspect,
        }

    @classmethod
    def from_dict(cls, value: Any) -> "Profile":
        if not isinstance(value, dict):
            raise ValueError("profile must be an object")
        if value.get("format") != "glyph-profile":
            raise ValueError("profile format must be 'glyph-profile'")
        if value.get("version") != 1:
            raise ValueError("profile version must be 1")
        return cls(
            mode=value.get("mode", "ascii"),
            color=value.get("color", "none"),
            fit=value.get("fit", "contain"),
            ramp=value.get("ramp", " .:-=+*#%@"),
            dither=value.get("dither", False),
            seed=value.get("seed", 0),
            font=value.get("font", "built-in-3x5"),
            cell_aspect=value.get("cell_aspect", 0.5),
        )


@dataclass(frozen=True)
class Manifest:
    """Provenance metadata for a reproducible snapshot."""

    source_path: str
    source_sha256: str
    parameters: dict[str, Any]
    profile_sha256: str
    calibration_sha256: str
    output_sha256: str
    tool_name: str = "glyphscript"
    tool_version: str = "0.0.0"

    def __post_init__(self) -> None:
        if not isinstance(self.source_path, str) or not self.source_path:
            raise ValueError("source_path must be a non-empty string")
        _require_hash(self.source_sha256, "source_sha256")
        _require_hash(self.profile_sha256, "profile_sha256")
        _require_hash(self.calibration_sha256, "calibration_sha256")
        _require_hash(self.output_sha256, "output_sha256")
        if not isinstance(self.parameters, dict):
            raise ValueError("parameters must be an object")
        try:
            canonical_bytes(self.parameters)
        except CanonicalError as exc:
            raise ValueError(f"invalid parameters: {exc}") from exc
        if not isinstance(self.tool_name, str) or not self.tool_name:
            raise ValueError("tool_name must be a non-empty string")
        if not isinstance(self.tool_version, str) or not self.tool_version:
            raise ValueError("tool_version must be a non-empty string")

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": "glyph-manifest",
            "version": 1,
            "source": {"path": self.source_path, "sha256": self.source_sha256},
            "parameters": self.parameters,
            "profile_sha256": self.profile_sha256,
            "calibration_sha256": self.calibration_sha256,
            "output_sha256": self.output_sha256,
            "tool": {"name": self.tool_name, "version": self.tool_version},
        }

    @classmethod
    def from_dict(cls, value: Any) -> "Manifest":
        if not isinstance(value, dict):
            raise ValueError("manifest must be an object")
        if value.get("format") != "glyph-manifest":
            raise ValueError("manifest format must be 'glyph-manifest'")
        if value.get("version") != 1:
            raise ValueError("manifest version must be 1")
        source = value.get("source")
        if not isinstance(source, dict):
            raise ValueError("source must be an object")
        return cls(
            source_path=source.get("path", ""),
            source_sha256=source.get("sha256", ""),
            parameters=value.get("parameters", {}),
            profile_sha256=value.get("profile_sha256", ""),
            calibration_sha256=value.get("calibration_sha256", ""),
            output_sha256=value.get("output_sha256", ""),
            tool_name=value.get("tool", {}).get("name", "glyphscript")
            if isinstance(value.get("tool"), dict)
            else "glyphscript",
            tool_version=value.get("tool", {}).get("version", "0.0.0")
            if isinstance(value.get("tool"), dict)
            else "0.0.0",
        )


def hash_text(text: str) -> str:
    """Convenience helper for hashing source text."""
    return sha256_hex(text.encode("utf-8"))
