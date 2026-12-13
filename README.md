# GlyphScript

Research design for a first-class domain-specific language for ASCII art.

This repository contains the design paper `glyphscript_research_paper.md`. It proposes a small domain-specific language in which ASCII art is a first-class value: a typed cell grid with scene/bitmap forms, composition operations, animation, rendering profiles, and Git-inspired provenance.

The paper is organized around three trees:

- **Language:** art as a typed value, composition algebra, syntax and semantics, animation, and rendering separation.
- **Provenance:** a Git-inspired object model for immutable, content-addressed art snapshots, with porcelain/plumbing tooling and creative-version-control caveats.
- **Craft:** terminal/Unicode/ANSI rendering, glyph-ink calibration, cell geometry, and terminal diff rendering as the quality and portability layer.

The paper also includes an evaluation plan covering formal property tests, benchmarks, and a usability study, with threats to validity.

## Status

This is a design research paper and evaluation agenda, not a completed empirical study or a production implementation. The design claims are proposals; the evaluation plan specifies how they would be tested.

## Verification

The paper's citation ledger contains 43 sources. Strict citation verification passes: all cited IDs resolve, and the generated Sources block matches the ledger.

## Contents

- `glyphscript_research_paper.md` — the full research paper.
