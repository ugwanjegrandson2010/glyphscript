import unittest

from glyphscript.ansi import style_sgr
from glyphscript.model import Art, Cell
from glyphscript.render import render, render_ansi, render_ascii, render_unicode


class AnsiRenderTests(unittest.TestCase):
    def test_style_names(self):
        self.assertIn("\x1b[31m", style_sgr({"fg": "red"}, "16"))
        self.assertIn("\x1b[44m", style_sgr({"bg": "blue"}, "16"))
        self.assertIn("1", style_sgr({"bold": True}, "16"))

    def test_style_24bit(self):
        self.assertIn("38;2;255;0;0", style_sgr({"fg": "#ff0000"}, "24-bit"))

    def test_style_256(self):
        code = style_sgr({"fg": "#ff0000"}, "256")
        self.assertIn("38;5;", code)

    def test_ansi_render(self):
        art = Art.empty(2, 1, " ")
        art = art.put(0, 0, Cell("#", {"fg": "red"}))
        output = render_ansi(art, Profile_for_ansi())
        self.assertIn("\x1b[31m", output)
        self.assertIn("\x1b[0m", output)
        self.assertIn("#", output)

    def test_unicode_profile_no_ansi(self):
        art = Art.empty(2, 1, " ")
        art = art.put(0, 0, Cell("#", {"fg": "red"}))
        self.assertNotIn("\x1b[", render(art, Profile_for_unicode()))

    def test_ascii_fallback_for_wide_glyph(self):
        art = Art.empty(2, 1, " ")
        art = art.put(0, 0, Cell("界"))
        self.assertEqual(render_ascii(art), "? ")

    def test_unicode_keeping_wide_is_fallback(self):
        art = Art.empty(2, 1, " ")
        art = art.put(0, 0, Cell("界"))
        self.assertEqual(render_unicode(art), "? ")

    def test_combining_mark_merges(self):
        art = Art.empty(2, 1, " ")
        art = art.put(0, 0, Cell("e\u0301"))
        self.assertEqual(render_unicode(art), "e\u0301 ")

    def test_ascii_combining_fallback(self):
        art = Art.empty(2, 1, " ")
        art = art.put(0, 0, Cell("e\u0301"))
        self.assertEqual(render_ascii(art), "? ")


def Profile_for_ansi():
    from glyphscript.model import Profile

    return Profile(mode="ansi", color="16")


def Profile_for_unicode():
    from glyphscript.model import Profile

    return Profile(mode="unicode", color="none")


if __name__ == "__main__":
    unittest.main()
