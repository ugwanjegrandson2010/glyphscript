import unittest
from typing import Any

from glyphscript.model import Art, Cell, Manifest, Profile


H = "0" * 64


class ArtTests(unittest.TestCase):
    def test_empty_put_get(self):
        art = Art.empty(3, 2)
        self.assertEqual(art.get(0, 0).glyph, " ")
        art = art.put(1, 1, Cell("#"))
        self.assertEqual(art.get(1, 1).glyph, "#")
        self.assertEqual(art.get(0, 0).glyph, " ")

    def test_roundtrip(self):
        art = Art.empty(4, 3, " ")
        art = art.put(0, 0, Cell("#", {"fg": "red"}))
        art = art.put(3, 2, Cell("@"))
        restored = Art.from_dict(art.to_dict())
        self.assertEqual(art, restored)

    def test_invalid_dimensions(self):
        for width, height in ((0, 1), (-1, 1), (1, 0), (1, -1)):
            cells = tuple((Cell(" "),) * width for _ in range(height))
            with self.assertRaises(ValueError):
                Art(width, height, cells)

    def test_invalid_row_width(self):
        with self.assertRaises(ValueError):
            Art(2, 2, ((Cell(" "), Cell(" ")), (Cell(" "),)))

    def test_put_out_of_bounds(self):
        art = Art.empty(2, 2)
        with self.assertRaises(IndexError):
            art.put(2, 0, Cell("#"))
        with self.assertRaises(IndexError):
            art.get(-1, 0)

    def test_cell_requires_glyph(self):
        bad_style: Any = ["not", "style"]
        with self.assertRaises(ValueError):
            Cell("")
        with self.assertRaises(ValueError):
            Cell("x", bad_style)

    def test_from_dict_bad_metadata(self):
        data = Art.empty(2, 2).to_dict()
        for key in ("format", "version"):
            bad = dict(data)
            bad[key] = "wrong" if key == "format" else 2
            with self.assertRaises(ValueError):
                Art.from_dict(bad)

    def test_from_dict_bad_cell_count(self):
        data = Art.empty(2, 2).to_dict()
        data["cells"] = data["cells"][:-1]
        with self.assertRaises(ValueError):
            Art.from_dict(data)


class ProfileTests(unittest.TestCase):
    def test_roundtrip(self):
        profile = Profile(mode="ansi256", color="256", ramp="@%#*+=-:. ", seed=7)
        restored = Profile.from_dict(profile.to_dict())
        self.assertEqual(profile, restored)

    def test_invalid_cell_aspect(self):
        for value in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                Profile(cell_aspect=value)

    def test_invalid_dither(self):
        bad_dither: Any = 1
        with self.assertRaises(ValueError):
            Profile(dither=bad_dither)

    def test_bad_format(self):
        data = Profile().to_dict()
        data["format"] = "wrong"
        with self.assertRaises(ValueError):
            Profile.from_dict(data)


class ManifestTests(unittest.TestCase):
    def make_manifest(self):
        return Manifest(
            source_path="examples/basic.gs",
            source_sha256=H,
            parameters={"width": 4, "height": 3},
            profile_sha256=H,
            calibration_sha256=H,
            output_sha256=H,
        )

    def test_roundtrip(self):
        manifest = self.make_manifest()
        restored = Manifest.from_dict(manifest.to_dict())
        self.assertEqual(manifest, restored)

    def test_invalid_hash(self):
        with self.assertRaises(ValueError):
            Manifest(
                source_path="x",
                source_sha256="short",
                parameters={},
                profile_sha256=H,
                calibration_sha256=H,
                output_sha256=H,
            )

    def test_invalid_parameters(self):
        bad_parameters: Any = ["not", "an", "object"]
        with self.assertRaises(ValueError):
            Manifest(
                source_path="x",
                source_sha256=H,
                parameters=bad_parameters,
                profile_sha256=H,
                calibration_sha256=H,
                output_sha256=H,
            )


if __name__ == "__main__":
    unittest.main()
