"""Command-line interface for GlyphScript M0 foundations."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from .artifact import load_json, sha256_file
from .canonical import canonical_json, sha256_canonical
from .engine import evaluate
from .model import Art, Manifest, Profile
from .parser import parse_file
from .render import render_ascii, render as render_art
from .script import (
    artwork,
    parse_script_file,
    render_script,
)
from .store import Store, StoreError


def _validate_art(args: argparse.Namespace) -> int:
    art = Art.from_dict(load_json(args.file))
    digest = sha256_canonical(art.to_dict())
    print(f"ok art {art.width}x{art.height} hash={digest}")
    return 0


def _validate_profile(args: argparse.Namespace) -> int:
    profile = Profile.from_dict(load_json(args.file))
    digest = sha256_canonical(profile.to_dict())
    print(f"ok profile mode={profile.mode} hash={digest}")
    return 0


def _validate_manifest(args: argparse.Namespace) -> int:
    manifest = Manifest.from_dict(load_json(args.file))
    digest = sha256_canonical(manifest.to_dict())
    print(f"ok manifest source={manifest.source_path} hash={digest}")
    return 0


def _canonical(args: argparse.Namespace) -> int:
    print(canonical_json(load_json(args.file)))
    return 0


def _hash_file(args: argparse.Namespace) -> int:
    print(sha256_file(args.file))
    return 0


def _hash_canonical(args: argparse.Namespace) -> int:
    print(sha256_canonical(load_json(args.file)))
    return 0


def _demo() -> int:
    from .model import Cell

    art = Art.empty(6, 3, " ")
    art = art.put(1, 1, Cell("#"))
    art = art.put(2, 1, Cell("@"))
    art = art.put(3, 1, Cell("#"))
    print(canonical_json(art.to_dict()))
    return 0


def _run(args: argparse.Namespace) -> int:
    program = parse_file(args.file)
    art = evaluate(program)
    print(render_ascii(art))
    return 0


def _eval(args: argparse.Namespace) -> int:
    program = parse_file(args.file)
    art = evaluate(program)
    print(canonical_json(art.to_dict()))
    return 0


def _render_scene(args: argparse.Namespace) -> int:
    program = parse_file(args.file)
    art = evaluate(program)
    profile = Profile.from_dict(load_json(args.profile)) if args.profile else Profile()
    print(render_art(art, profile, args.ambiguous_width))
    return 0


def _render_art(args: argparse.Namespace) -> int:
    art = Art.from_dict(load_json(args.file))
    profile = Profile.from_dict(load_json(args.profile)) if args.profile else Profile()
    print(render_art(art, profile, args.ambiguous_width))
    return 0


def _script_run(args: argparse.Namespace) -> int:
    script = parse_script_file(args.file)
    profile = Profile.from_dict(load_json(args.profile)) if args.profile else None
    print(render_script(script, ambiguous_width=args.ambiguous_width, profile=profile))
    return 0


def _script_eval(args: argparse.Namespace) -> int:
    script = parse_script_file(args.file)
    art = artwork(script)
    print(canonical_json(art.to_dict()))
    return 0


def _store(args: argparse.Namespace) -> Store:
    store = Store(getattr(args, "root", None))
    store.ensure_initialized()
    return store


def _init(args: argparse.Namespace) -> int:
    root = (Path(args.path) / ".glyph") if args.path else (Path.cwd() / ".glyph")
    Store(root).init()
    print(f"initialized {root}")
    return 0


def _add(args: argparse.Namespace) -> int:
    store = _store(args)
    for path in args.files:
        entry = store.add(path)
        print(f"add {entry.path}")
    return 0


def _commit(args: argparse.Namespace) -> int:
    store = _store(args)
    print(store.commit_index(args.message, author=args.author, timestamp=args.timestamp,
                            allow_empty=args.allow_empty))
    return 0


def _log(args: argparse.Namespace) -> int:
    store = _store(args)
    for oid, commit in store.log_entries(args.limit):
        print(f"{oid} {commit.timestamp}")
        print(f"    {commit.message}")
        if commit.parents:
            print(f"    parents: {' '.join(commit.parents)}")
    return 0


def _show(args: argparse.Namespace) -> int:
    store = _store(args)
    print(store.show(args.object or "HEAD"))
    return 0


def _status(args: argparse.Namespace) -> int:
    store = _store(args)
    print(store.status())
    return 0


def _diff(args: argparse.Namespace) -> int:
    store = _store(args)
    print(store.diff(target=args.object, cached=args.cached))
    return 0


def _verify(args: argparse.Namespace) -> int:
    store = _store(args)
    errors = store.verify(args.object)
    if errors:
        for error in errors:
            print(f"glyph: error: {error}", file=sys.stderr)
        return 1
    print(f"ok commit {args.object or store.head()}")
    return 0


def _commit_render(args: argparse.Namespace) -> int:
    store = _store(args)
    profile = Profile.from_dict(load_json(args.profile)) if args.profile else None
    print(store.render_commit(args.object, profile))
    return 0


def _checkout(args: argparse.Namespace) -> int:
    store = _store(args)
    print(store.checkout(args.name))
    return 0


def _tag(args: argparse.Namespace) -> int:
    store = _store(args)
    print(store.tag(args.name, args.object))
    return 0


def _branch(args: argparse.Namespace) -> int:
    store = _store(args)
    print(store.branch(args.name, args.object))
    return 0


def _object_put(args: argparse.Namespace) -> int:
    store = _store(args)
    print(store.put("blob", Path(args.file).read_bytes()))
    return 0


def _object_get(args: argparse.Namespace) -> int:
    store = _store(args)
    print(store.get(args.object).payload.decode("utf-8", errors="replace"), end="")
    return 0


def _object_hash(args: argparse.Namespace) -> int:
    store = _store(args)
    print(store.hash_file(args.file))
    return 0


def _ls_tree(args: argparse.Namespace) -> int:
    store = _store(args)
    tree = store.resolve_tree(args.tree)
    for entry in store.read_tree(tree):
        print(f"{entry.mode} {entry.object} {entry.name}")
    return 0


def _rev_parse(args: argparse.Namespace) -> int:
    store = _store(args)
    resolved = store.resolve_ref(args.ref) or (args.ref if store.exists(args.ref) else None)
    if not resolved:
        raise StoreError(f"unknown ref or object: {args.ref}")
    print(resolved)
    return 0


def _mktree(args: argparse.Namespace) -> int:
    store = _store(args)
    value = load_json(args.file)
    items = value.get("entries", value) if isinstance(value, dict) else value
    entries = []
    for item in items:
        entries.append((str(item["mode"]), str(item["name"]), str(item["object"])))
    print(store.tree(entries))
    return 0


def _commit_tree(args: argparse.Namespace) -> int:
    from datetime import datetime, timezone

    store = _store(args)
    timestamp = args.timestamp or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    print(
        store.commit(
            tree=args.tree,
            parents=tuple(args.parents),
            message=args.message,
            author=args.author,
            timestamp=timestamp,
            source_path=args.source or "",
            source_sha256=args.source_sha or "",
            source_blob=args.source_blob or "",
            parameters={},
            profile_sha256=args.profile or "",
            calibration_sha256=args.calibration or "",
            output_sha256=args.output or "",
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="glyph", description="GlyphScript foundations")
    sub = parser.add_subparsers(dest="command", required=True)

    validate_art = sub.add_parser("validate-art", help="validate an art JSON document")
    validate_art.add_argument("file")
    validate_art.set_defaults(func=_validate_art)

    validate_profile = sub.add_parser("validate-profile", help="validate a profile JSON document")
    validate_profile.add_argument("file")
    validate_profile.set_defaults(func=_validate_profile)

    validate_manifest = sub.add_parser("validate-manifest", help="validate a manifest JSON document")
    validate_manifest.add_argument("file")
    validate_manifest.set_defaults(func=_validate_manifest)

    canonical = sub.add_parser("canonical", help="print canonical JSON for a JSON file")
    canonical.add_argument("file")
    canonical.set_defaults(func=_canonical)

    hash_file = sub.add_parser("hash-file", help="hash raw file bytes")
    hash_file.add_argument("file")
    hash_file.set_defaults(func=_hash_file)

    hash_canonical = sub.add_parser("hash-canonical", help="hash the canonical form of a JSON file")
    hash_canonical.add_argument("file")
    hash_canonical.set_defaults(func=_hash_canonical)

    demo = sub.add_parser("demo", help="print a small canonical art document")
    demo.set_defaults(func=lambda args: _demo())

    run = sub.add_parser("run", help="parse, evaluate, and print a scene")
    run.add_argument("file")
    run.set_defaults(func=_run)

    eval_parser = sub.add_parser("eval", help="parse, evaluate, and print canonical art JSON")
    eval_parser.add_argument("file")
    eval_parser.set_defaults(func=_eval)

    render_parser = sub.add_parser("render", help="render a scene with an optional profile")
    render_parser.add_argument("file")
    render_parser.add_argument("--profile", help="JSON rendering profile")
    render_parser.add_argument("--ambiguous-width", type=int, default=1)
    render_parser.set_defaults(func=_render_scene)

    render_art_parser = sub.add_parser("render-art", help="render an art JSON document with a profile")
    render_art_parser.add_argument("file")
    render_art_parser.add_argument("--profile", help="JSON rendering profile")
    render_art_parser.add_argument("--ambiguous-width", type=int, default=1)
    render_art_parser.set_defaults(func=_render_art)

    script_run = sub.add_parser("script", help="parse, evaluate, and render a script")
    script_run.add_argument("file")
    script_run.add_argument("--profile", help="JSON rendering profile")
    script_run.add_argument("--ambiguous-width", type=int, default=1)
    script_run.set_defaults(func=_script_run)

    script_eval = sub.add_parser("script-eval", help="evaluate a script and print canonical art JSON")
    script_eval.add_argument("file")
    script_eval.set_defaults(func=_script_eval)

    init_parser = sub.add_parser("init", help="create a glyph object store")
    init_parser.add_argument("path", nargs="?", help="directory to initialize (default: .)")
    init_parser.set_defaults(func=_init)

    add_parser = sub.add_parser("add", help="stage files into the index")
    add_parser.add_argument("files", nargs="+")
    add_parser.set_defaults(func=_add)

    commit_parser = sub.add_parser("commit", help="write objects, tree, commit, and move HEAD")
    commit_parser.add_argument("-m", "--message", required=True)
    commit_parser.add_argument("--author", default="GlyphScript <glyphscript@localhost>")
    commit_parser.add_argument("--timestamp")
    commit_parser.add_argument("--allow-empty", action="store_true")
    commit_parser.set_defaults(func=_commit)

    log_parser = sub.add_parser("log", help="show commit history")
    log_parser.add_argument("--limit", type=int, default=20)
    log_parser.set_defaults(func=_log)

    show_parser = sub.add_parser("show", help="show a commit, tree, or blob")
    show_parser.add_argument("object", nargs="?", default="HEAD")
    show_parser.set_defaults(func=_show)

    status_parser = sub.add_parser("status", help="show index and worktree status")
    status_parser.set_defaults(func=_status)

    diff_parser = sub.add_parser("diff", help="diff the worktree or index against a commit")
    diff_parser.add_argument("object", nargs="?")
    diff_parser.add_argument("--cached", action="store_true")
    diff_parser.set_defaults(func=_diff)

    verify_parser = sub.add_parser("verify", help="verify a commit and rebuild its art")
    verify_parser.add_argument("object", nargs="?")
    verify_parser.set_defaults(func=_verify)

    commit_render = sub.add_parser("commit-render", help="render a committed snapshot")
    commit_render.add_argument("object", nargs="?", default="HEAD")
    commit_render.add_argument("--profile")
    commit_render.set_defaults(func=_commit_render)

    checkout_parser = sub.add_parser("checkout", help="restore a branch into the worktree")
    checkout_parser.add_argument("name")
    checkout_parser.set_defaults(func=_checkout)

    tag_parser = sub.add_parser("tag", help="create a tag ref")
    tag_parser.add_argument("name")
    tag_parser.add_argument("object", nargs="?")
    tag_parser.set_defaults(func=_tag)

    branch_parser = sub.add_parser("branch", help="create a branch ref")
    branch_parser.add_argument("name")
    branch_parser.add_argument("object", nargs="?")
    branch_parser.set_defaults(func=_branch)

    object_parser = sub.add_parser("object", help="plumbing object commands")
    object_sub = object_parser.add_subparsers(dest="object_command", required=True)
    object_put = object_sub.add_parser("put", help="store a blob and print its id")
    object_put.add_argument("file")
    object_put.set_defaults(func=_object_put)
    object_get = object_sub.add_parser("get", help="print an object payload")
    object_get.add_argument("object")
    object_get.set_defaults(func=_object_get)
    object_hash = object_sub.add_parser("hash", help="hash a file's raw bytes")
    object_hash.add_argument("file")
    object_hash.set_defaults(func=_object_hash)

    ls_tree = sub.add_parser("ls-tree", help="list tree entries")
    ls_tree.add_argument("tree")
    ls_tree.set_defaults(func=_ls_tree)

    rev_parse = sub.add_parser("rev-parse", help="resolve a ref or object")
    rev_parse.add_argument("ref")
    rev_parse.set_defaults(func=_rev_parse)

    mktree = sub.add_parser("mktree", help="build a tree from a JSON file")
    mktree.add_argument("file")
    mktree.set_defaults(func=_mktree)

    commit_tree = sub.add_parser("commit-tree", help="create a commit from a tree")
    commit_tree.add_argument("tree")
    commit_tree.add_argument("parents", nargs="*")
    commit_tree.add_argument("-m", "--message", required=True)
    commit_tree.add_argument("--author", default="GlyphScript <glyphscript@localhost>")
    commit_tree.add_argument("--timestamp")
    commit_tree.add_argument("--source")
    commit_tree.add_argument("--source-sha")
    commit_tree.add_argument("--source-blob")
    commit_tree.add_argument("--profile")
    commit_tree.add_argument("--calibration")
    commit_tree.add_argument("--output")
    commit_tree.set_defaults(func=_commit_tree)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, KeyError, OSError) as exc:
        print(f"glyph: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
