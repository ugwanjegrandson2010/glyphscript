import hashlib
import tempfile
import unittest
from pathlib import Path

from glyphscript.artifact import load_json, sha256_file, write_json_canonical
from glyphscript.canonical import canonical_json


class ArtifactTests(unittest.TestCase):
    def test_write_and_load_canonical(self):
        value = {"b": [1, 2], "a": {"y": True, "x": None}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "value.json"
            write_json_canonical(path, value)
            self.assertEqual(path.read_text(encoding="utf-8"), canonical_json(value) + "\n")
            self.assertEqual(load_json(path), value)

    def test_sha256_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.txt"
            path.write_bytes(b"hello")
            self.assertEqual(sha256_file(path), hashlib.sha256(b"hello").hexdigest())


if __name__ == "__main__":
    unittest.main()
