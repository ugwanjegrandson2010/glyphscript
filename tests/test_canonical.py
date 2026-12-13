import unittest

from glyphscript.canonical import (
    CanonicalError,
    canonical_bytes,
    canonical_json,
    sha256_canonical,
    sha256_hex,
)


class CanonicalTests(unittest.TestCase):
    def test_key_order_does_not_matter(self):
        left = {"b": 1, "a": {"d": 2, "c": 3}}
        right = {"a": {"c": 3, "d": 2}, "b": 1}
        self.assertEqual(canonical_bytes(left), canonical_bytes(right))
        self.assertEqual(sha256_canonical(left), sha256_canonical(right))

    def test_compact_json(self):
        self.assertEqual(canonical_json({"a": 1, "b": [2, 3]}), '{"a":1,"b":[2,3]}')

    def test_unicode_is_utf8(self):
        self.assertEqual(canonical_json("é"), '"é"')
        self.assertEqual(canonical_bytes("é"), canonical_json("é").encode("utf-8"))

    def test_tuple_serializes_like_list(self):
        self.assertEqual(canonical_json({"a": (1, 2)}), canonical_json({"a": [1, 2]}))

    def test_rejects_non_finite_float(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(CanonicalError):
                canonical_bytes({"x": value})

    def test_rejects_non_string_key(self):
        with self.assertRaises(CanonicalError):
            canonical_bytes({1: "x"})

    def test_rejects_unknown_type(self):
        class Weird:
            pass

        with self.assertRaises(CanonicalError):
            canonical_bytes(Weird())

    def test_sha256_hex(self):
        self.assertEqual(sha256_hex("abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        self.assertEqual(len(sha256_hex(b"x")), 64)


if __name__ == "__main__":
    unittest.main()
