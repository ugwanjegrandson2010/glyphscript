# GlyphScript Execution Plan

Status: M0 foundations, the M1 language slice, and the M2 craft slice are implemented; M3 (provenance object store/commit/rebuild) is next.

Companion document: `../glyphscript_research_paper.md`.

This package does not implement GlyphScript. It defines the contracts, milestones, interfaces, fixtures, and acceptance criteria needed before implementation starts.

## 1. Purpose

The paper proposes a small domain-specific language in which ASCII art is a first-class value. This plan turns that proposal into an executable sequence:

- **Language tree:** art as a typed value, scene/bitmap duality, composition, animation, and rendering separation.
- **Provenance tree:** immutable, content-addressed art snapshots with a Git-inspired object model and porcelain/plumbing tooling.
- **Craft tree:** terminal/Unicode/ANSI rendering, glyph calibration, cell geometry, and diff-driven display.

The execution goal is a tested vertical slice, not a large speculative language. The slice should demonstrate the three trees interacting: source in, art value out, render to terminal, and commit a reproducible snapshot.

## 2. Execution principles

1. **Build a vertical slice.** Each milestone should exercise language, provenance, and craft together where possible, even if one tree is only partially featured.
2. **Keep art pure.** Evaluation produces art values. Rendering, file output, and terminal display are effects at the edges.
3. **Make snapshots reproducible.** A snapshot must contain the source, parameters, profile, font/calibration information, and enough metadata to rebuild the output.
4. **Use explicit semantics.** Dimensions, anchors, blending order, and fallback behavior should be defined, not inferred from terminal behavior.
5. **Design for failure.** Parse errors, dimension mismatches, unsupported glyphs, and missing terminal capabilities should produce clear diagnostics and safe fallbacks.
6. **Keep the core small.** A small core with libraries for typography, patterns, and animation is preferable to a sprawling general-purpose language.

## 3. Tree contracts

### 3.1 Language tree

Input: a text source file.

Output: a `Scene` or `Art` value, or a typed error.

Prerequisite deliverables:

- A concrete v0 syntax and grammar.
- An abstract syntax tree with source locations.
- Semantics for coordinates, dimensions, fills, text, z-order, and errors.
- A small set of composition operations: overlay, tile, crop, pad, and alignment.
- A test suite with small examples and expected dimensions/outputs.
- A clear distinction between scene and bitmap forms.

Non-goals for v0: full expression language, user font loading, animation, and arbitrary visual editing.

### 3.2 Provenance tree

Input: a canonical art artifact, source reference, parameters, and renderer profile.

Output: immutable objects, a commit, a manifest, and a reproducible rebuild path.

Prerequisite deliverables:

- Blob, tree, commit, ref, and index concepts adapted to art.
- Canonical serialization and SHA-256 content addressing.
- A store layout and ref/index behavior.
- Porcelain commands for common creative workflows.
- Plumbing commands for scripts and tooling.
- A rebuild/verify procedure.
- Tests for determinism, deduplication, corruption detection, and history.

Non-goals for v0: full merge algorithms, signing, large-file storage, and network remotes.

### 3.3 Craft tree

Input: an `Art` value plus a rendering profile.

Output: plain text, ANSI/Unicode text, a diff update stream, or a frame sequence.

Prerequisite deliverables:

- A cell model and terminal capability/fallback rules.
- A glyph calibration procedure and a recorded profile.
- Rendering profiles for ASCII, ANSI/Unicode, and monochrome fallback.
- A diff renderer for terminal updates.
- Animation frame/timing semantics and a deterministic profile rule.
- Tests for width, color, fallback, determinism, and update volume.

Non-goals for v0: a terminal emulator, pixel protocols such as Sixel/Kitty, and a full font engine.

## 4. Cross-tree interfaces

### 4.1 Canonical art artifact

The language and provenance trees should share a canonical serialization. A minimal schema:

```json
{
  "format": "glyph-art",
  "version": 1,
  "width": 24,
  "height": 8,
  "cells": [
    [" ", null],
    ["#", {"fg": "bright-white"}]
  ]
}
```

Rules:

- Cells are row-major.
- A cell is a glyph string plus an optional style object.
- Styles are explicit and profile-independent where possible; terminal-specific encodings belong to rendering.
- Canonical serialization uses stable key order, explicit UTF-8, and a trailing newline.
- Content hashes are computed over the canonical bytes, not over an in-memory representation.

### 4.2 Rendering profile

A profile is a separate value from art. A minimal schema:

```json
{
  "format": "glyph-profile",
  "version": 1,
  "mode": "ascii",
  "color": "none",
  "fit": "contain",
  "ramp": " .:-=+*#%@",
  "dither": false,
  "seed": 0
}
```

The profile records font/cell assumptions, glyph set, color depth, Unicode mode, dithering, and fallback behavior. The same art can be rendered in multiple profiles.

### 4.3 Snapshot manifest

A commit should reference:

- the tree/object IDs;
- parent commits;
- source path or source hash;
- parameters and seeds;
- renderer profile hash;
- font/calibration hash;
- output hash;
- tool/version metadata.

A rebuild command should take a commit or manifest and reproduce the output without requiring the original terminal or workspace state.

