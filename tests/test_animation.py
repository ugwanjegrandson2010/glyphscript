import unittest

from glyphscript.animation import Film, film_from_frames
from glyphscript.model import Art, Cell


class AnimationTests(unittest.TestCase):
    def test_frame_at_loop(self):
        first = Art.empty(1, 1, " ")
        second = first.put(0, 0, Cell("#"))
        film = film_from_frames(first, second, loop=True)
        self.assertIs(film.frame_at(0), first)
        self.assertIs(film.frame_at(2), first)
        self.assertIs(film.frame_at(3), second)

    def test_frame_at_no_loop(self):
        first = Art.empty(1, 1, " ")
        second = first.put(0, 0, Cell("#"))
        film = film_from_frames(first, second, loop=False)
        self.assertEqual(film.frame_at(1), second)
        with self.assertRaises(IndexError):
            film.frame_at(2)

    def test_invalid_film(self):
        with self.assertRaises(ValueError):
            Film(frames=())
        with self.assertRaises(ValueError):
            film_from_frames(Art.empty(1, 1, " "), fps=0)


if __name__ == "__main__":
    unittest.main()
