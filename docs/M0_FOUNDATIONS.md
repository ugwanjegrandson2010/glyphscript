# M0 Foundations: Implemented

Status: M0 foundations are implemented in the working tree. This document records the decisions, interfaces, and verification.

Companion: `EXECUTION_PLAN.md`, `LANGUAGE_SPEC.md`, `PROVENANCE_SPEC.md`, `RENDERING_SPEC.md`.

## 1. Scope

M0 establishes the stable foundations for the three trees:

- Canonical art, profile, and manifest schemas.
- Deterministic canonical JSON serialization.
- SHA-256 content hashing.
- Immutable in-memory values for art, cells, profiles, and manifests.
- Fixture documents for tests.
- A small CLI for validation, canonicalization, and hashing.
- A test suite and GitHub Actions workflow.

M1 (language parser/rasterizer) is not implemented.

## 2. Implemented modules

- `src/glyphscript/canonical.py` — canonical JSON, validation, SHA-256 helpers.
- `src/glyphscript/model.py` — `Cell`, `Art`, `Profile`, `Manifest`.
- `src/glyphscript/artifact.py` — JSON load/write and file hashing.
- `src/glyphscript/cli.py` / `__main__.py` — `glyph validate-art`, `validate-profile`, `validate-manifest`, `canonical`, `hash-file`, `hash-canonical`, `demo`.
- `tests/` — unit, fixture, CLI, artifact, and deterministic property tests.
- `tests/fixtures/` — art, profile, manifest, and fixture documentation.
- `pyproject.toml` — package metadata.
- `Makefile` — `make test`.
- `.github/workflows/tests.yml` — CI test job.

## 3. Canonical form decisions

- JSON object keys are sorted recursively.
- JSON separators are compact: `,` and `:`.
- Output is UTF-8, with `ensure_ascii=False`.
- No insignificant whitespace.
- Canonical bytes have no trailing newline. File writers may add a trailing newline, but hashes are computed over the canonical form of the parsed value, not the file bytes.
- `NaN`/`Infinity` and non-string object keys are rejected.
- Tuples serialize like arrays; this is a JSON limitation, not a semantic distinction.

## 4. Model decisions

- `Art` is immutable, with positive width/height and a row-major flat cell list in its dictionary form.
- `Cell` is a non-empty glyph string plus an optional style object.
- `Art.to_dict()` uses `format: "glyph-art"`, `version: 1`, `width`, `height`, and `cells` as `[glyph, style]` pairs in row-major order.
- `Profile` is a separate value with a fixed v0 schema: mode, color, fit, ramp, dither, seed, font, and cell aspect.
- `Manifest` records source path/hash, parameters, profile/calibration/output hashes, and tool name/version. Hashes must be 64-character SHA-256 hex strings.
- Values validate on construction and on dictionary parsing.

## 5. Fixtures

- `art_basic.json` — 4x3 art with one styled cell.
- `profile_ascii.json` — ASCII profile.
- `manifest_min.json` — manifest whose profile and output hashes match the fixtures.

The manifest fixture is used to verify that cross-document hashes agree.

## 6. Verification

Run:

```
make test
```

or:

```
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Expected result: all tests pass. The suite covers canonicalization, model round-trips, invalid inputs, fixtures, CLI behavior, and deterministic randomized round-trips.

Manual smoke:

```
PYTHONPATH=src python3 -m glyphscript validate-art tests/fixtures/art_basic.json
PYTHONPATH=src python3 -m glyphscript validate-profile tests/fixtures/profile_ascii.json
PYTHONPATH=src python3 -m glyphscript validate-manifest tests/fixtures/manifest_min.json
PYTHONPATH=src python3 -m glyphscript demo
```

## 7. M0 exit criteria

- [x] Canonical art/profile/manifest schemas documented and implemented.
- [x] Deterministic hashing and canonical serialization verified.
- [x] Fixture set created.
- [x] Repository layout and test conventions established.

## 8. Superseded by M1

The parser, rasterizer, composition API, and ASCII renderer are now implemented in M1. See `M1_LANGUAGE_SLICE.md`. M0 remains the canonicalization, hashing, immutable model, fixtures, CLI validation, and test foundation that M1 consumes.

Still not implemented: terminal diff streaming, real font-raster calibration, animation playback, the provenance object store/commit/rebuild workflow, evaluation benchmarks, and usability studies. ANSI/Unicode rendering, width-aware fallback, the calibration hook, and the animation model are implemented in M2.

M1 should consume these foundations without changing the canonical schemas unless a documented decision requires it.
