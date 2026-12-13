import random
import unittest

from glyphscript.canonical import sha256_canonical
from glyphscript.model import Art, Cell, Manifest, Profile

H = "0" * 64


class RoundTripPropertyTests(unittest.TestCase):
    def test_random_art_roundtrip(self):
        rnd = random.Random(1234)
        glyphs = " .:-=+*#%@"
        styles = [None, {"fg": "red"}, {"bg": "blue", "bold": True}]
        for _ in range(100):
            width = rnd.randint(1, 12)
            height = rnd.randint(1, 12)
            rows = tuple(
                tuple(
                    Cell(glyph=rnd.choice(glyphs), style=rnd.choice(styles))
                    for _ in range(width)
                )
                for _ in range(height)
            )
            art = Art(width=width, height=height, cells=rows)
            restored = Art.from_dict(art.to_dict())
            self.assertEqual(art, restored)
            self.assertEqual(
                sha256_canonical(art.to_dict()),
                sha256_canonical(restored.to_dict()),
            )

    def test_random_profile_roundtrip(self):
        rnd = random.Random(5678)
        for _ in range(100):
            profile = Profile(
                mode=rnd.choice(["ascii", "unicode", "ansi", "ansi256"]),
                color=rnd.choice(["none", "16", "256", "24-bit"]),
                fit=rnd.choice(["contain", "cover", "fixed"]),
                ramp="".join(rnd.choice(" .:-=+*#%@") for _ in range(rnd.randint(2, 16))),
                dither=rnd.choice([True, False]),
                seed=rnd.randint(0, 10000),
                font=rnd.choice(["built-in-3x5", "built-in-5x7"]),
                cell_aspect=round(rnd.uniform(0.2, 2.0), 3),
            )
            restored = Profile.from_dict(profile.to_dict())
            self.assertEqual(profile, restored)

    def test_random_manifest_roundtrip(self):
        rnd = random.Random(9012)
        for _ in range(100):
            manifest = Manifest(
                source_path=f"examples/{rnd.randint(0, 99)}.gs",
                source_sha256=H,
                parameters={"seed": rnd.randint(0, 1000), "width": rnd.randint(1, 100)},
                profile_sha256=H,
                calibration_sha256=H,
                output_sha256=H,
                tool_version=f"0.0.{rnd.randint(0, 9)}",
            )
            restored = Manifest.from_dict(manifest.to_dict())
            self.assertEqual(manifest, restored)


if __name__ == "__main__":
    unittest.main()
