import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from glyphscript.cli import main

FIXTURES = Path(__file__).parent / "fixtures"
EXAMPLE = Path(__file__).parents[1] / "examples" / "m1_basic.gs"
ANSI_PROFILE = FIXTURES / "profile_ansi16.json"
UNICODE_PROFILE = FIXTURES / "profile_unicode.json"


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_validate_art(self):
        code, out, err = self.run_cli(["validate-art", str(FIXTURES / "art_basic.json")])
        self.assertEqual(code, 0)
        self.assertIn("ok art 4x3", out)
        self.assertEqual(err, "")

    def test_validate_profile(self):
        code, out, _ = self.run_cli(["validate-profile", str(FIXTURES / "profile_ascii.json")])
        self.assertEqual(code, 0)
        self.assertIn("ok profile mode=ascii", out)

    def test_validate_manifest(self):
        code, out, _ = self.run_cli(["validate-manifest", str(FIXTURES / "manifest_min.json")])
        self.assertEqual(code, 0)
        self.assertIn("ok manifest source=examples/basic.gs", out)

    def test_canonical(self):
        code, out, _ = self.run_cli(["canonical", str(FIXTURES / "art_basic.json")])
        self.assertEqual(code, 0)
        self.assertIn('"format":"glyph-art"', out)

    def test_hash_commands(self):
        code, raw_hash, _ = self.run_cli(["hash-file", str(FIXTURES / "art_basic.json")])
        self.assertEqual(code, 0)
        self.assertEqual(len(raw_hash.strip()), 64)
        code, canonical_hash, _ = self.run_cli(["hash-canonical", str(FIXTURES / "art_basic.json")])
        self.assertEqual(code, 0)
        self.assertNotEqual(raw_hash.strip(), canonical_hash.strip())

    def test_demo(self):
        code, out, _ = self.run_cli(["demo"])
        self.assertEqual(code, 0)
        self.assertIn('"format":"glyph-art"', out)

    def test_run_example(self):
        code, out, _ = self.run_cli(["run", str(EXAMPLE)])
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), 8)
        self.assertIn("#", out)
        self.assertIn("@", out)

    def test_eval_example(self):
        code, out, _ = self.run_cli(["eval", str(EXAMPLE)])
        self.assertEqual(code, 0)
        value = json.loads(out)
        self.assertEqual(value["format"], "glyph-art")
        self.assertEqual((value["width"], value["height"]), (24, 8))

    def test_render_with_ansi_profile(self):
        code, out, _ = self.run_cli(
            ["render", str(EXAMPLE), "--profile", str(ANSI_PROFILE)]
        )
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), 8)
        self.assertIn("#", out)

    def test_render_art_with_ansi_profile(self):
        code, out, _ = self.run_cli(
            ["render-art", str(FIXTURES / "art_styled.json"), "--profile", str(ANSI_PROFILE)]
        )
        self.assertEqual(code, 0)
        self.assertIn("\x1b[", out)

    def test_render_with_unicode_profile(self):
        code, out, _ = self.run_cli(
            ["render", str(EXAMPLE), "--profile", str(UNICODE_PROFILE)]
        )
        self.assertEqual(code, 0)
        self.assertNotIn("\x1b[", out)

    def test_invalid_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text('{"format":"wrong"}', encoding="utf-8")
            code, _, err = self.run_cli(["validate-art", str(bad)])
            self.assertEqual(code, 2)
            self.assertIn("error", err)


if __name__ == "__main__":
    unittest.main()
