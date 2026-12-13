import unittest

from glyphscript.diff import diff_count, diff_frames
from glyphscript.model import Art, Cell


class DiffTests(unittest.TestCase):
    def test_identical_frames(self):
        art = Art.empty(3, 2, " ")
        self.assertEqual(diff_frames(art, art), ())
        self.assertEqual(diff_count(art, art), 0)

    def test_changed_cell(self):
        previous = Art.empty(3, 2, " ")
        current = previous.put(1, 1, Cell("#"))
        updates = diff_frames(previous, current)
        self.assertEqual(len(updates), 1)
        self.assertEqual((updates[0].x, updates[0].y), (1, 1))
        self.assertEqual(updates[0].cell.glyph, "#")

    def test_dimension_change_full_frame(self):
        previous = Art.empty(2, 2, " ")
        current = Art.empty(3, 2, " ")
        self.assertEqual(diff_count(previous, current), 6)


if __name__ == "__main__":
    unittest.main()
