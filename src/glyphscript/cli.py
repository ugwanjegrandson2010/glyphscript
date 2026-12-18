"""Command-line interface for GlyphScript M0 foundations."""

from __future__ import annotations

import argparse
import json
import sys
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
