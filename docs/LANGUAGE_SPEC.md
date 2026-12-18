# GlyphScript Language Specification (Prerequisite)

Status: prerequisite for M1. This is a v0/v0.1 design, not a final grammar.

Companion: `../glyphscript_research_paper.md`, sections 4 and 5.

## 1. Purpose

Define a small, art-first syntax for constructing ASCII/Unicode art as a first-class value. The language should make composition explicit and keep rendering separate.

## 2. Design principles

- **Art-first:** nouns are art concepts: canvas, cell, layer, frame, palette.
- **Concise and composable:** common operations are short; declarations read top-to-bottom.
- **Explicit dimensions:** canvas size and operation effects on dimensions are visible.
- **Text-first:** the source is diffable, scriptable, and versionable; a preview supplies visual feedback.
- **Deterministic:** same source and profile produce the same output; randomness is explicit and seeded.
- **Extensible but small:** a core plus libraries, not a general-purpose language.

## 3. Scope

### In scope for v0

- A single scene with a canvas and ordered layers.
- Background, rectangles, circles, and text with a built-in tiny font.
- Opaque fills and foreground glyphs.
- ASCII and ANSI/Unicode rendering profiles selected at render time.
- Dimension checks and parse/runtime errors.

### Out of scope for v0

- Arbitrary expressions, user-defined functions, and loops.
- External font loading and font metrics.
- Animation frames and playback.
- Image decoding and rasterizing photographs.
- Visual editing.
- Full Unicode font coverage.

v0.1 may add composition operations on named layers and a limited `let`/`use` form.

## 4. v0 syntax sketch

A source file is a sequence of declarations and a final render. Coordinates are cells, with the origin at the top-left and y increasing downward.

```text
canvas 24 8
background " "
rect 2 2 8 4 "#"
circle 18 4 3 "@"
text "HI" 16 1 "3x5"
render ascii
```

### Grammar sketch

```ebnf
program     := canvas, background?, shape*, render?
canvas      := "canvas" INT INT
background  := "background" STRING
rect        := "rect" INT INT INT INT STRING?
circle      := "circle" INT INT INT STRING?
text        := "text" STRING INT INT [STRING]
render      := "render" ("ascii" | "ansi") [NAME]
```

Coordinates are positional: `rect x y width height`, `circle cx cy radius`,
and `text text x y [font]`. The optional final value on `rect`/`circle` is the
fill glyph (default `#`). The optional font on `text` defaults to `3x5`.
Comments run to the end of the line (`//`) or fill a line when they start with
`#`.

The M1 parser additionally accepts the older named `layer` dialect
(`layer rect x=.. y=.. w=.. h=.. fill="C"`), which `glyph run` and
`glyph render` consume; the script language (`glyph script`) uses the
positional form above.

### Semantics

- The canvas creates an empty grid filled with the background cell.
- Layers are applied in order; later layers paint over earlier ones.
- `rect` fills an axis-aligned cell rectangle.
- `circle` fills cells whose centers fall within the radius, or another explicitly documented pixel rule.
- `text` renders characters using the named font; the built-in `3x5` font is a bitmap font.
- `fill` selects the glyph used for a filled shape. If omitted, use a documented default per shape.
- Rendering is an effect. Evaluation produces a scene/art value.

### Errors

- Parse errors include line, column, and a short expected/actual summary.
- Unknown font or glyph is an error, not a silent fallback, unless the profile explicitly allows fallback.
- Text that extends beyond the canvas is clipped or errors; choose one and document it. v0 should clip with a warning in diagnostics.
- Negative dimensions, zero-size canvases, and malformed numbers are errors.

## 5. Abstract syntax tree (minimum)

- `Program(canvas, layers, render)`
- `Canvas(width, height)`
- `Background(glyph)`
- `Rect(x, y, w, h, fill)`
- `Circle(cx, cy, r, fill)`
- `Text(text, x, y, font)`
- `Render(mode, target)`

Nodes should carry source locations. Evaluation should return a `Scene` (ordered layers) or an `Art` grid, depending on the stage. The prototype can evaluate directly to an `Art` grid, but the AST must preserve the scene form for provenance and editing.

## 6. v0.1 composition surface

Named references allow art as a first-class value:

```text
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
let padded = pad cropped 32 12 "."

render ascii padded
```

The implementation supports `overlay base top x y`, `tile art columns rows`,
`crop art x y width height`, and `pad art width height [fill]`. The required semantics are:

- A named value can be a scene, an art grid, or a layer.
- `overlay`, `tile`, `crop`, and `pad` take a source and optional anchor/size.
- Overlay order matters; the top layer wins for opaque cells.
- Dimension changes are explicit or produce a type/runtime error.
- Composition is pure and returns a new value.

This is intentionally smaller than a general expression language.

## 7. Types and dimensions

Minimum dynamic checks:

- `Art(width, height)`.
- Canvas dimensions are positive integers.
- Shapes must fit or clip according to documented rules.
- Overlay requires compatible dimensions or an explicit anchor.
- `tile`, `crop`, and `pad` declare their output dimensions.

Static dimension types are a later optimization. The first prototype should use runtime checks with precise messages.

## 8. Primitive library (v0)

- `background`
- `rect`
- `circle`
- `text`
- `render`

v0.1:

- `overlay`
- `under`
- `tile`
- `crop`
- `pad`
- `flip`
- `map_glyph`
- `recolor`

Animation is out of scope until the static model is stable.

## 9. CLI boundary

Porcelain:

- `glyph run FILE`
- `glyph render FILE --profile ascii`
- `glyph export FILE --format text`

Plumbing:

- `glyph parse FILE`
- `glyph eval FILE`
- `glyph object put/get`

The language core should remain pure; CLI commands are effects.

## 10. Test cases

At minimum:

1. Empty canvas renders the background exactly.
2. A single rectangle fills the expected cells.
3. A circle produces a stable shape for a fixed radius rule.
4. Text uses the built-in font and clips predictably.
5. Later layers override earlier opaque layers.
6. A canvas smaller than a shape clips or errors as specified.
7. Malformed syntax reports line/column.
8. Unknown font/glyph produces a clear error.
9. Same source evaluated twice produces identical canonical art.
10. Composition order changes output for overlapping layers.

Expected outputs should be golden strings or canonical hashes, not screenshots.

## 11. Open questions

- Should v0 allow a raw art literal for importing existing artwork?
- Should text clipping warn or error?
- What is the exact circle fill rule?
- Are named layers required in v0, or only v0.1?
- How should fonts be identified and recorded for provenance?
