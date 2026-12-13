import unittest

from glyphscript.engine import evaluate
from glyphscript.parser import parse_source


SOURCE = """canvas 24x8
background fill " "
layer rect x=2 y=2 w=8 h=4 fill="#"
layer circle cx=18 cy=4 r=3 fill="@"
layer text s="HI" x=16 y=1 font="3x5"
render ascii art
"""


class EngineTests(unittest.TestCase):
    def test_background_and_dimensions(self):
        art = evaluate(parse_source(SOURCE))
        self.assertEqual((art.width, art.height), (24, 8))
        self.assertEqual(art.get(0, 0).glyph, " ")

    def test_rectangle(self):
        art = evaluate(parse_source(SOURCE))
        self.assertEqual(art.get(2, 2).glyph, "#")
        self.assertEqual(art.get(9, 5).glyph, "#")
        self.assertEqual(art.get(1, 1).glyph, " ")

    def test_circle_contains_center(self):
        art = evaluate(parse_source(SOURCE))
        self.assertEqual(art.get(18, 6).glyph, "@")

    def test_text_pixels(self):
        art = evaluate(parse_source(SOURCE))
        # H starts at (16,1): left column, middle bar, right column.
        self.assertEqual(art.get(16, 1).glyph, "#")
        self.assertEqual(art.get(18, 3).glyph, "#")
        self.assertEqual(art.get(16, 4).glyph, "#")

    def test_unknown_character(self):
        with self.assertRaisesRegex(ValueError, "not available"):
            evaluate(parse_source('canvas 4x4\nlayer text s="~" x=0 y=0\n'))

    def test_text_clips_at_canvas_edge(self):
        art = evaluate(parse_source('canvas 4x4\nlayer text s="AAA" x=2 y=0\n'))
        self.assertEqual(art.width, 4)
        self.assertEqual(art.height, 4)

    def test_rectangle_clips(self):
        art = evaluate(parse_source('canvas 4x4\nlayer rect x=2 y=2 w=8 h=8 fill=#\n'))
        self.assertEqual(art.get(3, 3).glyph, "#")


if __name__ == "__main__":
    unittest.main()