### 4.4 CLI boundary

Porcelain commands should be user-facing:

- `glyph init`
- `glyph status`
- `glyph add`
- `glyph commit -m "message"`
- `glyph log`
- `glyph diff`
- `glyph show`
- `glyph render`
- `glyph verify`
- `glyph tag`
- `glyph branch`

Plumbing commands should be stable and scriptable:

- `glyph object put/get/cat/hash`
- `glyph ls-tree`
- `glyph rev-parse`
- `glyph mktree`
- `glyph commit-tree`

The CLI may be shell-like, but the language core must not be text munging.

## 5. Milestones

### M0: Foundations

Deliverables:

- Canonical art/profile/manifest schemas.
- A tiny reference implementation of the data model and hashing.
- Fixture set: small ASCII art, ANSI snippets, Unicode width cases, malformed inputs.
- Repository layout and test conventions.

Exit criteria:

- Canonical serialization is deterministic.
- Hashes are stable across processes.
- Fixtures cover ASCII, ANSI, Unicode width, and error cases.

### M1: Language slice

Deliverables:

- Parser for the v0 scene syntax.
- Scene rasterizer for background, rectangles, circles, and text with a built-in small font.
- Composition operations in the API: overlay, tile, crop, pad.
- Dimension checks and clear errors.
- ASCII renderer.

Exit criteria:

- Small examples render deterministically.
- Dimension mismatches fail with actionable messages.
- Composition operations have property/unit tests.

### M2: Craft slice

Deliverables:

- Rendering profiles: ASCII, ANSI/Unicode, monochrome fallback.
- Glyph calibration hook and recorded profile.
- Width-aware cell handling and Unicode fallback.
- Diff renderer with alternate-screen/restore behavior where appropriate.
- Animation frame/timing model, even if animation is only demonstrated statically.

Exit criteria:

- Outputs are deterministic for fixed profiles.
- Color/no-color and Unicode/ASCII fallbacks are tested.
- Diff behavior is tested with a fake terminal or frame comparator.

### M3: Provenance slice

Deliverables:

- Object store and canonical commit/manifest format.
- Staging/index behavior.
- Porcelain and plumbing commands.
- Rebuild/verify from a commit.
- Branch/variant and fidelity metadata.

Exit criteria:

- Committing the same source/profile produces reproducible objects.
- Content deduplication works for shared art.
- `verify` detects corruption and missing objects.
- A snapshot can be rebuilt in a clean workspace.

### M4: Integration

Deliverables:

- End-to-end example: source -> art -> render -> commit -> rebuild.
- A small test that exercises all three trees.
- README quickstart.
- Performance smoke test for small grids.

Exit criteria:

- The quickstart works from a clean clone.
- The end-to-end test passes.
- Reproducibility is demonstrated.

### M5: Evaluation

Deliverables:

- Benchmarks for parse/render time, memory, update volume, and large grids.
- Baseline comparisons with existing text/image-to-ASCII workflows.
- Usability study design and, if feasible, a small pilot.
- Results documented against the paper's research questions.

Exit criteria:

- Metrics are reproducible.
- Threats to validity are documented.
- Findings either support or revise the design claims.

## 6. Repository layout

Proposed:

```
glyphscript/
  README.md
  glyphscript_research_paper.md
  docs/
    EXECUTION_PLAN.md
    LANGUAGE_SPEC.md
    PROVENANCE_SPEC.md
    RENDERING_SPEC.md
    IMPLEMENTATION_CHECKLIST.md
    OPEN_QUESTIONS.md
    README.md
  examples/                  # future
  src/glyphscript/           # future implementation
  tests/                     # future tests
```

The `examples/`, implementation, and test directories can remain empty or absent until M1.

## 7. Prerequisites and environment

- Python 3.10+ for the prototype; standard library only for v0.
- Git and GitHub CLI for repository work.
- A terminal fixture harness or a fake screen buffer for diff tests.
- A built-in tiny bitmap font for text; external fonts only when licensing and metrics are resolved.
- Sample fixtures: small ASCII art, ANSI color snippets, Unicode wide/combining cases, malformed profiles.
- A deterministic hash implementation (SHA-256) and a canonical JSON serializer.
- Optional: terminal emulator library for integration tests; not required for the core slice.

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Scope creep into a general-purpose language | Keep v0 to scene construction and a few operations; defer expressions, fonts, and animation. |
| Terminal/font differences break output | Make profile explicit; test ASCII fallback and width cases. |
| Provenance model becomes code-versioning-only | Support variants, sketches, fidelity metadata, and non-linear refs from the start. |
| Calibration is environment-specific | Record font/calibration hash and provide fallback order. |
| Merge conflicts are undefined | Defer merge; make conflicts explicit and testable. |
| Tests depend on terminal emulators | Use pure data/output tests first; integration tests separate. |

## 9. Definition of done for this prerequisite package

- All three tree contracts are documented.
- Cross-tree schemas and CLI boundaries are defined.
- Milestones and exit criteria are concrete.
- Environment, fixtures, and risks are listed.
- Open questions are explicit and tracked.

Implementation begins after M0 foundations and the open questions that block M1 are resolved.
