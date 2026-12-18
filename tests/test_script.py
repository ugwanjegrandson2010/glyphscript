import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from glyphscript.cli import main
from glyphscript.script import ScriptError, parse_script, render_script


def render(source: str) -> str:
    return render_script(parse_script(source))


def art(source: str):
    from glyphscript.script import evaluate_script

    return evaluate_script(parse_script(source))


SCRIPT_TESTS = {
    "two_scenes": """let base = scene
  canvas 8x4
  background fill " "
  layer rect x=0 y=0 w=4 h=4 fill="#"
end

let accent = scene
  canvas 4x4
  background fill " "
  layer rect x=0 y=0 w=2 h=4 fill="@"
end

let combined = overlay base accent 4 0
render combined ascii art
""",
    "pad_default_fill": """let base = scene
  canvas 2x2
  background fill " "
  layer rect x=0 y=0 w=1 h=1 fill="#"
end

let padded = pad base 4 4
render padded ascii art
""",
    "pad_custom_fill": """let base = scene
  canvas 2x2
  background fill " "
  layer rect x=0 y=0 w=1 h=1 fill="#"
end

let padded = pad base 4 4 "."
render padded ascii art
""",
    "overlay_order": """let base = scene
  canvas 4x4
  background fill " "
  layer rect x=0 y=0 w=1 h=1 fill="#"
end

let top = scene
  canvas 1x1
  background fill " "
  layer rect x=0 y=0 w=1 h=1 fill="@"
end

let combined = overlay base top 0 0
render combined ascii art
""",
    "tile_repeats": """let base = scene
  canvas 2x1
  background fill " "
  layer rect x=0 y=0 w=2 h=1 fill="#"
end

let tiled = tile base 2 1
render tiled ascii art
""",
    "crop": """let base = scene
  canvas 4x4
  background fill " "
  layer rect x=1 y=1 w=1 h=1 fill="#"
end

let cropped = crop base 1 1 2 2
render cropped ascii art
""",
}


class ScriptParseTests(unittest.TestCase):
    def test_scene_block_does_not_consume_next_statement(self):
        script = parse_script(SCRIPT_TESTS["two_scenes"])
        self.assertEqual([let.name for let in script.lets], ["base", "accent", "combined"])
        self.assertEqual(script.render.name, "combined")

    def test_two_scenes_render_both_contents(self):
        out = render(SCRIPT_TESTS["two_scenes"])
        self.assertEqual(len(out.splitlines()), 4)
        self.assertIn("#", out)
        self.assertIn("@", out)

    def test_pad_defaults_to_space(self):
        out = render(SCRIPT_TESTS["pad_default_fill"])
        self.assertEqual(len(out.splitlines()), 4)
        self.assertEqual(len(out.splitlines()[0]), 4)
        self.assertEqual(out.splitlines()[0], "#   ")
        self.assertEqual(out.splitlines()[1], "    ")
        self.assertEqual(out.splitlines()[3], "    ")

    def test_pad_custom_fill(self):
        out = render(SCRIPT_TESTS["pad_custom_fill"])
        self.assertEqual(out.splitlines()[0], "# ..")
        self.assertEqual(out.splitlines()[2], "....")

    def test_overlay_top_wins(self):
        out = render(SCRIPT_TESTS["overlay_order"])
        self.assertEqual(out[0][0], "@")

    def test_tile_repeats(self):
        out = render(SCRIPT_TESTS["tile_repeats"])
        self.assertEqual(out, "####")

    def test_crop_dimensions_and_contents(self):
        out = render(SCRIPT_TESTS["crop"])
        self.assertEqual(len(out.splitlines()), 2)
        self.assertEqual(len(out.splitlines()[0]), 2)
        self.assertIn("#", out)


class ScriptErrorTests(unittest.TestCase):
    def test_unknown_variable(self):
        with self.assertRaises(ScriptError):
            render("let a = overlay missing base 0 0\nrender a ascii art\n")

    def test_missing_render(self):
        with self.assertRaises(ScriptError):
            parse_script("let a = scene\n  canvas 2x2\nend\n")

    def test_multiple_renders(self):
        with self.assertRaises(ScriptError):
            parse_script(
                "let a = scene\n  canvas 2x2\nend\nrender a ascii art\nrender a ansi art\n"
            )

    def test_unknown_composition_op(self):
        with self.assertRaises(ScriptError):
            parse_script("let a = flip base\nrender a ascii art\n")

    def test_bad_pad_arity(self):
        with self.assertRaises(ScriptError):
            parse_script("let a = pad base 4\nrender a ascii art\n")

    def test_unclosed_scene(self):
        with self.assertRaises(ScriptError):
            parse_script("let a = scene\n  canvas 2x2\n")

    def test_unknown_variable_after_scene(self):
        # Regression: a scene block must not swallow the next line.
        with self.assertRaises(ScriptError):
            render("let a = scene\n  canvas 2x2\nend\nrender missing ascii art\n")


class ScriptCliTests(unittest.TestCase):
    def run_cli(self, argv):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_script_command(self):
        example = Path(__file__).parents[1] / "examples" / "composition.gs"
        code, out, err = self.run_cli(["script", str(example)])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(len(out.splitlines()), 12)
        self.assertIn("#", out)
        self.assertIn("@", out)

    def test_script_eval_command(self):
        example = Path(__file__).parents[1] / "examples" / "composition.gs"
        code, out, _ = self.run_cli(["script-eval", str(example)])
        self.assertEqual(code, 0)
        value = json.loads(out)
        self.assertEqual(value["format"], "glyph-art")
        self.assertEqual((value["width"], value["height"]), (32, 12))

    def test_script_command_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.gs"
            bad.write_text("render missing ascii art\n", encoding="utf-8")
            code, _, err = self.run_cli(["script", str(bad)])
            self.assertEqual(code, 2)
            self.assertIn("error", err)

    def test_demo_example(self):
        example = Path(__file__).parents[1] / "examples" / "demo.gs"
        code, out, err = self.run_cli(["script", str(example)])
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        lines = out.splitlines()
        self.assertEqual(len(lines), 24)
        self.assertTrue(all(len(line) == 48 for line in lines))
        self.assertIn("#", out)
        self.assertIn("O", out)


if __name__ == "__main__":
    unittest.main()