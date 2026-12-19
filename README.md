# GlyphScript

Research design for a first-class domain-specific language for ASCII art.

This repository contains the design paper `glyphscript_research_paper.md`. It proposes a small domain-specific language in which ASCII art is a first-class value: a typed cell grid with scene/bitmap forms, composition operations, animation, rendering profiles, and Git-inspired provenance.

The paper is organized around three trees:

- **Language:** art as a typed value, composition algebra, syntax and semantics, animation, and rendering separation.
- **Provenance:** a Git-inspired object model for immutable, content-addressed art snapshots, with porcelain/plumbing tooling and creative-version-control caveats.
- **Craft:** terminal/Unicode/ANSI rendering, glyph-ink calibration, cell geometry, and terminal diff rendering as the quality and portability layer.

The paper also includes an evaluation plan covering formal property tests, benchmarks, and a usability study, with threats to validity.

## Status

This is a design research paper and evaluation agenda, not a completed empirical study or a production implementation. The design claims are proposals; the evaluation plan specifies how they would be tested. M0 foundations, the M1 language slice, the M2 craft slice, and the M3 provenance slice are implemented; the script surface is implemented and covered by tests. Prerequisite documents are in `docs/`.

## Verification

The paper's citation ledger contains 43 sources. Strict citation verification passes: all cited IDs resolve, and the generated Sources block matches the ledger.

The test suite passes: 136 tests (`make test`).

## Quick start

Run the M0 test suite:

```
make test
```

Validate a fixture:

```
PYTHONPATH=src python3 -m glyphscript validate-art tests/fixtures/art_basic.json
PYTHONPATH=src python3 -m glyphscript validate-profile tests/fixtures/profile_ascii.json
PYTHONPATH=src python3 -m glyphscript validate-manifest tests/fixtures/manifest_min.json
PYTHONPATH=src python3 -m glyphscript script examples/basic.gs
PYTHONPATH=src python3 -m glyphscript script examples/basic.gs --profile tests/fixtures/profile_ansi16.json
PYTHONPATH=src python3 -m glyphscript script examples/demo.gs
```

`glyph run` and `glyph render` parse the older M1 scene-document dialect
(`canvas 24x8`, `layer rect x=.. y=.. ...`); `.gs` examples use the script
language (`glyph script`), which is the surface described below.


## Scripts: one file, no intermediate language

A `.gs` file is a program. The simple form is one scene with positional shapes:

    // demo.gs
    canvas 48 24
    background " "
    rect 0 0 48 1 "*"
    circle 24 7 7 "#"
    text "GLYPHSCRIPT" 3 18 "3x5"
    render ascii

Arguments are positional: `rect x y width height`, `circle cx cy radius`,
`text text x y [font]`. The optional last value on `rect`/`circle` is the fill
glyph (default `#`). Comments start with `//`, or with `#` at the start of a line.

Run it:

```
PYTHONPATH=src python3 -m glyphscript script examples/demo.gs
PYTHONPATH=src python3 -m glyphscript script examples/basic.gs --profile tests/fixtures/profile_ansi16.json
```

For reusable artwork, name scenes and compose them:

```
scene base 24 8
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

render ascii cropped
```

Composition operations: `overlay base top x y`, `tile art columns rows`,
`crop art x y width height`, and `pad art width height [fill]` (fill defaults
to a space). `render ascii|ansi [target]` chooses the output; with no target
it renders the implicit scene or the last `let`.

Examples: [`examples/demo.gs`](examples/demo.gs) (single scene) and
[`examples/composition.gs`](examples/composition.gs) (named scenes plus composition).

## Provenance (M3): commits, objects, and rebuild

A `.gs` file can be committed to a content-addressed `.glyph/` object store.
Commits contain the source, profile, evaluated art, and a manifest, so
`verify` rebuilds the art and checks every object without the worktree.

```text
cd /path/to/glyphscript
mkdir -p /tmp/demo && cd /tmp/demo
export PYTHONPATH=/path/to/glyphscript/src
python3 -m glyphscript init
cp /path/to/glyphscript/examples/basic.gs .
python3 -m glyphscript add basic.gs
python3 -m glyphscript commit -m "first block"
python3 -m glyphscript log
python3 -m glyphscript verify
python3 -m glyphscript commit-render
```

Other commands: `status`, `diff [--cached] [OID]`, `show [OID]`,
`commit-render [OID] [--profile FILE]`, `tag NAME [OID]`, `branch NAME [OID]`,
`checkout NAME`, and the plumbing commands `object put/get/hash`, `ls-tree`,
`rev-parse`, `mktree`, and `commit-tree`. See
[`docs/M3_PROVENANCE_SLICE.md`](docs/M3_PROVENANCE_SLICE.md) for the object
layout, semantics, and limitations.

## Execution prerequisites

- [`docs/EXECUTION_PLAN.md`](docs/EXECUTION_PLAN.md) — master plan, tree contracts, interfaces, milestones, risks.
- [`docs/LANGUAGE_SPEC.md`](docs/LANGUAGE_SPEC.md) — v0/v0.1 syntax, semantics, AST, composition, and test cases.
- [`docs/PROVENANCE_SPEC.md`](docs/PROVENANCE_SPEC.md) — Git-inspired object model, commits/manifests, commands, and reproducibility.
- [`docs/RENDERING_SPEC.md`](docs/RENDERING_SPEC.md) — cell model, profiles, calibration, fallbacks, diff rendering, and animation.
- [`docs/IMPLEMENTATION_CHECKLIST.md`](docs/IMPLEMENTATION_CHECKLIST.md) — environment, fixtures, milestones, test strategy, and definition of done.
- [`docs/OPEN_QUESTIONS.md`](docs/OPEN_QUESTIONS.md) — decisions needed before or during implementation.
- [`docs/M0_FOUNDATIONS.md`](docs/M0_FOUNDATIONS.md) — implemented M0 foundations, canonical decisions, fixtures, and verification.
- [`docs/M1_LANGUAGE_SLICE.md`](docs/M1_LANGUAGE_SLICE.md) — implemented parser, rasterizer, composition API, renderer, and limitations.
- [`docs/M2_CRAFT_SLICE.md`](docs/M2_CRAFT_SLICE.md) — implemented ANSI/Unicode profiles, width fallback, calibration hook, diff comparator, and animation model.
- [`docs/M3_PROVENANCE_SLICE.md`](docs/M3_PROVENANCE_SLICE.md) — implemented object store, commits/refs/index, rebuild/verify, branches/checkout, and CLI commands.
- [`docs/README.md`](docs/README.md) — index for the prerequisite package.

## Contents

- `glyphscript_research_paper.md` — the full research paper.
- `docs/` — execution prerequisite documents.
