import contextlib
import io
import unittest
from pathlib import Path

from glyphscript.cli import main

ROOT = Path(__file__).parents[1]
EXAMPLES = ROOT / "examples"


def run_cli(argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class ExampleScriptTests(unittest.TestCase):
    def test_basic_example(self):
        code, out, err = run_cli(["script", str(EXAMPLES / "basic.gs")])
        self.assertEqual(code, 0, err)
        lines = out.splitlines()
        self.assertEqual(len(lines), 8)
        self.assertTrue(all(len(line) == 24 for line in lines))
        self.assertIn("#", out)
        self.assertIn("@", out)

    def test_composition_example(self):
        code, out, err = run_cli(["script", str(EXAMPLES / "composition.gs")])
        self.assertEqual(code, 0, err)
        lines = out.splitlines()
        self.assertEqual(len(lines), 8)
        self.assertTrue(all(len(line) == 12 for line in lines))
        self.assertIn("#", out)
        self.assertIn("@", out)

    def test_demo_example(self):
        code, out, err = run_cli(["script", str(EXAMPLES / "demo.gs")])
        self.assertEqual(code, 0, err)
        lines = out.splitlines()
        self.assertEqual(len(lines), 24)
        self.assertTrue(all(len(line) == 48 for line in lines))
        self.assertIn("#", out)
        self.assertIn("O", out)

    def test_script_accepts_profile(self):
        code, out, err = run_cli(
            ["script", str(EXAMPLES / "basic.gs"),
             "--profile", str(ROOT / "tests/fixtures/profile_ansi16.json")]
        )
        self.assertEqual(code, 0, err)
        lines = out.splitlines()
        self.assertEqual(len(lines), 8)
        self.assertTrue(all(len(line) == 24 for line in lines))

    def test_m1_example_uses_m1_command(self):
        code, out, err = run_cli(["run", str(EXAMPLES / "m1_basic.gs")])
        self.assertEqual(code, 0, err)
        lines = out.splitlines()
        self.assertEqual(len(lines), 8)
        self.assertTrue(all(len(line) == 24 for line in lines))
        self.assertIn("#", out)

    def test_m1_example_rejected_by_script_command(self):
        code, _, err = run_cli(["script", str(EXAMPLES / "m1_basic.gs")])
        self.assertEqual(code, 2)
        self.assertIn("error", err)


if __name__ == "__main__":
    unittest.main()
