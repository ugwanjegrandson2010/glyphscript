import unittest

from glyphscript.model import Art, Cell
from glyphscript.ops import crop, flip_horizontal, flip_vertical, overlay, pad, tile


class OpsTests(unittest.TestCase):
    def test_overlay_clips_and_paints(self):
        base = Art.empty(4, 4, " ")
        top = Art.empty(3, 2, "#")
        result = overlay(base, top, 2, 2)
        self.assertEqual(result.get(2, 2).glyph, "#")
        self.assertEqual(result.get(3, 3).glyph, "#")
        self.assertEqual(result.get(0, 0).glyph, " ")

    def test_tile_dimensions_and_repetition(self):
        art = Art.empty(2, 1, " ")
        art = art.put(0, 0, Cell("A"))
        art = art.put(1, 0, Cell("B"))
        tiled = tile(art, 2, 2)
        self.assertEqual((tiled.width, tiled.height), (4, 2))
        self.assertEqual(tiled.get(0, 0).glyph, "A")
        self.assertEqual(tiled.get(2, 0).glyph, "A")
        self.assertEqual(tiled.get(3, 1).glyph, "B")

    def test_crop(self):
        art = Art.empty(4, 4, " ")
        art = art.put(1, 1, Cell("#"))
        cropped = crop(art, 1, 1, 2, 2)
        self.assertEqual((cropped.width, cropped.height), (2, 2))
        self.assertEqual(cropped.get(0, 0).glyph, "#")

    def test_crop_outside(self):
        with self.assertRaises(ValueError):
            crop(Art.empty(4, 4), 2, 2, 3, 3)

    def test_pad(self):
        art = Art.empty(2, 2, " ")
        padded = pad(art, 4, 3, ".")
        self.assertEqual((padded.width, padded.height), (4, 3))
        self.assertEqual(padded.get(0, 0).glyph, " ")
        self.assertEqual(padded.get(2, 2).glyph, ".")

    def test_pad_too_small(self):
        with self.assertRaises(ValueError):
            pad(Art.empty(4, 4), 3, 3)

    def test_flips(self):
        art = Art.empty(2, 2, " ")
        art = art.put(0, 0, Cell("#"))
        self.assertEqual(flip_horizontal(art).get(1, 0).glyph, "#")
        self.assertEqual(flip_vertical(art).get(0, 1).glyph, "#")


if __name__ == "__main__":
    unittest.main()
