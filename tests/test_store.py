import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from glyphscript.canonical import canonical_bytes
from glyphscript.cli import main
from glyphscript.store import CALIBRATION_NONE, Store, StoreError

SCRIPT = """canvas 12 6
background " "
rect 1 1 6 3 "#"
circle 9 3 2 "@"
render ascii
"""

SCRIPT_2 = """canvas 12 6
background " "
rect 1 1 8 3 "#"
circle 9 3 2 "@"
render ascii
"""

TIMESTAMP = "2026-01-01T00:00:00+00:00"


class StoreTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.worktree = self.root / "wt"
        self.worktree.mkdir()
        self.store = Store(self.worktree / ".glyph")
        self.store.init()

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name: str, text: str) -> None:
        (self.worktree / name).write_text(text, encoding="utf-8")

    def add_commit(self, message: str, text: str = SCRIPT, timestamp: str = TIMESTAMP,
                   allow_empty: bool = False):
        self.write("a.gs", text)
        self.store.add("a.gs")
        return self.store.commit_index(message, timestamp=timestamp, allow_empty=allow_empty)

    def test_init_status_and_lifecycle(self):
        self.write("a.gs", SCRIPT)
        self.assertEqual(self.store.status(), "untracked:  a.gs")
        self.store.add("a.gs")
        self.assertIn("new file:   a.gs", self.store.status())
        oid = self.store.commit_index("first", timestamp=TIMESTAMP)
        self.assertTrue(oid)
        self.assertEqual(self.store.status(), "nothing to commit, working tree clean")
        self.assertEqual(len(self.store.log()), 1)
        self.assertEqual(self.store.verify(), ())
        rendered = self.store.render_commit()
        self.assertIn("#", rendered)
        self.assertIn("@", rendered)
        shown = self.store.show("HEAD")
        self.assertIn(f"commit {oid}", shown)
        self.assertIn("a.gs", shown)

    def test_verify_detects_corruption(self):
        oid = self.add_commit("first")
        commit = self.store.read_commit(oid)
        object_path = self.store._path(commit.output_sha256)
        data = bytearray(object_path.read_bytes())
        data[-1] ^= 0xFF
        object_path.write_bytes(bytes(data))
        errors = self.store.verify()
        self.assertTrue(errors)
        self.assertTrue(any("hash mismatch" in error for error in errors))

    def test_verify_detects_missing_object(self):
        oid = self.add_commit("first")
        commit = self.store.read_commit(oid)
        object_path = self.store._path(commit.output_sha256)
        object_path.unlink()
        errors = self.store.verify()
        self.assertTrue(any("missing object" in error for error in errors))

    def test_rebuild_without_worktree(self):
        oid = self.add_commit("first")
        rendered = self.store.render_commit(oid)
        clone_root = self.root / "clone"
        clone_root.mkdir()
        shutil.copytree(self.worktree / ".glyph", clone_root / ".glyph")
        clone = Store(clone_root / ".glyph")
        self.assertEqual(clone.verify(), ())
        self.assertEqual(clone.render_commit(oid), rendered)
        self.assertEqual(clone.read_commit(oid).source_path, "a.gs")

    def test_branch_and_checkout(self):
        first = self.add_commit("first")
        self.store.branch("feature")
        self.assertEqual(self.store.checkout("feature"), first)
        self.write("a.gs", SCRIPT_2)
        self.store.add("a.gs")
        second = self.store.commit_index("second", timestamp=TIMESTAMP)
        self.assertNotEqual(first, second)
        self.assertEqual(self.store.read_commit(first).parents, ())
        self.assertEqual(self.store.read_commit(second).parents, (first,))
        self.assertEqual(self.store.head(), second)
        self.assertEqual(self.store.resolve_ref("refs/heads/main"), first)
        self.assertEqual(self.store.checkout("main"), first)
        self.assertIn("6 3", self.worktree.joinpath("a.gs").read_text(encoding="utf-8"))
        self.assertEqual(self.store.verify(), ())

    def test_deterministic_commit_and_dedup(self):
        first = self.add_commit("same", timestamp=TIMESTAMP)
        second = self.add_commit("same", timestamp=TIMESTAMP, allow_empty=True)
        first_commit = self.store.read_commit(first)
        second_commit = self.store.read_commit(second)
        self.assertEqual(first_commit.tree, second_commit.tree)
        self.assertEqual(first_commit.source_blob, second_commit.source_blob)
        self.assertEqual(first_commit.output_sha256, second_commit.output_sha256)
        self.assertEqual(first_commit.profile_sha256, second_commit.profile_sha256)
        self.assertEqual(self.store.verify(), ())

    def test_empty_commit_rejected(self):
        self.add_commit("first")
        with self.assertRaises(StoreError):
            self.add_commit("empty", allow_empty=False)

    def test_index_reflects_worktree_changes(self):
        first = self.add_commit("first")
        self.write("a.gs", SCRIPT_2)
        self.assertIn("modified (worktree): a.gs", self.store.status())
        self.store.add("a.gs")
        self.assertNotIn("modified (worktree): a.gs", self.store.status())
        oid = self.store.commit_index("second", timestamp=TIMESTAMP)
        self.assertEqual(self.store.read_commit(oid).parents, (first,))
        self.assertEqual(self.store.verify(), ())

    def test_commit_with_profile(self):
        self.write("a.gs", SCRIPT)
        self.write(
            "profile.json",
            json.dumps(
                {
                    "format": "glyph-profile",
                    "version": 1,
                    "mode": "ansi",
                    "color": "16",
                    "fit": "contain",
                    "ramp": " .:-=+*#%@",
                    "dither": False,
                    "seed": 0,
                    "font": "built-in-3x5",
                    "cell_aspect": 0.5,
                }
            )
            + "\n",
        )
        self.store.add("a.gs")
        self.store.add("profile.json")
        oid = self.store.commit_index("with profile", timestamp=TIMESTAMP)
        commit = self.store.read_commit(oid)
        profile_entries = [
            entry for entry in self.store.read_tree(commit.tree)
            if entry.name == "profile.json"
        ]
        self.assertEqual(len(profile_entries), 1)
        self.assertEqual(profile_entries[0].object, commit.profile_sha256)
        self.assertEqual(self.store.verify(), ())
        self.assertEqual(self.store.status(), "nothing to commit, working tree clean")

    def test_plumbing_objects_trees_and_commits(self):
        blob = self.store.put("blob", canonical_bytes({"hello": "world"}))
        self.assertEqual(self.store.get(blob).payload, canonical_bytes({"hello": "world"}))
        tree = self.store.tree([("blob", "data.json", blob)])
        self.assertEqual(self.store.read_tree(tree)[0].name, "data.json")
        self.assertEqual(self.store.resolve_tree(tree), tree)
        commit = self.store.commit(
            tree=tree,
            parents=(),
            message="plumbing",
            author="Test <test@example.com>",
            timestamp=TIMESTAMP,
            source_path="",
            source_sha256="",
            source_blob=blob,
            parameters={},
            profile_sha256=blob,
            calibration_sha256=CALIBRATION_NONE,
            output_sha256=blob,
        )
        self.assertEqual(self.store.read_commit(commit).tree, tree)
        self.assertEqual(self.store.resolve_tree(commit), tree)

    def test_unknown_commit_fails(self):
        with self.assertRaises(StoreError):
            self.store.verify("0" * 64)


class CliStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_cwd = os.getcwd()
        os.chdir(self.temp.name)
        (Path(self.temp.name) / "a.gs").write_text(SCRIPT, encoding="utf-8")

    def tearDown(self):
        os.chdir(self.old_cwd)
        self.temp.cleanup()

    def run_cli(self, *argv):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_cli_provenance_workflow(self):
        code, out, err = self.run_cli("init")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("add", "a.gs")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("commit", "-m", "first")
        self.assertEqual(code, 0, err)
        oid = out.strip()
        self.assertEqual(len(oid), 64)

        code, out, err = self.run_cli("verify")
        self.assertEqual(code, 0, err)
        self.assertIn(f"ok commit {oid}", out)

        code, out, err = self.run_cli("log")
        self.assertEqual(code, 0, err)
        self.assertIn("first", out)

        code, out, err = self.run_cli("commit-render")
        self.assertEqual(code, 0, err)
        self.assertIn("#", out)

        code, out, err = self.run_cli("status")
        self.assertEqual(code, 0, err)
        self.assertIn("clean", out)

        code, out, err = self.run_cli("branch", "feature")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("checkout", "feature")
        self.assertEqual(code, 0, err)
        (Path(self.temp.name) / "a.gs").write_text(SCRIPT_2, encoding="utf-8")
        code, out, err = self.run_cli("add", "a.gs")
        self.assertEqual(code, 0, err)
        code, out, err = self.run_cli("commit", "-m", "second")
        self.assertEqual(code, 0, err)
        second = out.strip()
        self.assertNotEqual(second, oid)

        code, out, err = self.run_cli("checkout", "main")
        self.assertEqual(code, 0, err)
        self.assertIn("6 3", (Path(self.temp.name) / "a.gs").read_text(encoding="utf-8"))
        code, out, err = self.run_cli("verify")
        self.assertEqual(code, 0, err)

    def test_cli_detects_corruption(self):
        self.run_cli("init")
        self.run_cli("add", "a.gs")
        code, out, _ = self.run_cli("commit", "-m", "first")
        oid = out.strip()
        store = Store(Path(self.temp.name) / ".glyph")
        commit = store.read_commit(oid)
        store._path(commit.output_sha256).unlink()
        code, _, err = self.run_cli("verify")
        self.assertEqual(code, 1)
        self.assertIn("missing object", err)


if __name__ == "__main__":
    unittest.main()
