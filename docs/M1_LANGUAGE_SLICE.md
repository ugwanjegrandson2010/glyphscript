# M1 Language Slice: Implemented

Status: M1 language slice is implemented. This is a working subset of the v0 syntax, not the full language.

Scope note: this document describes the M1 scene-document dialect consumed by
`glyph run` and `glyph render` (`canvas 24x8`, `layer rect ...`). The script
language used by `.gs` examples and `glyph script` is positional and is
specified in `LANGUAGE_SPEC.md` and the README. The two dialects are
intentionally separate; `examples/m1_basic.gs` is the M1 example and
`examples/basic.gs` is the script example.

Companion: `LANGUAGE_SPEC.md`, `EXECUTION_PLAN.md`.

## 1. Implemented surface

The parser and evaluator support:

```text
canvas 24x8
background fill " "
layer rect x=2 y=2 w=8 h=4 fill="#"
layer circle cx=18 cy=4 r=3 fill="@"
layer text s="HI" x=16 y=1 font="3x5"
render ascii art
```

Supported forms:

- `canvas WxH`
- `background fill "C"` or `background fill="C"`
- `layer rect x=.. y=.. w=.. h=.. fill="C"` (fill defaults to `#`)
- `layer circle cx=.. cy=.. r=.. fill="C"` (fill defaults to `#`)
- `layer text s="..." x=.. y=.. font="3x5"` (font defaults to `3x5`)
- `render ascii art` or `render ansi art` (the M1 renderer only outputs plain text; ANSI profiles are M2)

Comments are not implemented yet. Blank lines are allowed.

## 2. Semantics

- Coordinates are cell coordinates; origin is top-left; y increases downward.
- The canvas starts filled with the background glyph.
- Layers apply in source order; later layers overwrite earlier cells.
- Rectangles are axis-aligned cell ranges. Values outside the canvas are clipped.
- Circles fill cells whose distance from `(cx, cy)` is less than or equal to `r`, using cell indices as coordinates.
- Text uses the built-in 3x5 font. Characters are 3 cells wide with 1 cell of advance; uppercase is used. Unknown characters raise an error. Text is clipped at canvas edges.
- Evaluation returns an immutable `Art` value.
- The CLI `eval` prints canonical art JSON; `run` prints plain text.

## 3. Composition API

`src/glyphscript/ops.py` provides:

- `overlay(base, top, x=0, y=0)` — paint `top` onto `base`, clipping outside the base.
- `tile(art, columns, rows)` — repeat art in a grid.
- `crop(art, x, y, width, height)` — extract a rectangle; outside crops raise.
- `pad(art, width, height, fill=" ")` — pad top-left; smaller dimensions raise.
- `flip_horizontal(art)` / `flip_vertical(art)`.

These are API operations, not v0 syntax yet.

## 4. CLI

```
PYTHONPATH=src python3 -m glyphscript run examples/m1_basic.gs
PYTHONPATH=src python3 -m glyphscript eval examples/m1_basic.gs
```

`run` prints the rendered art; `eval` prints the canonical art JSON.

## 5. Tests

The M1 slice is covered by parser, engine, ops, render, and CLI tests. The full suite currently passes 123 tests.

```
make test
```

## 6. Limitations

- No expressions, variables, named layers, or composition syntax.
- No animation.
- No ANSI/Unicode color rendering; `render` accepts ASCII/unicode profiles but emits plain glyphs.
- No glyph calibration or font loading; only the built-in 3x5 font.
- No parser diagnostics with source snippets, only line/message errors.
- Circle fill uses cell-index distance, not a supersampled pixel rule.

## 7. Next steps

M2 is implemented in `M2_CRAFT_SLICE.md`: ANSI/Unicode profiles, width-aware fallback, a calibration hook, frame differencing, and an animation model. The next milestone is M3 provenance: content-addressed objects, commits/refs/index, manifests, rebuild/verify, and creative-version-control workflows.
