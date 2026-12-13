import unittest

from glyphscript.width import char_width, text_width


class WidthTests(unittest.TestCase):
    def test_ascii_width(self):
        self.assertEqual(char_width("A"), 1)
        self.assertEqual(text_width("ABC"), 3)

    def test_wide_emoji(self):
        self.assertEqual(char_width("界"), 2)
        self.assertEqual(text_width("界A"), 3)

    def test_combining_mark(self):
        self.assertEqual(char_width("\u0301"), 0)
        self.assertEqual(text_width("e\u0301"), 1)

    def test_ambiguous_width(self):
        self.assertEqual(char_width("±", ambiguous_width=1), 1)
        self.assertEqual(char_width("±", ambiguous_width=2), 2)


if __name__ == "__main__":
    unittest.main()
