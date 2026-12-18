# GlyphScript

Research design for a first-class domain-specific language for ASCII art.

This repository contains the design paper `glyphscript_research_paper.md`. It proposes a small domain-specific language in which ASCII art is a first-class value: a typed cell grid with scene/bitmap forms, composition operations, animation, rendering profiles, and Git-inspired provenance.

The paper is organized around three trees:

- **Language:** art as a typed value, composition algebra, syntax and semantics, animation, and rendering separation.
- **Provenance:** a Git-inspired object model for immutable, content-addressed art snapshots, with porcelain/plumbing tooling and creative-version-control caveats.
- **Craft:** terminal/Unicode/ANSI rendering, glyph-ink calibration, cell geometry, and terminal diff rendering as the quality and portability layer.

The paper also includes an evaluation plan covering formal property tests, benchmarks, and a usability study, with threats to validity.

## Status

This is a design research paper and evaluation agenda, not a completed empirical study or a production implementation. The design claims are proposals; the evaluation plan specifies how they would be tested. M0 foundations, the M1 language slice, and the M2 craft slice are implemented; the script surface (named scenes plus composition) is implemented and covered by tests; M3 has not started. Prerequisite documents are in `docs/`.

## Verification

The paper's citation ledger contains 43 sources. Strict citation verification passes: all cited IDs resolve, and the generated Sources block matches the ledger.

The test suite passes: 110 tests (`make test`).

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
PYTHONPATH=src python3 -m glyphscript run examples/basic.gs
PYTHONPATH=src python3 -m glyphscript render examples/basic.gs --profile tests/fixtures/profile_ansi16.json
```

## Scripts: one file, no intermediate language

A `.gs` script is a single source file that builds named art values and renders one of them. There is no intermediate representation to compile or assemble — the script is the program.

```text
let base = scene
  canvas 24x8
  background fill " "
  layer rect x=2 y=2 w=8 h=4 fill="#"
  layer text s="HI" x=16 y=1 font="3x5"
end

let accent = scene
  canvas 8x8
  background fill " "
  layer circle cx=4 cy=4 r=3 fill="@"
end

let combined = overlay base accent 8 0
let tiled = tile combined 2 1
let cropped = crop tiled 0 0 12 8
let padded = pad cropped 32 12 "."

render padded ascii art
```

Run it or evaluate it to canonical art JSON:

```
PYTHONPATH=src python3 -m glyphscript script examples/composition.gs
PYTHONPATH=src python3 -m glyphscript script-eval examples/composition.gs
```

Composition operations: `overlay base top x y`, `tile art columns rows`, `crop art x y width height`, and `pad art width height [fill]` (fill defaults to a space). Scenes use the M1 layer syntax (`canvas`, `background`, `layer rect|circle|text`). The `render` line chooses `ascii` or `ansi`.

See [`docs/M0_FOUNDATIONS.md`](docs/M0_FOUNDATIONS.md), [`docs/M1_LANGUAGE_SLICE.md`](docs/M1_LANGUAGE_SLICE.md), and [`docs/M2_CRAFT_SLICE.md`](docs/M2_CRAFT_SLICE.md) for the implemented foundations, language slice, and craft slice.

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
- [`docs/README.md`](docs/README.md) — index for the prerequisite package.

## Contents

- `glyphscript_research_paper.md` — the full research paper.
- `docs/` — execution prerequisite documents.
