# Execution Prerequisites

This directory contains the prerequisite documents for executing the three GlyphScript trees.

## Index

- [`EXECUTION_PLAN.md`](EXECUTION_PLAN.md) — master plan, tree contracts, cross-tree interfaces, milestones, risks, and definition of done.
- [`LANGUAGE_SPEC.md`](LANGUAGE_SPEC.md) — v0/v0.1 syntax, semantics, AST, composition surface, types, CLI boundary, and test cases.
- [`PROVENANCE_SPEC.md`](PROVENANCE_SPEC.md) — Git-inspired object model, canonical serialization, commits/manifests, commands, creative workflow support, and tests.
- [`RENDERING_SPEC.md`](RENDERING_SPEC.md) — cell model, profiles, glyph calibration, color/Unicode fallbacks, diff rendering, animation, and tests.
- [`IMPLEMENTATION_CHECKLIST.md`](IMPLEMENTATION_CHECKLIST.md) — environment, assets, fixtures, milestones, test strategy, and definition of done.
- [`OPEN_QUESTIONS.md`](OPEN_QUESTIONS.md) — decisions needed before or during implementation.
- [`M0_FOUNDATIONS.md`](M0_FOUNDATIONS.md) — implemented M0 foundations, canonical decisions, fixtures, and verification.
- [`M1_LANGUAGE_SLICE.md`](M1_LANGUAGE_SLICE.md) — implemented parser, rasterizer, composition API, renderer, and limitations.
- [`M2_CRAFT_SLICE.md`](M2_CRAFT_SLICE.md) — implemented ANSI/Unicode profiles, width fallback, calibration hook, diff comparator, and animation model.
- [`M3_PROVENANCE_SLICE.md`](M3_PROVENANCE_SLICE.md) — implemented content-addressed objects, commits/refs/index, rebuild/verify, branches/checkout, and CLI commands.

## How to use this package

Start with `EXECUTION_PLAN.md` for the sequence. Use the three tree specs as contracts when designing the implementation. Use `IMPLEMENTATION_CHECKLIST.md` as the working checklist. Resolve blocking items in `OPEN_QUESTIONS.md` before starting M1.

This package documents prerequisites; it does not implement the language, object store, or renderer.
