"""Glyph calibration hook and recorded calibration values."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping

from .canonical import sha256_canonical


@dataclass(frozen=True)
class Calibration:
    font: str
    method: str
    glyphs: tuple[tuple[str, float], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.font, str) or not self.font:
            raise ValueError("font must be a non-empty string")
        if not isinstance(self.method, str) or not self.method:
            raise ValueError("method must be a non-empty string")
        if not self.glyphs:
            raise ValueError("glyphs must not be empty")
        for glyph, coverage in self.glyphs:
            if not isinstance(glyph, str) or not glyph:
                raise ValueError("calibration glyphs must be non-empty strings")
            if not isinstance(coverage, (int, float)) or isinstance(coverage, bool):
                raise ValueError("coverage must be numeric")
            if not math.isfinite(coverage):
                raise ValueError("coverage must be finite")
            if not 0.0 <= coverage <= 1.0:
                raise ValueError("coverage must be between 0 and 1")

    def to_dict(self) -> dict[str, object]:
        return {
            "format": "glyph-calibration",
            "version": 1,
            "font": self.font,
            "method": self.method,
            "glyphs": [[glyph, coverage] for glyph, coverage in self.glyphs],
        }

    @classmethod
    def from_dict(cls, value: dict[str, object]) -> "Calibration":
        if value.get("format") != "glyph-calibration":
            raise ValueError("calibration format must be 'glyph-calibration'")
        if value.get("version") != 1:
            raise ValueError("calibration version must be 1")
        raw_glyphs = value.get("glyphs")
        if not isinstance(raw_glyphs, list):
            raise ValueError("glyphs must be a list")
        glyphs: list[tuple[str, float]] = []
        for item in raw_glyphs:
            if not isinstance(item, list) or len(item) != 2:
                raise ValueError("each calibration entry must be [glyph, coverage]")
            glyphs.append((str(item[0]), float(item[1])))
        return cls(
            font=str(value.get("font", "")),
            method=str(value.get("method", "")),
            glyphs=tuple(glyphs),
        )


def calibrate(
    font: str,
    method: str,
    coverage: Mapping[str, float],
) -> Calibration:
    """Create a calibration sorted by ascending ink coverage."""
    if not coverage:
        raise ValueError("coverage must not be empty")
    items = tuple(
        sorted(
            ((str(glyph), float(value)) for glyph, value in coverage.items()),
            key=lambda item: (item[1], item[0]),
        )
    )
    return Calibration(font=font, method=method, glyphs=items)


def ramp(calibration: Calibration) -> str:
    """Return the glyph ramp from light to dark."""
    return "".join(glyph for glyph, _ in calibration.glyphs)


def calibration_hash(calibration: Calibration) -> str:
    return sha256_canonical(calibration.to_dict())
