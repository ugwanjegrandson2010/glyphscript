import unittest

from glyphscript.parser import ParseError, Rect, Text, parse_source


SOURCE = """canvas 24x8
background fill " "
layer rect x=2 y=2 w=8 h=4 fill="#"
layer circle cx=18 cy=4 r=3 fill="@"
layer text s="HI" x=16 y=1 font="3x5"
render ascii art
"""


class ParserTests(unittest.TestCase):
    def test_parse_full_scene(self):
        program = parse_source(SOURCE)
        self.assertEqual(program.canvas.width, 24)
        self.assertEqual(program.canvas.height, 8)
        self.assertEqual(program.background.glyph, " ")
        self.assertEqual(len(program.layers), 3)
        self.assertEqual(program.render_mode, "ascii")

    def test_default_background_and_font(self):
        program = parse_source("canvas 4x4\nlayer text s=A x=0 y=0\n")
        self.assertEqual(program.background.glyph, " ")
        self.assertIsInstance(program.layers[0], Text)
        self.assertEqual(program.layers[0].font, "3x5")

    def test_accepts_fill_space_form(self):
        program = parse_source('canvas 4x4\nbackground fill "#"\nlayer rect x=0 y=0 w=2 h=2 fill "#"\n')
        self.assertEqual(program.background.glyph, "#")
        self.assertIsInstance(program.layers[0], Rect)
        self.assertEqual(program.layers[0].fill, "#")

    def test_missing_canvas(self):
        with self.assertRaisesRegex(ParseError, "missing canvas"):
            parse_source("layer rect x=0 y=0 w=1 h=1 fill=#")

    def test_bad_canvas(self):
        with self.assertRaisesRegex(ParseError, "positive"):
            parse_source("canvas 0x3\n")

    def test_missing_key(self):
        with self.assertRaisesRegex(ParseError, "missing w"):
            parse_source("canvas 4x4\nlayer rect x=0 y=0 h=2 fill=#\n")

    def test_bad_integer(self):
        with self.assertRaisesRegex(ParseError, "must be an integer"):
            parse_source("canvas 4x4\nlayer rect x=0 y=0 w=x h=2 fill=#\n")

    def test_unknown_line(self):
        with self.assertRaisesRegex(ParseError, "unexpected line"):
            parse_source("canvas 4x4\nnonsense\n")

    def test_bad_render_mode(self):
        with self.assertRaisesRegex(ParseError, "unsupported render mode"):
            parse_source("canvas 4x4\nrender svg art\n")


if __name__ == "__main__":
    unittest.main()
