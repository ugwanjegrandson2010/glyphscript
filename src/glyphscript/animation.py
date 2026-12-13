"""A small deterministic animation model."""

from __future__ import annotations

from dataclasses import dataclass

from .model import Art


@dataclass(frozen=True)
class Film:
    frames: tuple[Art, ...]
    loop: bool = True
    fps: int = 10

    def __post_init__(self) -> None:
        if not self.frames:
            raise ValueError("film must contain at least one frame")
        if (
            not isinstance(self.fps, int)
            or isinstance(self.fps, bool)
            or self.fps <= 0
        ):
            raise ValueError("fps must be a positive integer")

    def frame_at(self, index: int) -> Art:
        if self.loop:
            index %= len(self.frames)
        if not 0 <= index < len(self.frames):
            raise IndexError("frame index out of range")
        return self.frames[index]


def film_from_frames(
    *frames: Art,
    loop: bool = True,
    fps: int = 10,
) -> Film:
    if not frames:
        raise ValueError("film must contain at least one frame")
    return Film(frames=tuple(frames), loop=loop, fps=fps)
