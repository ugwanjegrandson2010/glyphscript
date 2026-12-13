# GlyphScript

Research design for a first-class domain-specific language for ASCII art.

This repository contains the design paper `glyphscript_research_paper.md`. It proposes a small domain-specific language in which ASCII art is a first-class value: a typed cell grid with scene/bitmap forms, composition operations, animation, rendering profiles, and Git-inspired provenance.

The paper is organized around three trees:

- **Language:** art as a typed value, composition algebra, syntax and semantics, animation, and rendering separation.
- **Provenance:** a Git-inspired object model for immutable, content-addressed art snapshots, with porcelain/plumbing tooling and creative-version-control caveats.
- **Craft:** terminal/Unicode/ANSI rendering, glyph-ink calibration, cell geometry, and terminal diff rendering as the quality and portability layer.

The paper also includes an evaluation plan covering formal property tests, benchmarks, and a usability study, with threats to validity.

## Status

This is a design research paper and evaluation agenda, not a completed empirical study or a production implementation. The design claims are proposals; the evaluation plan specifies how they would be tested. Execution prerequisite documents are in `docs/`; implementation has not started.

## Verification

The paper's citation ledger contains 43 sources. Strict citation verification passes: all cited IDs resolve, and the generated Sources block matches the ledger.

## Execution prerequisites

- [`docs/EXECUTION_PLAN.md`](docs/EXECUTION_PLAN.md) — master plan, tree contracts, interfaces, milestones, risks.
- [`docs/LANGUAGE_SPEC.md`](docs/LANGUAGE_SPEC.md) — v0/v0.1 syntax, semantics, AST, composition, and test cases.
- [`docs/PROVENANCE_SPEC.md`](docs/PROVENANCE_SPEC.md) — Git-inspired object model, commits/manifests, commands, and reproducibility.
- [`docs/RENDERING_SPEC.md`](docs/RENDERING_SPEC.md) — cell model, profiles, calibration, fallbacks, diff rendering, and animation.
- [`docs/IMPLEMENTATION_CHECKLIST.md`](docs/IMPLEMENTATION_CHECKLIST.md) — environment, fixtures, milestones, test strategy, and definition of done.
- [`docs/OPEN_QUESTIONS.md`](docs/OPEN_QUESTIONS.md) — decisions needed before or during implementation.
- [`docs/README.md`](docs/README.md) — index for the prerequisite package.

## Contents

- `glyphscript_research_paper.md` — the full research paper.
- `docs/` — execution prerequisite documents.
