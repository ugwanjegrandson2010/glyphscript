import unittest

from glyphscript.model import Art, Cell, Profile
from glyphscript.render import render, render_ascii


class RenderTests(unittest.TestCase):
    def test_render_ascii(self):
        art = Art.empty(3, 2, " ")
        art = art.put(0, 0, Cell("#"))
        self.assertEqual(render_ascii(art), "#  \n   ")

    def test_render_profile_ascii(self):
        art = Art.empty(2, 1, " ")
        art = art.put(0, 0, Cell("#"))
        self.assertEqual(render(art, Profile(mode="ascii")), "# ")

    def test_render_unsupported_mode(self):
        art = Art.empty(1, 1, " ")
        with self.assertRaises(ValueError):
            render(art, Profile(mode="ansi256"))


if __name__ == "__main__":
    unittest.main()
