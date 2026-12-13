"""Frame differencing for terminal animation."""

from __future__ import annotations

from dataclasses import dataclass

from .model import Art, Cell


@dataclass(frozen=True)
class CellUpdate:
    x: int
    y: int
    cell: Cell


def diff_frames(previous: Art, current: Art) -> tuple[CellUpdate, ...]:
    """Return changed cells.

    If dimensions differ, every cell in the current frame is an update.
    """
    if (previous.width, previous.height) != (current.width, current.height):
        return tuple(
            CellUpdate(x=x, y=y, cell=current.get(x, y))
            for y in range(current.height)
            for x in range(current.width)
        )
    return tuple(
        CellUpdate(x=x, y=y, cell=current.get(x, y))
        for y in range(current.height)
        for x in range(current.width)
        if previous.get(x, y) != current.get(x, y)
    )


def diff_count(previous: Art, current: Art) -> int:
    return len(diff_frames(previous, current))
