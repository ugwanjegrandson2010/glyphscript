# GlyphScript Rendering and Craft Specification (Prerequisite)

Status: prerequisite for M2. This is a design and test contract, not a claim that every terminal behaves identically.

Companion: `../glyphscript_research_paper.md`, sections 2.1, 2.5, 4.6, and 7.

## 1. Purpose

Turn an `Art` value plus a rendering profile into correct, portable, visually sensible output: plain text, ANSI/Unicode, or a diff update stream. The craft layer is where portability and quality are decided.

## 2. Design principles

- **The cell is the unit.** Do not assume code points, bytes, or pixels equal cells.
- **Profile is separate from art.** Terminal capabilities and font choices do not change the artwork.
- **Explicit fallbacks.** ASCII/monochrome output must preserve meaning and shape.
- **Calibrated quality.** Glyph choice should be based on measured ink coverage, not a fixed aesthetic ladder.
- **Minimal updates.** Terminal animation should diff frames and avoid unnecessary output.
- **Restore terminal state.** Alternate screen, cursor, colors, and raw mode must be restored on every exit path.

## 3. Cell model

- A grid has width and height in cells.
- Each cell has a glyph and optional style.
- Cell dimensions depend on font and terminal; there is no universal standard.
- Monospace cells are often taller than wide, so source aspect must be corrected.
- Unicode width is not always unambiguous: East Asian Ambiguous characters may be one or two cells depending on terminal/locale.
- Combining marks occupy zero cells; wide CJK/emoji glyphs can occupy two.
- The renderer must measure display width, not `len()` or bytes.

## 4. Rendering profile

A profile is a separate value. Minimal schema:

```json
{
  "format": "glyph-profile",
  "version": 1,
  "mode": "ascii",
  "color": "none",
  "fit": "contain",
  "ramp": " .:-=+*#%@",
  "dither": false,
  "seed": 0,
  "font": "built-in-3x5",
  "cell_aspect": 0.5
}
```

Fields to support:

- `mode`: ascii, unicode, ansi, ansi256, truecolor (as available).
- `color`: none, 16, 256, 24-bit.
- `fit`: contain, cover, fixed.
- `ramp`: ordered glyph string from light to dark, or a calibrated ramp.
- `dither`: policy and seed.
- `font`/cell aspect: recorded for calibration and reproducibility.
- `background`/transparency handling.
- capability/fallback rules.

The same art can be rendered in multiple profiles. A preview and an export should be comparable.

## 5. Rendering pipeline

1. Validate art and profile.
2. Apply fit/scaling policy if needed.
3. For each cell, determine target coverage/style from the art or scene raster.
4. Choose a glyph from the calibrated ramp, optionally with dithering.
5. Apply color/style and background/transparency.
6. Encode to plain text or ANSI/Unicode.
7. Emit full output or diff updates.

Rasterization of a scene to per-cell coverage is a language/rasterizer concern. The renderer consumes art plus profile.

## 6. Glyph calibration

Recommended procedure:

1. Load the font/glyph set.
2. Rasterize each candidate glyph in a fixed cell box using font metrics.
3. Compute ink coverage: covered pixels or alpha divided by cell area.
4. Sort glyphs by coverage, handling ties deterministically.
5. Build a ramp mapping target coverage to glyph indices.
6. Record font version/hash, cell metrics, calibration method, and timestamp/metadata.
7. Provide a fallback order when a glyph is missing or width is ambiguous.

Calibration is environment-specific. A ramp measured in one font may not be optimal in another. The profile should record the calibration so snapshots are reproducible.

## 7. Color and terminal capability

- Support no color, 16-color, 256-color, and 24-bit where available.
- Honor `NO_COLOR`, non-TTY stdout, and `TERM=dumb` by producing plain text.
- Never use color alone to convey meaning; pair with glyphs, markers, or position.
- Detect Unicode/block/Braille support; fall back to ASCII when unavailable.
- Wide/ambiguous characters must not break alignment; measure cells and choose fallback glyphs when needed.
- Do not emit ANSI codes when stdout is piped unless explicitly requested.

## 8. Diff rendering and terminal animation

- Maintain a virtual screen and previous frame.
- Compute changed cells/regions; send minimal updates.
- Use alternate screen and cursor handling where appropriate; restore on exit, error, and interrupt.
- Resize handling: re-layout or show a "terminal too small" state.
- Full redraw is acceptable for small static output.
- Animation: frame content and playback rate are separate. Frame rates in the 10-60 FPS range are common depending on complexity; choose based on data/update rate.
- Use double buffering or a virtual screen to reduce flicker.
- For live data, distinguish provisional/updated frames from finalized frames.

## 9. Animation semantics

- A film can be an explicit frame sequence or a function of time.
- Same seed, ramp, profile, and inputs should produce the same frames.
- Frame rate, loop, easing, and timing are presentation concerns, not necessarily part of the art value.
- Temporal coherence matters: avoid shimmer from unstable dithering or palette changes.
- Export/frame sequences should be deterministic for fixed inputs.

## 10. Quality checks

- Silhouette preserved at the target width.
- Aspect correction matches the font/cell geometry.
- Calibration ramp is recorded and reproducible.
- Color/no-color and Unicode/ASCII fallbacks preserve meaning.
- Diff updates are minimal and terminal state is restored.
- Animation frames are coherent and deterministic.
- Large grids do not blow up memory/update volume unexpectedly.

## 11. CLI boundary

Examples:

- `glyph render FILE --profile ascii --out out.txt`
- `glyph render FILE --profile ansi256 --no-color`
- `glyph preview FILE`
- `glyph diff-frames --fps 20`

Preview/terminal display is an effect; `render` to a file should not depend on a TTY.

## 12. Tests

- Golden ASCII output for small art.
- ANSI color on/off and non-TTY fallback.
- Unicode width cases: wide CJK, combining marks, ambiguous characters.
- Missing glyphs and font fallback.
- Calibration determinism and recorded metadata.
- Diff comparator: expected changed cells, no full-frame churn where avoidable.
- Terminal restore/resize with a fake terminal or harness.
- Animation determinism and frame coherence.
- Profile independence: same art, different profiles, correct output per profile.

## 13. Open questions

- Which terminal/font targets are mandatory for v0?
- How should ambiguous-width characters be handled by default?
- Is calibration per font, per terminal, or both?
- What is the default frame rate and animation policy?
- Should diff rendering use cell-level or region-level updates?
