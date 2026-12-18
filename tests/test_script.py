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


SIMPLE = """canvas 12 10
background " "
rect 1 1 4 2 "#"
circle 9 4 2 "O"
text "HI" 1 6 "3x5"
render ascii
"""

COMPOSITION = """scene base 24 8
  background " "
  rect 2 2 8 4 "#"
end

scene accent 8 8
  background " "
  circle 4 4 3 "@"
end

let combined = overlay base accent 8 0
let tiled = tile combined 2 1
let cropped = crop tiled 0 0 12 8
let padded = pad cropped 32 12 "."

render ascii padded
"""

PAD_DEFAULT = """scene base 2 2
  background " "
  rect 0 0 1 1 "#"
end

let padded = pad base 4 4
render ascii padded
"""

PAD_CUSTOM = """scene base 2 2
  background " "
  rect 0 0 1 1 "#"
end

let padded = pad base 4 4 "."
render ascii padded
"""

OVERLAY_ORDER = """scene base 4 4
  background " "
  rect 0 0 1 1 "#"
end

scene top 1 1
  background " "
  rect 0 0 1 1 "@"
end

let combined = overlay base top 0 0
render ascii combined
"""

TILE_REPEATS = """scene base 2 1
  background " "
  rect 0 0 2 1 "#"
end

let tiled = tile base 2 1
render ascii tiled
"""

CROP = """scene base 4 4
  background " "
  rect 1 1 1 1 "#"
end

let cropped = crop base 1 1 2 2
render ascii cropped
"""


class ScriptParseTests(unittest.TestCase):
    def test_simple_scene_renders(self):
        out = render(SIMPLE)
        lines = out.splitlines()
        self.assertEqual(len(lines), 10)
        self.assertTrue(all(len(line) == 12 for line in lines))
        self.assertIn("#", out)
        self.assertIn("O", out)
        self.assertIn("###", out)

    def test_comments(self):
        source = "// leading comment\ncanvas 4 4\n# full line comment\nbackground \" \"\nrect 0 0 2 2 \"#\" // trailing comment\nrender ascii\n"
        out = render(source)
        self.assertEqual(len(out.splitlines()), 4)
        self.assertEqual(out.splitlines()[0], "##  ")

    def test_scene_and_let_structure(self):
        script = parse_script(COMPOSITION)
        self.assertIsNone(script.implicit)
        self.assertEqual([scene.name for scene in script.scenes], ["base", "accent"])
        self.assertEqual([let.name for let in script.lets], ["combined", "tiled", "cropped", "padded"])
        self.assertEqual(script.render.mode, "ascii")
        self.assertEqual(script.render.target, "padded")

    def test_composition_dimensions_and_contents(self):
        out = render(COMPOSITION)
        lines = out.splitlines()
        self.assertEqual(len(lines), 12)
        self.assertTrue(all(len(line) == 32 for line in lines))
        self.assertIn("#", out)
        self.assertIn("@", out)

    def test_pad_defaults_to_space(self):
        out = render(PAD_DEFAULT)
        self.assertEqual(out.splitlines(), ["#   ", "    ", "    ", "    "])

    def test_pad_custom_fill(self):
        out = render(PAD_CUSTOM)
        self.assertEqual(out.splitlines(), ["# ..", "  ..", "....", "...."])

    def test_overlay_top_wins(self):
        out = render(OVERLAY_ORDER)
        self.assertEqual(out.splitlines()[0][0], "@")

    def test_tile_repeats(self):
        self.assertEqual(render(TILE_REPEATS), "####")

    def test_crop_dimensions_and_contents(self):
        out = render(CROP)
        self.assertEqual(len(out.splitlines()), 2)
        self.assertEqual(len(out.splitlines()[0]), 2)
        self.assertIn("#", out)


class ScriptErrorTests(unittest.TestCase):
    def test_unknown_variable(self):
        with self.assertRaises(ScriptError):
            render(
                "scene base 4 4\n  background \" \"\n  rect 0 0 1 1 \"#\"\nend\n"
                "let a = overlay missing base 0 0\nrender ascii a\n"
            )

    def test_missing_render(self):
        with self.assertRaises(ScriptError):
            parse_script("canvas 2 2\n")

    def test_multiple_renders(self):
        with self.assertRaises(ScriptError):
            parse_script("canvas 2 2\nrender ascii\nrender ansi\n")

    def test_unknown_composition_op(self):
        with self.assertRaises(ScriptError):
            render(
                "scene base 4 4\n  background \" \"\n  rect 0 0 1 1 \"#\"\nend\n"
                "let a = flip base\nrender ascii a\n"
            )

    def test_bad_pad_arity(self):
        with self.assertRaises(ScriptError):
            render(
                "scene base 4 4\n  background \" \"\n  rect 0 0 1 1 \"#\"\nend\n"
                "let a = pad base 4\nrender ascii a\n"
            )

    def test_unclosed_scene(self):
        with self.assertRaises(ScriptError):
            parse_script("scene base 2 2\n  background \" \"\n")

    def test_shape_before_canvas(self):
        with self.assertRaises(ScriptError):
            parse_script('rect 0 0 1 1 "#"\nrender ascii\n')

    def test_background_before_canvas(self):
        with self.assertRaises(ScriptError):
            parse_script('background "."\nrender ascii\n')

    def test_invalid_canvas(self):
        with self.assertRaises(ScriptError):
            parse_script("canvas 0 2\nrender ascii\n")

    def test_unknown_render_target(self):
        with self.assertRaises(ScriptError):
            render("canvas 2 2\nrender ascii missing\n")

    def test_missing_canvas_or_scene(self):
        with self.assertRaises(ScriptError):
            parse_script("render ascii\n")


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
        lines = out.splitlines()
        self.assertEqual(len(lines), 8)
        self.assertTrue(all(len(line) == 12 for line in lines))
        self.assertIn("#", out)
        self.assertIn("@", out)

    def test_script_eval_command(self):
        example = Path(__file__).parents[1] / "examples" / "composition.gs"
        code, out, _ = self.run_cli(["script-eval", str(example)])
        self.assertEqual(code, 0)
        value = json.loads(out)
        self.assertEqual(value["format"], "glyph-art")
        self.assertEqual((value["width"], value["height"]), (12, 8))

    def test_script_command_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.gs"
            bad.write_text('rect 0 0 1 1 "#"\nrender ascii\n', encoding="utf-8")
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