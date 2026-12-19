# GlyphScript Implementation Checklist and Prerequisites

Status: prerequisite package. No implementation is required to use this document.

This checklist separates "what must exist before implementation" from "what must be true at each milestone."

## 1. Environment prerequisites

- Python 3.10 or newer for the prototype.
- Git and GitHub CLI for repository work.
- A terminal or PTY for manual preview; automated tests should not require a real terminal.
- Standard library only for v0, unless a specific dependency is justified and recorded.
- SHA-256 and a deterministic canonical JSON serializer.
- Optional: a terminal emulator/fake-screen library for diff/integration tests.

## 2. Design prerequisites

- Resolved v0 syntax and semantics in `LANGUAGE_SPEC.md`.
- Resolved object/hash/canonicalization decisions in `PROVENANCE_SPEC.md`.
- Resolved profile, calibration, and fallback decisions in `RENDERING_SPEC.md`.
- Resolved cross-tree schemas and CLI boundaries in `EXECUTION_PLAN.md`.
- Explicit answers to blocking questions in `OPEN_QUESTIONS.md`.

## 3. Assets and fixtures

- Built-in tiny bitmap font for text (e.g. 3x5) or a documented font-loading plan.
- Small ASCII art fixtures with known dimensions/outputs.
- ANSI color/no-color fixtures.
- Unicode width fixtures: wide CJK, combining marks, ambiguous characters.
- Malformed syntax/profile fixtures.
- A clean-workspace rebuild fixture for provenance tests.
- Optional: a few larger grids for performance smoke tests.

## 4. Repository conventions

- `main` is the working branch.
- Use small commits with clear messages.
- Docs and implementation changes should be separable but coordinated.
- Tests live in `tests/`.
- Examples live in `examples/`.
- Generated artifacts and object stores should be ignored or cleaned explicitly.
- Keep the paper and execution docs in sync with implementation decisions.

Proposed layout:

```
glyphscript/
  README.md
  glyphscript_research_paper.md
  docs/
  examples/
  src/glyphscript/
  tests/
```

## 5. Milestones and exit criteria

### M0: Foundations

- [x] Canonical art/profile/manifest schemas documented and implemented.
- [x] Deterministic hashing and canonical serialization verified.
- [x] Fixture set created.
- [x] Repository layout and test conventions established.

Exit: same semantic value hashes the same across runs; fixtures cover ASCII, ANSI, Unicode width, and errors. M0 is implemented with 38 tests; see `docs/M0_FOUNDATIONS.md`.

### M1: Language slice

- [x] Parser for the v0 scene syntax.
- [x] Rasterizer for background, rectangles, circles, and text with the built-in font.
- [x] Composition API: overlay, tile, crop, pad, and flips.
- [x] Dimension checks and actionable errors.
- [x] ASCII renderer.
- [x] Tests for composition order, clipping, and determinism.

Exit: small examples render deterministically; malformed inputs produce useful errors. M1 is implemented with 66 passing tests; see `docs/M1_LANGUAGE_SLICE.md`. ANSI/Unicode profiles, calibration, animation, and provenance integration remain for later milestones.

### M2: Craft slice

- [x] ASCII and ANSI/Unicode profiles.
- [x] Monochrome/non-TTY fallback.
- [x] Width-aware cell measurement.
- [x] Glyph calibration hook and recorded profile.
- [x] Diff comparator and animation model.
- [x] Tests for ANSI/Unicode output, width fallbacks, calibration, differencing, and animation.

Exit: outputs are deterministic for fixed profiles; fallbacks and diff behavior are tested. M2 is implemented with 93 passing tests; see `docs/M2_CRAFT_SLICE.md`. ANSI optimization, terminal diff streaming, real font-raster calibration, and playback remain future work.

### M3: Provenance slice

- [x] Object store and canonical commit/manifest format.
- [x] Staging/index behavior.
- [x] Porcelain and plumbing commands.
- [x] Rebuild/verify from a commit.
- [x] Branch/variant and checkout.

Exit: commits are reproducible; deduplication and corruption detection work; clean rebuild passes. M3 is implemented with 136 passing tests; see `docs/M3_PROVENANCE_SLICE.md`.

### M4: Integration

- [ ] End-to-end example: source -> art -> render -> commit -> rebuild.
- [ ] Cross-tree test.
- [ ] README quickstart from a clean clone.
- [ ] Performance smoke test for small grids.

Exit: quickstart and end-to-end test pass.

### M5: Evaluation

- [ ] Benchmarks for parse/render time, memory, update volume, and large grids.
- [ ] Baselines and task design.
- [ ] Usability study design/pilot if feasible.
- [ ] Results and threats to validity documented.

Exit: metrics reproducible; findings recorded against research questions.

## 6. Test strategy

- Unit tests for parsing, evaluation, composition, hashing, and rendering.
- Golden tests for small outputs.
- Property-based tests where useful: dimensions, determinism, composition order, idempotence.
- Integration tests for provenance rebuild and CLI commands.
- Terminal/diff tests with a fake screen or harness.
- Keep network, real terminal state, and wall-clock time out of core tests.

## 7. Definition of done

A milestone is done when:

- Its exit criteria are met.
- Tests pass locally.
- Documentation is updated.
- The change is committed and pushed.
- Known limitations are recorded.

The prerequisite package itself is done when all three tree contracts, interfaces, milestones, environment requirements, and open questions are present and consistent.
