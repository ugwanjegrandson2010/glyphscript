"""Content-addressed object store and commit history for GlyphScript.

The store follows the Git-inspired design in docs/PROVENANCE_SPEC.md: immutable
blobs, trees, commits, refs, and a staging index. Object IDs are SHA-256 hashes
of canonical payloads. A commit stores the source, profile, evaluated art, and a
manifest, so a committed snapshot can be rebuilt and verified without the
working tree.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

from .canonical import canonical_bytes, canonical_json, sha256_hex, sha256_canonical
from .model import Art, Manifest, Profile
from .script import ScriptError, artwork, parse_script
from .render import render

OBJECT_FORMAT = "glyph-object-v1"
INDEX_FORMAT = "glyph-index"
CONFIG_FORMAT = "glyph-config"
TREE_FORMAT = "glyph-tree"
COMMIT_FORMAT = "glyph-commit"
SOURCE_FORMAT = "glyph-source"
FILE_FORMAT = "glyph-file"

CALIBRATION_DICT = {
    "format": "glyph-calibration",
    "version": 1,
    "font": "built-in-3x5",
    "method": "none",
    "glyphs": [],
}
CALIBRATION_NONE = sha256_canonical(CALIBRATION_DICT)
DEFAULT_TOOL_VERSION = "0.1.0"


class StoreError(ValueError):
    """Raised when a store operation is invalid or a snapshot is corrupt."""


@dataclass(frozen=True)
class IndexEntry:
    path: str
    blob: str
    sha256: str


@dataclass(frozen=True)
class TreeEntry:
    mode: str
    name: str
    object: str


@dataclass(frozen=True)
class Commit:
    tree: str
    parents: tuple[str, ...]
    message: str
    author: str
    timestamp: str
    source_path: str
    source_sha256: str
    source_blob: str
    parameters: dict[str, Any]
    profile_sha256: str
    calibration_sha256: str
    output_sha256: str
    tool_name: str = "glyphscript"
    tool_version: str = DEFAULT_TOOL_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": COMMIT_FORMAT,
            "version": 1,
            "tree": self.tree,
            "parents": list(self.parents),
            "message": self.message,
            "author": self.author,
            "timestamp": self.timestamp,
            "source": {
                "path": self.source_path,
                "sha256": self.source_sha256,
                "blob": self.source_blob,
            },
            "parameters": self.parameters,
            "profile_sha256": self.profile_sha256,
            "calibration_sha256": self.calibration_sha256,
            "output_sha256": self.output_sha256,
            "tool": {"name": self.tool_name, "version": self.tool_version},
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Commit":
        if value.get("format") != COMMIT_FORMAT or value.get("version") != 1:
            raise StoreError("commit must be a glyph-commit version 1 object")
        tree = value.get("tree")
        parents = value.get("parents")
        source = value.get("source")
        if not isinstance(tree, str) or not isinstance(parents, list):
            raise StoreError("commit is missing tree or parents")
        if not isinstance(source, dict):
            raise StoreError("commit is missing source metadata")
        parameters = value.get("parameters")
        if not isinstance(parameters, dict):
            raise StoreError("commit parameters must be an object")
        tool = value.get("tool")
        return cls(
            tree=tree,
            parents=tuple(str(parent) for parent in parents),
            message=str(value.get("message", "")),
            author=str(value.get("author", "")),
            timestamp=str(value.get("timestamp", "")),
            source_path=str(source.get("path", "")),
            source_sha256=str(source.get("sha256", "")),
            source_blob=str(source.get("blob", "")),
            parameters=parameters,
            profile_sha256=str(value.get("profile_sha256", "")),
            calibration_sha256=str(value.get("calibration_sha256", "")),
            output_sha256=str(value.get("output_sha256", "")),
            tool_name=str(tool.get("name", "glyphscript")) if isinstance(tool, dict) else "glyphscript",
            tool_version=str(tool.get("version", DEFAULT_TOOL_VERSION)) if isinstance(tool, dict) else DEFAULT_TOOL_VERSION,
        )


@dataclass(frozen=True)
class _Object:
    type: str
    payload: bytes


def _header(type_: str, payload: bytes) -> bytes:
    return f"{OBJECT_FORMAT}\n{type_}\n{len(payload)}\n".encode("utf-8") + payload


def _parse_header(data: bytes) -> tuple[str, int, bytes]:
    lines = data.split(b"\n", 3)
    if len(lines) != 4 or lines[0] != OBJECT_FORMAT.encode():
        raise StoreError("object header is malformed")
    type_, length, payload = lines[1].decode("ascii"), int(lines[2]), lines[3]
    if len(payload) != length:
        raise StoreError("object payload length does not match header")
    return type_, length, payload


class Store:
    """A per-worktree object database with refs and a staging index."""

    def __init__(self, root: str | Path | None = None):
        self.root = Path(root) if root is not None else Path.cwd() / ".glyph"
        self.objects = self.root / "objects"
        self.refs = self.root / "refs"
        self.index_path = self.root / "index"
        self.head_path = self.root / "HEAD"
        self.log_path = self.root / "logs" / "HEAD"

    # -- setup -------------------------------------------------------------

    def init(self) -> None:
        self.objects.mkdir(parents=True, exist_ok=True)
        (self.refs / "heads").mkdir(parents=True, exist_ok=True)
        (self.refs / "tags").mkdir(parents=True, exist_ok=True)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        if not (self.root / "config").exists():
            self.root.joinpath("config").write_text(
                canonical_json(
                    {"format": CONFIG_FORMAT, "version": 1, "default_branch": "main"}
                )
                + "\n",
                encoding="utf-8",
            )
        if not self.head_path.exists():
            self.head_path.write_text("ref: refs/heads/main\n", encoding="utf-8")
        if not self.index_path.exists():
            self.write_index([])
        if not self.log_path.exists():
            self.log_path.write_text("", encoding="utf-8")

    def ensure_initialized(self) -> None:
        if not self.root.exists() or not self.head_path.exists():
            raise StoreError(f"not a glyphstore: {self.root} (run 'glyph init')")

    # -- objects ------------------------------------------------------------

    def _path(self, oid: str) -> Path:
        if len(oid) != 64:
            raise StoreError(f"invalid object id: {oid!r}")
        return self.objects / oid[:2] / oid[2:]

    def exists(self, oid: str) -> bool:
        return self._path(oid).is_file()

    def put(self, type_: str, payload: bytes) -> str:
        if type_ not in ("blob", "tree", "commit"):
            raise StoreError(f"unsupported object type: {type_}")
        oid = sha256_hex(payload)
        path = self._path(oid)
        if path.exists():
            return oid
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(_header(type_, payload))
        os.replace(temporary, path)
        return oid

    def put_json(self, type_: str, value: Any) -> str:
        return self.put(type_, canonical_bytes(value))

    def get(self, oid: str) -> _Object:
        path = self._path(oid)
        if not path.is_file():
            raise StoreError(f"missing object: {oid}")
        data = path.read_bytes()
        type_, length, payload = _parse_header(data)
        if sha256_hex(payload) != oid:
            raise StoreError(f"object hash mismatch: {oid}")
        return _Object(type=type_, payload=payload)

    def get_json(self, oid: str) -> Any:
        obj = self.get(oid)
        if obj.type != "blob":
            raise StoreError(f"object {oid} is a {obj.type}, not a blob")
        return self._decode(obj.payload)

    def get_object_json(self, oid: str) -> Any:
        obj = self.get(oid)
        return self._decode(obj.payload)

    @staticmethod
    def _decode(payload: bytes) -> Any:
        try:
            return json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise StoreError(f"object is not valid JSON: {exc}") from exc

    def hash_file(self, path: str | Path) -> str:
        return sha256_hex(Path(path).read_bytes())

    # -- trees --------------------------------------------------------------

    def tree(self, entries: Iterable[tuple[str, str, str]]) -> str:
        normalized = sorted(entries, key=lambda entry: entry[1])
        payload = {
            "format": TREE_FORMAT,
            "version": 1,
            "entries": [
                {"mode": mode, "name": name, "object": oid}
                for mode, name, oid in normalized
            ],
        }
        return self.put_json("tree", payload)

    def read_tree(self, oid: str) -> tuple[TreeEntry, ...]:
        value = self.get_object_json(oid)
        if not isinstance(value, dict) or value.get("format") != TREE_FORMAT:
            raise StoreError(f"object {oid} is not a tree")
        entries: list[TreeEntry] = []
        for item in value.get("entries", []):
            if not isinstance(item, dict):
                raise StoreError("tree entry must be an object")
            entries.append(
                TreeEntry(
                    mode=str(item.get("mode", "")),
                    name=str(item.get("name", "")),
                    object=str(item.get("object", "")),
                )
            )
        return tuple(entries)

    # -- commits -------------------------------------------------------------

    def commit(
        self,
        tree: str,
        parents: Sequence[str],
        message: str,
        author: str,
        timestamp: str,
        source_path: str,
        source_sha256: str,
        source_blob: str,
        parameters: dict[str, Any],
        profile_sha256: str,
        calibration_sha256: str,
        output_sha256: str,
        tool_name: str = "glyphscript",
        tool_version: str = DEFAULT_TOOL_VERSION,
    ) -> str:
        value = {
            "format": COMMIT_FORMAT,
            "version": 1,
            "tree": tree,
            "parents": list(parents),
            "message": message,
            "author": author,
            "timestamp": timestamp,
            "source": {
                "path": source_path,
                "sha256": source_sha256,
                "blob": source_blob,
            },
            "parameters": parameters,
            "profile_sha256": profile_sha256,
            "calibration_sha256": calibration_sha256,
            "output_sha256": output_sha256,
            "tool": {"name": tool_name, "version": tool_version},
        }
        return self.put_json("commit", value)

    def read_commit(self, oid: str) -> Commit:
        value = self.get_object_json(oid)
        if not isinstance(value, dict) or value.get("format") != COMMIT_FORMAT:
            raise StoreError(f"object {oid} is not a commit")
        return Commit.from_dict(value)

    # -- refs -----------------------------------------------------------------

    def head(self) -> str | None:
        self.ensure_initialized()
        text = self.head_path.read_text(encoding="utf-8").strip()
        if not text:
            return None
        if text.startswith("ref:"):
            return self.resolve_ref(text.split(":", 1)[1].strip())
        return text

    def resolve_ref(self, ref: str) -> str | None:
        if ref == "HEAD":
            return self.head()
        candidates = [ref] if ref.startswith("refs/") else [
            f"refs/heads/{ref}",
            f"refs/tags/{ref}",
        ]
        for candidate in candidates:
            path = self.root / candidate
            if path.is_file():
                value = path.read_text(encoding="utf-8").strip()
                if value:
                    return value
        return None

    def resolve_commit(self, oid: str | None) -> str | None:
        if oid and len(oid) == 64 and self.exists(oid):
            return oid
        resolved = self.resolve_ref(oid or "HEAD")
        if resolved:
            return resolved
        return oid if oid and len(oid) == 64 and self.exists(oid) else None

    def update_ref(self, ref: str, oid: str) -> None:
        if not ref.startswith("refs/heads/") and not ref.startswith("refs/tags/"):
            raise StoreError(f"refusing to update non-branch ref: {ref}")
        path = self.root / ref
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(oid + "\n", encoding="utf-8")

    def append_log(self, old: str | None, new: str | None, message: str) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(f"{old or '0' * 40} {new or '0' * 40} {message}\n")

    # -- index ------------------------------------------------------------------

    def read_index(self) -> tuple[IndexEntry, ...]:
        self.ensure_initialized()
        value = json.loads(self.index_path.read_text(encoding="utf-8"))
        if not isinstance(value, dict) or value.get("format") != INDEX_FORMAT:
            raise StoreError("index is malformed")
        entries = []
        for item in value.get("entries", []):
            entries.append(
                IndexEntry(
                    path=str(item["path"]),
                    blob=str(item["blob"]),
                    sha256=str(item["sha256"]),
                )
            )
        return tuple(entries)

    def write_index(self, entries: Iterable[IndexEntry]) -> None:
        payload = {
            "format": INDEX_FORMAT,
            "version": 1,
            "entries": [
                {"path": entry.path, "blob": entry.blob, "sha256": entry.sha256}
                for entry in sorted(entries, key=lambda entry: entry.path)
            ],
        }
        self.index_path.write_text(canonical_json(payload) + "\n", encoding="utf-8")

    def add(self, path: str | Path, base: str | Path | None = None) -> IndexEntry:
        self.ensure_initialized()
        target = Path(path)
        if not target.is_absolute():
            root = Path(base) if base is not None else self.root.parent
            target = (root / target).resolve()
        if not target.is_file():
            raise StoreError(f"not a file: {target}")
        try:
            relative = target.relative_to(self.root.parent).as_posix()
        except ValueError as exc:
            raise StoreError(f"file is outside the worktree: {target}") from exc
        text = target.read_text(encoding="utf-8")
        if relative.endswith(".json"):
            try:
                blob = self.profile_blob(Profile.from_dict(json.loads(text)))
            except (ValueError, json.JSONDecodeError):
                blob_payload = {
                    "format": FILE_FORMAT,
                    "version": 1,
                    "path": relative,
                    "text": text,
                }
                blob = self.put_json("blob", blob_payload)
        elif relative.endswith(".gs"):
            blob_payload = {
                "format": SOURCE_FORMAT,
                "version": 1,
                "path": relative,
                "text": text,
            }
            blob = self.put_json("blob", blob_payload)
        else:
            blob_payload = {
                "format": FILE_FORMAT,
                "version": 1,
                "path": relative,
                "text": text,
            }
            blob = self.put_json("blob", blob_payload)
        entry = IndexEntry(path=relative, blob=blob, sha256=sha256_hex(target.read_bytes()))
        entries = [item for item in self.read_index() if item.path != relative]
        entries.append(entry)
        self.write_index(entries)
        return entry

    # -- blobs for domain values ------------------------------------------------

    def source_blob(self, path: str, text: str) -> str:
        return self.put_json(
            "blob",
            {"format": SOURCE_FORMAT, "version": 1, "path": path, "text": text},
        )

    def read_source(self, oid: str) -> tuple[str, str]:
        value = self.get_json(oid)
        if not isinstance(value, dict) or value.get("format") != SOURCE_FORMAT:
            raise StoreError(f"object {oid} is not a source blob")
        return str(value.get("path", "")), str(value.get("text", ""))

    def profile_blob(self, profile: Profile) -> str:
        return self.put_json("blob", profile.to_dict())

    def read_profile(self, oid: str) -> Profile:
        value = self.get_json(oid)
        if not isinstance(value, dict) or value.get("format") != "glyph-profile":
            raise StoreError(f"object {oid} is not a profile")
        return Profile.from_dict(value)

    def art_blob(self, art: Art) -> str:
        return self.put_json("blob", art.to_dict())

    def read_art(self, oid: str) -> Art:
        value = self.get_json(oid)
        if not isinstance(value, dict) or value.get("format") != "glyph-art":
            raise StoreError(f"object {oid} is not an art document")
        return Art.from_dict(value)

    # -- history ----------------------------------------------------------------

    def log_entries(self, limit: int = 20) -> tuple[tuple[str, Commit], ...]:
        self.ensure_initialized()
        commits: list[tuple[str, Commit]] = []
        seen: set[str] = set()
        current = self.head()
        while current and len(commits) < limit and current not in seen:
            seen.add(current)
            commit = self.read_commit(current)
            commits.append((current, commit))
            current = commit.parents[0] if commit.parents else None
        return tuple(commits)

    def log(self, limit: int = 20) -> tuple[Commit, ...]:
        return tuple(commit for _, commit in self.log_entries(limit))

    def resolve_tree(self, oid: str) -> str:
        resolved = self.resolve_commit(oid)
        if not resolved:
            raise StoreError(f"unknown ref or object: {oid}")
        if not self.exists(resolved):
            raise StoreError(f"missing object: {resolved}")
        obj = self.get(resolved)
        if obj.type == "commit":
            return self.read_commit(resolved).tree
        if obj.type == "tree":
            return resolved
        raise StoreError(f"object {resolved} is not a tree or commit")

    def show(self, oid: str) -> str:
        self.ensure_initialized()
        resolved = self.resolve_commit(oid)
        if not resolved:
            raise StoreError(f"unknown object or ref: {oid}")
        oid = resolved
        if self.exists(oid):
            obj = self.get(oid)
            if obj.type == "commit":
                commit = self.read_commit(oid)
                lines = [
                    f"commit {oid}",
                    f"tree: {commit.tree}",
                    f"parents: {' '.join(commit.parents) or '(none)'}",
                    f"author: {commit.author}",
                    f"date: {commit.timestamp}",
                    "",
                    commit.message,
                    "",
                    f"source: {commit.source_path} ({commit.source_sha256})",
                    f"profile: {commit.profile_sha256}",
                    f"output: {commit.output_sha256}",
                    "",
                    "tree:",
                ]
                for entry in self.read_tree(commit.tree):
                    lines.append(f"  {entry.mode} {entry.object} {entry.name}")
                return "\n".join(lines)
            if obj.type == "tree":
                lines = [f"tree {oid}"]
                for entry in self.read_tree(oid):
                    lines.append(f"  {entry.mode} {entry.object} {entry.name}")
                return "\n".join(lines)
            return obj.payload.decode("utf-8", errors="replace")
        resolved = self.resolve_ref(oid)
        if resolved:
            return self.show(resolved)
        raise StoreError(f"unknown object or ref: {oid}")

    def status(self) -> str:
        self.ensure_initialized()
        head = self.head()
        head_entries: dict[str, str] = {}
        if head:
            for entry in self.read_tree(self.read_commit(head).tree):
                head_entries[entry.name] = entry.object
        index = {entry.path: entry.blob for entry in self.read_index()}
        lines: list[str] = []
        synthetic = {"art.json", "manifest.json"}
        for path in sorted(set(head_entries) | set(index)):
            if path not in index:
                if path in synthetic and not (self.root.parent / path).exists():
                    continue
                lines.append(f"deleted:    {path}")
            elif path not in head_entries:
                lines.append(f"new file:   {path}")
            elif head_entries[path] != index[path]:
                lines.append(f"modified:   {path}")
        for entry in self.read_index():
            path = self.root.parent / entry.path
            if not path.exists():
                lines.append(f"deleted (worktree): {entry.path}")
            elif self.hash_file(path) != entry.sha256:
                lines.append(f"modified (worktree): {entry.path}")
        worktree = self.root.parent
        for path in sorted(worktree.rglob("*.gs")):
            if self.root in path.parents or self.root == path:
                continue
            relative = path.relative_to(worktree).as_posix()
            if relative not in index and relative not in head_entries:
                lines.append(f"untracked:  {relative}")
        return "\n".join(lines) if lines else "nothing to commit, working tree clean"

    # -- committing -------------------------------------------------------------

    def _find_profile(self, entries: Iterable[IndexEntry]) -> tuple[Profile, str]:
        for entry in entries:
            if entry.path.endswith(".json"):
                value = self.get_json(entry.blob)
                if isinstance(value, dict) and value.get("format") == FILE_FORMAT:
                    try:
                        value = json.loads(str(value.get("text", "")))
                    except (TypeError, json.JSONDecodeError):
                        continue
                try:
                    profile = Profile.from_dict(value)
                except StoreError:
                    continue
                return profile, self.profile_blob(profile)
        return Profile(), self.profile_blob(Profile())

    def commit_index(
        self,
        message: str,
        author: str = "GlyphScript <glyphscript@localhost>",
        timestamp: str | None = None,
        parameters: dict[str, Any] | None = None,
        allow_empty: bool = False,
    ) -> str:
        self.ensure_initialized()
        entries = self.read_index()
        if not entries:
            raise StoreError("nothing to commit")
        sources = [entry for entry in entries if entry.path.endswith(".gs")]
        if len(sources) != 1:
            raise StoreError("stage exactly one .gs source file before committing")
        source_entry = sources[0]
        path, text = self.read_source(source_entry.blob)
        if path != source_entry.path:
            raise StoreError("source blob path does not match index")
        try:
            program = parse_script(text)
            art = artwork(program)
        except ScriptError as exc:
            raise StoreError(f"cannot commit invalid script: {exc}") from exc

        profile, profile_oid = self._find_profile(entries)
        art_oid = self.art_blob(art)
        # Keep the calibration marker present so verify can check the graph.
        self.put_json("blob", CALIBRATION_DICT)
        manifest = Manifest(
            source_path=source_entry.path,
            source_sha256=source_entry.sha256,
            parameters=dict(parameters or {}),
            profile_sha256=profile_oid,
            calibration_sha256=CALIBRATION_NONE,
            output_sha256=art_oid,
        )
        manifest_blob = self.put_json("blob", manifest.to_dict())
        tree_entries = [("blob", entry.path, entry.blob) for entry in entries]
        tree_entries.append(("blob", "art.json", art_oid))
        tree_entries.append(("blob", "manifest.json", manifest_blob))
        tree_oid = self.tree(tree_entries)

        old_head = self.head()
        if not allow_empty and old_head and tree_oid == self.read_commit(old_head).tree:
            raise StoreError("nothing to commit")
        parents = (old_head,) if old_head else ()
        commit_oid = self.commit(
            tree=tree_oid,
            parents=parents,
            message=message,
            author=author,
            timestamp=timestamp or _now_iso(),
            source_path=source_entry.path,
            source_sha256=source_entry.sha256,
            source_blob=source_entry.blob,
            parameters=dict(parameters or {}),
            profile_sha256=profile_oid,
            calibration_sha256=CALIBRATION_NONE,
            output_sha256=art_oid,
        )
        branch = self._current_branch()
        if branch:
            self.update_ref(f"refs/heads/{branch}", commit_oid)
        else:
            self.head_path.write_text(commit_oid + "\n", encoding="utf-8")
        self.append_log(old_head, commit_oid, message)
        self.write_index(self._index_from_commit(commit_oid))
        return commit_oid

    def _current_branch(self) -> str | None:
        text = self.head_path.read_text(encoding="utf-8").strip()
        if text.startswith("ref: refs/heads/"):
            return text[len("ref: refs/heads/") :].strip()
        return None

    def _index_from_commit(self, commit_oid: str) -> tuple[IndexEntry, ...]:
        commit = self.read_commit(commit_oid)
        entries: list[IndexEntry] = []
        for entry in self.read_tree(commit.tree):
            if entry.name == "manifest.json":
                continue
            path = self.root.parent / entry.name
            if path.is_file():
                entries.append(
                    IndexEntry(
                        path=entry.name,
                        blob=entry.object,
                        sha256=self.hash_file(path),
                    )
                )
        return tuple(entries)

    # -- verification and rendering ---------------------------------------------

    def verify(self, oid: str | None = None) -> tuple[str, ...]:
        self.ensure_initialized()
        commit_oid = self.resolve_commit(oid or "HEAD")
        if not commit_oid:
            raise StoreError("no commit to verify")
        errors: list[str] = []
        commit = self.read_commit(commit_oid)
        for object_id in (commit.tree, commit.source_blob, commit.profile_sha256,
                         commit.calibration_sha256, commit.output_sha256, *commit.parents):
            if not self.exists(object_id):
                errors.append(f"missing object: {object_id}")
        if errors:
            return tuple(errors)
        try:
            for entry in self.read_tree(commit.tree):
                if not self.exists(entry.object):
                    errors.append(f"missing tree object: {entry.object}")
                    continue
                try:
                    self.get(entry.object)
                except StoreError as exc:
                    errors.append(str(exc))
            source_entries = [
                entry for entry in self.read_tree(commit.tree)
                if entry.name == commit.source_path
            ]
            if len(source_entries) != 1 or source_entries[0].object != commit.source_blob:
                errors.append("commit source blob does not match the tree")
        except StoreError as exc:
            errors.append(str(exc))
        if errors:
            return tuple(errors)
        try:
            _, text = self.read_source(commit.source_blob)
            profile = self.read_profile(commit.profile_sha256)
            art = artwork(parse_script(text))
            rebuilt = sha256_canonical(art.to_dict())
            if rebuilt != commit.output_sha256:
                errors.append(
                    f"rebuild hash mismatch: expected {commit.output_sha256}, got {rebuilt}"
                )
            manifest_value = self.get_json(_manifest_oid(self, commit))
            if manifest_value.get("output_sha256") != commit.output_sha256:
                errors.append("manifest output hash does not match commit")
            if manifest_value.get("profile_sha256") != commit.profile_sha256:
                errors.append("manifest profile hash does not match commit")
        except (StoreError, ValueError, KeyError) as exc:
            errors.append(str(exc))
        return tuple(errors)

    def render_commit(self, oid: str | None = None, profile: Profile | None = None) -> str:
        self.ensure_initialized()
        commit_oid = self.resolve_commit(oid or "HEAD")
        if not commit_oid:
            raise StoreError("no commit to render")
        commit = self.read_commit(commit_oid)
        _, text = self.read_source(commit.source_blob)
        profile = profile or self.read_profile(commit.profile_sha256)
        art = artwork(parse_script(text))
        return render(art, profile)

    def diff(self, target: str | None = None, cached: bool = False) -> str:
        import difflib

        self.ensure_initialized()
        base_oid = target or self.head()
        if not base_oid:
            raise StoreError("no base commit")
        base = self.read_commit(base_oid)
        _, base_text = self.read_source(base.source_blob)
        index_entries = {entry.path: entry for entry in self.read_index()}
        if cached:
            entries = [(entry.path, entry) for entry in index_entries.values()]
        else:
            entries = [(base.source_path, None)]
        sections: list[str] = []
        for path, entry in entries:
            if entry is None:
                worktree_path = self.root.parent / path
                if not worktree_path.exists():
                    sections.append(f"diff --git a/{path} b/{path}\n=== deleted ===")
                    continue
                new_text = worktree_path.read_text(encoding="utf-8")
            else:
                _, new_text = self.read_source(entry.blob)
            if new_text == base_text and path == base.source_path:
                continue
            sections.append(
                "".join(
                    difflib.unified_diff(
                        base_text.splitlines(keepends=True),
                        new_text.splitlines(keepends=True),
                        fromfile=f"a/{path}",
                        tofile=f"b/{path}",
                    )
                )
            )
        return "".join(sections) if sections else "no differences"

    # -- variants ----------------------------------------------------------------

    def checkout(self, name: str) -> str:
        self.ensure_initialized()
        branch = f"refs/heads/{name}"
        oid = self.resolve_ref(branch) or self.resolve_ref(name)
        if not oid:
            raise StoreError(f"unknown branch or ref: {name}")
        commit = self.read_commit(oid)
        for entry in self.read_tree(commit.tree):
            if entry.name in {"art.json", "manifest.json"}:
                continue
            obj = self.get(entry.object)
            if obj.type != "blob":
                continue
            value = json.loads(obj.payload.decode("utf-8"))
            if isinstance(value, dict) and "text" in value:
                text = str(value["text"])
            else:
                text = canonical_json(value) + "\n"
            (self.root.parent / entry.name).write_text(text, encoding="utf-8")
        if self.resolve_ref(branch):
            self.head_path.write_text(f"ref: {branch}\n", encoding="utf-8")
        else:
            self.head_path.write_text(oid + "\n", encoding="utf-8")
        self.write_index(self._index_from_commit(oid))
        return oid

    def tag(self, name: str, oid: str | None = None) -> str:
        self.ensure_initialized()
        resolved = self.resolve_ref(oid) if oid else self.head()
        if not resolved:
            raise StoreError("tag target not found")
        self.update_ref(f"refs/tags/{name}", resolved)
        return resolved

    def branch(self, name: str, oid: str | None = None) -> str:
        self.ensure_initialized()
        resolved = self.resolve_ref(oid) if oid else self.head()
        if not resolved:
            raise StoreError("branch target not found")
        self.update_ref(f"refs/heads/{name}", resolved)
        return resolved


def _now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _manifest_oid(store: Store, commit: Commit) -> str:
    """Return the manifest blob id from the commit tree."""
    for entry in store.read_tree(commit.tree):
        if entry.name == "manifest.json":
            return entry.object
    raise StoreError("commit tree has no manifest")
