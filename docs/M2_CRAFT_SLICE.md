# M2 Craft Slice: Implemented

Status: M2 craft features are implemented. This covers rendering profiles, color/Unicode handling, width-aware fallback, calibration hook, frame differencing, and an animation model.

Companion: `RENDERING_SPEC.md`, `EXECUTION_PLAN.md`.

## 1. Implemented rendering profiles

`Profile` now supports the M2 rendering paths:

- `mode=ascii`: plain text, with ASCII fallback for non-ASCII glyphs.
- `mode=unicode`: plain Unicode text, with wide-glyph fallback to `?`.
- `mode=ansi`: ANSI color/attributes, using `color` = `none`, `16`, `256`, or `24-bit`.

The CLI can render a scene with a profile:

```
PYTHONPATH=src python3 -m glyphscript render examples/basic.gs --profile tests/fixtures/profile_ansi16.json
PYTHONPATH=src python3 -m glyphscript render examples/basic.gs --profile tests/fixtures/profile_unicode.json
```

It can also render an art JSON document directly:

```
PYTHONPATH=src python3 -m glyphscript render-art tests/fixtures/art_styled.json --profile tests/fixtures/profile_ansi16.json
```

`glyph run` remains a plain ASCII convenience path.

## 2. Width-aware cells

`width.py` measures terminal cells using Unicode properties:

- combining marks/zero-width characters are 0 cells;
- East Asian Wide/Fullwidth characters are 2 cells;
- East Asian Ambiguous characters use a configurable ambiguous width;
- normal characters are 1 cell.

The renderer flattens rows and:

- merges combining marks into the preceding cell text;
- falls back wide glyphs to `?` because the art model is a cell grid;
- falls back non-ASCII glyphs to `?` in ASCII mode;
- supports `--ambiguous-width` on the CLI.

This is explicit: a double-width glyph is not allowed to silently shift the following cells.

## 3. ANSI color/attributes

`ansi.py` implements:

- named 16-color foreground/background codes;
- numeric 0-15 colors for 16-color mode;
- 256-color and 24-bit SGR forms;
- hex colors for 256/24-bit modes;
- bold, dim, italic, underline, and reverse attributes;
- per-cell reset.

`render_ansi` emits ANSI output for `mode=ansi` with a non-none color depth.

## 4. Calibration hook

`calibration.py` provides:

- `calibrate(font, method, coverage)` sorted by ascending coverage;
- `ramp(calibration)`;
- `Calibration` serialization and parsing;
- `calibration_hash` via canonical SHA-256.

This is a calibration hook and recorded value. It is not a full font rasterizer yet; coverage values must be supplied by a font/ink measurement tool.

## 5. Frame differencing

`diff.py` provides:

- `diff_frames(previous, current)` returning changed cells;
- `diff_count`.

If dimensions differ, every cell in the current frame is treated as an update. Identical frames produce no updates.

## 6. Animation model

`animation.py` provides:

- `Film(frames, loop=True, fps=10)`;
- `film_from_frames(...)`;
- `frame_at(index)` with loop modulo behavior, or an error when looping is disabled.

The model is deterministic; playback/terminal animation is not implemented yet.

## 7. Tests and fixtures

New fixtures:

- `profile_ansi16.json`
- `profile_unicode.json`
- `art_styled.json`

New test modules cover width, ANSI styles/rendering, calibration, differencing, and animation. The full suite passes 93 tests.

```
make test
```

## 8. Limitations

- No terminal emulator or streaming diff renderer; diff frames are data, not a live terminal driver.
- No real font rasterization/ink measurement; calibration consumes coverage maps.
- Wide glyphs fall back to `?` rather than becoming two-cell art columns.
- No dithering, scaling/fit implementation, or animation playback.
- ANSI output is per-cell and reset-heavy; optimization is future work.
