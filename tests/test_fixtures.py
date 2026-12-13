import json
import unittest
from pathlib import Path

from glyphscript.canonical import sha256_canonical
from glyphscript.model import Art, Manifest, Profile

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class FixtureTests(unittest.TestCase):
    def test_art_fixture(self):
        raw = load("art_basic.json")
        art = Art.from_dict(raw)
        self.assertEqual(art.width, 4)
        self.assertEqual(art.height, 3)
        self.assertEqual(sha256_canonical(art.to_dict()), sha256_canonical(raw))

    def test_profile_fixture(self):
        raw = load("profile_ascii.json")
        profile = Profile.from_dict(raw)
        self.assertEqual(profile.mode, "ascii")
        self.assertEqual(sha256_canonical(profile.to_dict()), sha256_canonical(raw))

    def test_manifest_fixture_hashes(self):
        raw = load("manifest_min.json")
        manifest = Manifest.from_dict(raw)
        profile = Profile.from_dict(load("profile_ascii.json"))
        art = Art.from_dict(load("art_basic.json"))
        self.assertEqual(manifest.profile_sha256, sha256_canonical(profile.to_dict()))
        self.assertEqual(manifest.output_sha256, sha256_canonical(art.to_dict()))
        self.assertEqual(manifest.source_path, "examples/basic.gs")


if __name__ == "__main__":
    unittest.main()
