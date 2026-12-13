"""Minimal ANSI color and attribute rendering."""

from __future__ import annotations

from typing import Any

_COLORS = {
    "black": (30, 40),
    "red": (31, 41),
    "green": (32, 42),
    "yellow": (33, 43),
    "blue": (34, 44),
    "magenta": (35, 45),
    "cyan": (36, 46),
    "white": (37, 47),
    "bright-black": (90, 100),
    "bright-red": (91, 101),
    "bright-green": (92, 102),
    "bright-yellow": (93, 103),
    "bright-blue": (94, 104),
    "bright-magenta": (95, 105),
    "bright-cyan": (96, 106),
    "bright-white": (97, 107),
}


def _hex_rgb(value: str) -> tuple[int, int, int] | None:
    value = value.strip()
    if not (value.startswith("#") and len(value) == 7):
        return None
    try:
        return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)
    except ValueError:
        return None


def _rgb_to_256(rgb: tuple[int, int, int]) -> int:
    r, g, b = rgb
    if r == g == b:
        if r < 8:
            return 16
        if r > 248:
            return 231
        return round((r - 8) / 247 * 24) + 232
    return 16 + 36 * round(r / 255 * 5) + 6 * round(g / 255 * 5) + round(b / 255 * 5)


def _color_code(kind: str, color: Any, depth: str) -> str | None:
    if depth == "none" or color is None:
        return None
    prefix = "4" if kind == "bg" else "3"
    if isinstance(color, int) and not isinstance(color, bool):
        number = color
    elif isinstance(color, str) and color.strip().isdigit():
        number = int(color.strip())
    else:
        number = None

    if number is not None:
        if depth == "16":
            if 0 <= number < 8:
                return str(int(prefix) + number)
            if 8 <= number < 16:
                return str(int(prefix) + 60 + number - 8)
            return None
        if depth in ("256", "24-bit"):
            return f"{prefix}8;5;{number}"
        return None

    if isinstance(color, str):
        name = color.strip().lower()
        if name in _COLORS:
            return str(_COLORS[name][1 if kind == "bg" else 0])
        rgb = _hex_rgb(name)
        if rgb is not None:
            if depth == "24-bit":
                return f"{prefix}8;2;{rgb[0]};{rgb[1]};{rgb[2]}"
            if depth == "256":
                return f"{prefix}8;5;{_rgb_to_256(rgb)}"
    return None


def style_sgr(style: dict[str, Any] | None, color_depth: str) -> str:
    """Return an SGR prefix for *style*, or an empty string."""
    if not style or color_depth == "none":
        return ""
    codes: list[str] = []
    if style.get("bold"):
        codes.append("1")
    if style.get("dim"):
        codes.append("2")
    if style.get("italic"):
        codes.append("3")
    if style.get("underline"):
        codes.append("4")
    if style.get("reverse"):
        codes.append("7")

    fg = _color_code("fg", style.get("fg"), color_depth)
    bg = _color_code("bg", style.get("bg"), color_depth)
    if fg:
        codes.append(fg)
    if bg:
        codes.append(bg)
    if not codes:
        return ""
    return "\x1b[" + ";".join(codes) + "m"
