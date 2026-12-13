# GlyphScript: A Research Design for a First-Class Domain-Specific Language for ASCII Art

**Working title:** GlyphScript  
**Paper type:** Design research / position paper with an evaluation agenda  
**Status:** Research proposal and synthesis, not a completed empirical study

## Abstract

ASCII art is a mature medium. It uses a fixed grid of character cells, usually the 95 printable ASCII characters, and can be extended with ANSI color and Unicode block, block-element, and Braille glyphs [1][5][7]. Existing tools are strong at individual steps: image-to-ASCII conversion, text-to-banner rendering, and frame playback. But they generally treat the artwork as a string or a render output, not as a value that can be composed, measured, versioned, and re-rendered. This paper presents a research design for GlyphScript, a domain-specific language in which ASCII art is a first-class value. The design has three trees. The **language tree** defines a typed cell-grid model, a scene/bitmap duality, a composition algebra, animation, and a strict separation between pure art and terminal-specific rendering. The **provenance tree** borrows Git's content-addressable, immutable object model and its porcelain/plumbing split, while adapting them to creative work that needs variants and low-fidelity sketches rather than only linear history. The **craft tree** draws on terminal/Unicode/ANSI rendering, glyph-ink calibration, cell geometry, and terminal UI diff rendering to define quality defaults and a reference architecture. The paper formalizes a minimal model, sketches syntax and semantics, maps Git concepts to art objects, and proposes an evaluation program covering formal tests, benchmarks, and a usability study. It argues that the central design move is to make art portable and inspectable before rendering, and that a small domain-specific language, not a general-purpose language, is the right scope. This is a design paper and research agenda; it does not claim new empirical results.

**Keywords:** ASCII art, domain-specific language, terminal graphics, Unicode, ANSI, content-addressable storage, version control, creative coding, programming-language design

## 1. Introduction

ASCII art is a graphic design technique that uses pictures pieced together from the 95 printable characters defined by the ASCII standard, along with ASCII-compliant extended character sets; the term is also used loosely for text-based visual art generally [1]. Most examples require a fixed-width font, because a proportional font destroys the grid that makes the image legible [1]. The medium has a long history: typewriter art predates computers, early teleprinters and line printers produced text images, and computer bulletin board systems made ASCII art a widespread visual language in the late 1970s and 1980s [1]. ANSI art added color and cursor control; Unicode later added block elements, box drawing, and Braille patterns, increasing density and expressiveness [1][5][7].

The practical workflow today is usually one of three narrow paths. An image-to-ASCII tool samples an image, maps luminance to a character ramp, and writes text; chafa, img2txt, and similar tools do this with configurable symbol sets, color modes, dithering, and font metrics [2][3][7]. Calibration and generator-architecture work describe related pipelines [34][35]. A font tool renders text into banner art, as FIGlet and pyfiglet do [4]. An animation tool plays pre-rendered frames or procedural frames in a terminal [40][41]. These are useful, but they treat the artwork as the output of a pipeline. Composition is usually done by shell pipelines, text editors, or manual copy-paste. Dimensions, palettes, styles, frames, and provenance are either implicit or scattered across files and command flags.

That creates a real design gap. If art is a string, then combining two pieces is text concatenation; resizing is a guess; aligning is fragile; color and frame metadata are easy to lose; and a change that should affect one layer can affect every byte. If art is a first-class value, the language can say what it means to overlay, crop, tile, scale, recolor, animate, and render, and can make incompatible compositions explicit rather than accidental.

This paper proposes GlyphScript, a research design for such a language. The central thesis is that a small domain-specific language can give art first-class status without turning the language into a general-purpose programming environment. The design is organized around three trees:

1. **Language tree:** art as a typed cell-grid value; scene and bitmap duality; composition; animation; syntax and semantics.
2. **Provenance tree:** a Git-inspired model of immutable, content-addressed art objects, with porcelain/plumbing separation and a cautious adaptation to creative versioning.
3. **Craft tree:** terminal, Unicode, ANSI, glyph calibration, cell geometry, and diff rendering, which determine whether the language produces good output in real environments.

The contributions of this paper are:

- A minimal formal model of ASCII art as a typed grid of cells, with a clear distinction between scene values and bitmap art values.
- A composition algebra and a syntax sketch that make composition, transformation, animation, and rendering explicit.
- A Git-inspired provenance and reuse model, including a mapping table and a discussion of where Git's assumptions fit creative work and where they do not.
- A rendering architecture that separates art from terminal capabilities and defines quality defaults such as glyph-ink calibration, aspect correction, color fallback, and dithering.
- An evaluation plan covering formal property tests, benchmarks, and a usability study, with explicit threats to validity.

The paper is a design paper and research agenda. It does not report a completed user study or a production implementation. Its claim is that the design is coherent, grounded in prior work, and worth building and evaluating.

**Method note.** Citations support background, prior work, and the technical premises of the design. The formal model, syntax, and evaluation plan are the author's proposals, not empirical findings; they are therefore not cited as if they were established results.

### 1.1 Scope and non-goals

The target is text-art artifacts: static images, animated frames, terminal displays, and possibly data-driven or procedural artwork. The language is not intended to replace image editors, vector graphics tools, or general-purpose programming languages. It is also not intended to be a universal terminal graphics protocol; Sixel, Kitty, and similar pixel protocols are different rendering strategies and are outside the core model [32]. The language can export to other formats, but its native model is the character cell.

Non-goals include: a full font engine; a general-purpose type system; a complete terminal emulator; and a claim that any single glyph ramp is aesthetically optimal. The design should make those choices explicit and portable, not hidden.

## 2. Background and related work

### 2.1 ASCII, ANSI, Unicode, and the terminal cell

ASCII art is defined by the use of printable characters arranged in a text grid so that density, shape, and spacing form an image [1]. The strict historical sense uses the 95 printable ASCII characters; everyday use is broader [1]. ANSI art adds color and cursor movement through terminal escape sequences, which is why it is often described as the colored cousin of ASCII art [1]. Unicode adds block elements, box drawing, and Braille patterns. Braille patterns encode 256 eight-dot patterns in U+2800..U+28FF, giving a 2x4 dot grid per character cell [5]. Block elements and sextant/quadrant characters can represent two, four, or more sub-cell samples per cell, depending on the available glyphs and renderer [7]. These are not merely cosmetic: they change the effective resolution and the visual character of the artwork.

The terminal itself is a cell grid. Each cell has a character, foreground and background color, and attributes such as bold, underline, or reverse video; the grid dimensions and cell aspect ratio depend on the font and terminal [22][32]. Cell dimensions are typically on the order of 8-16 pixels wide and 16-24 pixels tall, but there is no universal standard [32]. Monospace cells are usually taller than they are wide; a source image sampled on a square grid and then displayed in rectangular cells will be stretched vertically unless the row count is corrected [7][34]. The correction factor depends on the font's advance width and line height; one example uses a cell 0.6 em wide and 1.32 em tall, giving an aspect factor of about 0.45 [34]. Other implementations use a roughly 0.6 width/height ratio for monospace typography [30]. There is no strict standard for how monospaced font files communicate metrics, and real-world usage is inconsistent across fonts [31]. Unicode width is also not always unambiguous: some characters are East Asian Ambiguous and may be one or two cells depending on terminal and locale [29]. A language that treats cell coordinates as exact must therefore treat width and font metrics as environment-specific profile parameters, not constants.

A second quality issue is that a character's apparent darkness is not given by its ASCII order. The same glyph can look different in different fonts, sizes, and backgrounds. Researchers and tools have therefore proposed measuring glyph ink coverage: rasterize each candidate glyph in a fixed cell, count the covered pixels or alpha, and sort glyphs by that coverage [33][34][35]. One tutorial describes ink as the fraction of a fixed cell that a glyph's strokes cover, measured by rasterizing the character; it is the quantity used to order glyphs from light to dark [33]. A Python implementation measures coverage by drawing each glyph into a cell as wide as the font's advance and as tall as its ascent plus descent, then taking the mean pixel value [34]. A generator architecture describes ink as covered pixels divided by cell area, measured by real rasterization, and uses it as the only quantity for ordering glyphs [35]. This is a stronger design than relying on a fixed string such as ` .:-=+*#%@`, whose order is a convention, not a measurement.

### 2.2 Existing image-to-ASCII and banner tools

chafa is a command-line utility that converts image data, including animated GIFs, into graphics formats or ANSI/Unicode character art for terminal display [2]. It exposes symbol classes, color modes, dithering, color extraction, color-space choice, font ratio, scaling, and optimization; its default symbol set and font ratio are configurable [2]. img2txt converts images to colored ASCII or text-based files, with width/height, font width/height, brightness, contrast, gamma, dithering, and output formats including ANSI, HTML, SVG, and PostScript [3]. These tools demonstrate that the conversion pipeline is well understood, and they provide practical baselines.

A generator architecture describes a pipeline in which the prompt or source characters become pigments, each glyph's ink is measured, the pigments are sorted into a shade ramp, the image is resampled and tone-adjusted, brightness is quantized onto the ramp, and optional dithering distributes quantization error [35]. The important architectural point is that the pigment half and the image half meet only at quantization; the renderers consume an index grid, so output formats do not diverge [35]. This is a useful model for a language: separate the art value (an index grid or cell grid) from the renderer.

The scipython tutorial makes the calibration argument concretely. It uses a character sequence, converts the image to grayscale, resizes with Lanczos, corrects for the taller-than-wide cell, and maps brightness to a character; with a font option, it chooses the character whose glyph coverage is closest to the cell brightness [34]. It also notes that Unicode upper-half blocks and Braille patterns add finer granularity, and that structure-based ASCII art can follow outlines rather than tones [34]. FIGlet and pyfiglet show the other axis: text to banner art, with fonts, kerning, and smushing [4]. pyfiglet is a full port of FIGlet, supports .flf and .tlf fonts, and preserves FIGlet-like kerning/smushing behavior [4].

The gap is not a lack of conversion algorithms. It is the absence of an integrated model in which the artwork itself is a value with dimensions, composition rules, metadata, and multiple renderings. Existing tools usually consume an image or a string and emit a string; they do not make the artwork inspectable, composable, or versionable as a first-class object [2][3][35].

### 2.3 DSLs, first-class values, and creative coding

A domain-specific language is a language tailored to a particular problem domain; embedded DSLs are implemented as libraries in a host language, while external DSLs have their own syntax [9][10][11]. DSLs can raise abstraction, reduce the surface area users must learn, and make domain rules explicit; they also impose design decisions and can create language fragmentation if overused [9][10][11]. A well-designed DSL has a small surface area, is expressive enough for domain users, and is extensible without invasive changes [9]. DSL design choices are reusable architectural decisions, including how syntax, semantics, and tooling fit together [12]. These arguments apply directly to an art DSL: the domain is small and well understood, but the syntax and semantics must be designed for composition and quality, not just for one-off scripts. DSL usability is not guaranteed by implementation quality; it needs empirical evaluation with domain users and clear tasks [27].

"First-class" is a standard language-design notion: an entity is first-class if it supports the operations generally available to other entities, such as being passed as an argument, returned from a function, and assigned to a variable [36]. A more complete list includes naming, storage, and creation in ordinary contexts. If art is first-class in GlyphScript, an artist can bind a composition to a name, pass it to a function, store it in a collection, combine it with another artwork, and render it later, rather than moving text through a shell.

Visual and dataflow programming are relevant because art is spatial and compositional. Visual programming uses more than one dimension to convey semantics, and dataflow systems make dependencies and values explicit [37]. Inline-compositional visual programming explores a model in which function calls and data values are interleaved, with evaluation replacing available arguments with results; this makes state visible and supports composition [38]. These ideas suggest that GlyphScript could use a pipeline or concatenative surface form, where composing operations is natural and intermediate values are visible. A text-first syntax with a live visual preview can capture some of this without abandoning diffability and scriptability.

Creative coding provides a close precedent. Processing and p5.js use an immediate-mode drawing model: setup and draw, a canvas, drawing primitives, and a loop [18]. Recent creative-coding work explores lifecycle-driven APIs and single-file, URL-addressable programs [19]. This model is powerful for generative and animated work, but it targets pixel canvases and a general graphics API, not the character grid. Image compositing provides another precedent: layers, opacity, and blend modes determine how pixels combine [26]. A character-grid language needs analogous notions of layers and blending, but "opacity" must be expressed through glyph choice, density, or background/foreground color rather than pixel alpha alone. Declarative vector formats such as SVG provide a model for coordinate systems, transforms, and reusable graphics [21]; procedural shaders provide a model for computing color from coordinates, and procedural textures are a related generative practice [20]. Both suggest that GlyphScript can separate authored structure from rasterization.

### 2.4 Git as an analogy, not a straitjacket

Git is a content-addressable filesystem. Its core is a key-value store: content is inserted, and Git returns a unique key used to retrieve it [13]. Objects include blobs (file contents), trees (directory entries naming blobs and other trees), and commits (a tree, parents, metadata, and a message) [13][15]. Commits are immutable; "editing" history creates new commits and moves references [14]. Objects are content-addressed by a cryptographic hash, which enables deduplication and integrity [13][14][16]. References are mutable names pointing to commits or other objects, providing human-readable handles for branches, tags, and HEAD [14][15]. Git also distinguishes high-level porcelain commands from low-level plumbing commands intended for scripting and alternative interfaces [17]. IPFS generalizes the idea into a Merkle DAG of content-addressed objects [42].

This is an attractive analogy for art. An artwork or layer can be an immutable blob; a composition can be a tree of layers and references; a snapshot can be a commit containing the art, the source/parameters, the renderer profile, and a hash; a branch can be a variant; a tag can be a named edition; and a high-level command can hide low-level object operations. Content addressing gives deduplication, integrity, and reproducible references. The porcelain/plumbing split suggests a CLI with convenient commands plus stable low-level operations for scripts and tools.

The analogy has limits. Git is designed for source code and snapshots of files; its diffs are textual and its merge model is code-centric. Artwork differs because the unit of meaning is a cell grid or a scene, and a change can be visually subtle or globally structural. Creative-version-control research finds that creative practitioners use versions as a palette of materials, use low-fidelity captures, and need parallel access to alternatives; they do not always want a linear, code-style history [39]. A Git-like model should therefore support non-linear variants, sketches, and multiple levels of fidelity, and should not force every exploratory step into a commit. The design can borrow immutability, content addressing, deduplication, and a clean high-level/ low-level split while treating history as a creative workspace rather than a software-engineering log.

### 2.5 Terminal rendering and animation

Terminal UI frameworks generally maintain a virtual screen buffer, compare it with the previous frame, and send only changed cells or control sequences; this reduces output and flicker [22]. ncurses does something similar: it accumulates updates and computes a minimal set of operations to mutate the screen from the previous refresh, using terminfo information about the terminal [23]. Python's curses module exposes a virtual screen and `doupdate()` to update the physical screen, and recommends batching window updates before a single update to reduce flicker [24]. Rich's Live display refreshes by default four times per second, with configurable `refresh_per_second`, alternate-screen mode, transient mode, and overflow behavior [25]. These are practical precedents for the renderer/driver split in GlyphScript: the language produces art; a terminal driver decides how much of the screen to update.

Terminal animation is a related field. Approaches include full redraw, differential updates, and double buffering; frame-based animation pre-renders frames; procedural generation computes frames from functions; buffer manipulation maintains a screen grid and updates cells [41]. Frame rates are typically in the 10-60 FPS range depending on complexity and desired smoothness [41]. Asciimation is an interpreter that reads a text file with headers and frames, treating the animation like a flipbook [40]. These tools show that animation is usually frame-oriented or procedural, but they do not provide an art-composition language with typed dimensions and rendering profiles.

### 2.6 Synthesis: the gap

| Need | Prior work | Gap for GlyphScript |
|---|---|---|
| Image-to-ASCII conversion | chafa, img2txt, ascii.im, scipython [2][3][34][35] | Art is output; composition/provenance not first-class |
| Text-to-banner | FIGlet/pyfiglet [4] | Banners only; no general cell-grid composition |
| Glyph calibration | ink-coverage work [33][34][35] | Often a feature, not a language-level quality model |
| DSL design | DSL literature [9][10][11], usability studies [28][43] | Domain-specific but not art-specific; often embedded or external without a cell model |
| First-class values | PL theory [36] | Not usually applied to visual/terminal artifacts |
| Visual/dataflow composition | visual programming [37], inline compositional [38] | Not tied to character grids or terminal rendering |
| Git-style provenance | Git [13][14][15][16][17], IPFS [42] | Code/file centric; creative version-control caveats [39] |
| Terminal rendering | TUI/curses/Rich [22][23][24][25], animation guides [40][41] | Widget/frame tools, not an art DSL with rendering profiles |

The design space is therefore not "how do we convert one more image?" It is "how do we make artwork a durable, composable, inspectable value with a portable rendering contract?"

## 3. Design goals and research questions

### 3.1 Design goals

**G1. Art as a first-class value.** An artwork can be named, passed, stored, combined, and rendered without becoming a raw string in the middle of the process.

**G2. Composition over text munging.** Overlay, alignment, tiling, cropping, scaling, and recoloring should be operations with defined semantics, not shell pipelines.

**G3. Rendering separation.** Pure art should be portable; terminal-specific color, font, width, and capability choices should live in a rendering profile.

**G4. Quality by default.** The language should encourage calibrated glyph ramps, aspect correction, appropriate dithering, and explicit color/portability choices rather than relying on a fixed ASCII ladder.

**G5. Animation and procedure.** Static art, frame sequences, and procedural generation should be first-class, with deterministic behavior and a clear separation between frame content and presentation rate.

**G6. Provenance and reuse.** Snapshots, variants, and shared components should be identifiable, reproducible, and deduplicable, with a model that suits creative work.

**G7. Usable tooling.** A live preview, grid inspection, clear errors, and a diffable text format are part of the language experience, not afterthoughts.

**G8. Scope discipline.** A small DSL with a clear domain should be preferable to a general-purpose language or a sprawling terminal-graphics suite.

### 3.2 Research questions and hypotheses

**RQ1.** Can ASCII art be modeled as a typed value with dimensions and cell semantics without forcing unnecessary restrictions?

**RQ2.** Which composition operations and semantics give useful expressive power while keeping the language small and predictable?

**RQ3.** How should pure art be separated from terminal rendering so that the same artwork can be exported, previewed, and animated across environments?

**RQ4.** Does a Git-inspired content-addressed model improve provenance, reuse, and reproducibility for creative work without imposing inappropriate code-versioning habits?

**RQ5.** Does a text-first DSL with live preview improve usability and composition quality compared with embedded scripting or existing conversion tools?

Hypotheses:

- **H1.** A typed art value reduces composition errors and makes size/alignment failures explicit.
- **H2.** Separating art from rendering improves portability and testability, at the cost of a more complex mental model.
- **H3.** Content-addressed snapshots improve reproducibility and reuse, but creative workflows need variant/sketch concepts beyond a linear commit history.
- **H4.** A text-first DSL with visual preview can be usable for both artists and programmers, though visual editing may remain better for some spatial tasks.

These are hypotheses to test, not findings.

## 4. A model of ASCII art

### 4.1 The cell as the fundamental value

Let `Γ` be a glyph alphabet, including ASCII, Unicode block elements, box-drawing characters, and Braille patterns as needed. Let `S` be a style set containing foreground/background color or palette indices, attributes, and any renderer-specific flags. A cell is a pair `c = (g, s)` with `g ∈ Γ` and `s ∈ S`. An art value is a function from grid coordinates to cells:

`Art(w,h) = C^(w×h)`, where `C = Γ × S`.

This is deliberately simple. A cell is a logical terminal cell, not a set of subpixels. Unicode block and Braille glyphs can carry more visual information than a single ASCII character, but they remain one cell in the model; sub-cell sampling is a rendering concern. The art value can include metadata such as a name, dimensions, and a declared glyph palette, but the core value is the grid. Immutability is important: operations return new art values rather than mutating in place, which makes composition, caching, and content addressing tractable.

A value can be an art grid, a scene, or a film. The language should make these distinctions visible rather than blurring them. An art grid is exact and portable; a scene is editable and parametric; a film is a sequence or function of frames.

### 4.2 Scene and bitmap duality

A **bitmap** is an art grid. A **scene** is a declarative description of shapes, text, groups, and transforms in a coordinate system. Scenes are useful for authoring and composition; bitmaps are useful for exact output, portability, and content addressing. The language should support both, with an explicit conversion:

`Raster: Scene × Profile -> Art`

and

`Render: Art × Profile -> Output`

This separation prevents the common problem where a tool's internal pixel representation is mistaken for the artwork. The same scene can be rasterized at different sizes or with different glyph sets; the same bitmap can be rendered with different color depths or terminal fallbacks.

Rasterization maps a scene to per-cell coverage. For each cell, the renderer computes how much of the cell is covered by the scene, optionally in a color or luminance channel. It then chooses a glyph whose calibrated ink coverage is closest to the target, optionally applying dithering to distribute quantization error. Color can be carried separately by cell style or by foreground/background choices. This is the same general pipeline described by image-to-ASCII tools [2][3] and by calibration work [33]. The generator-architecture account adds a further component-level description [34]. In GlyphScript it is a defined operation on values, not an implementation detail hidden in a converter.

Text is a special case. A text primitive needs a font, size, baseline, spacing, and kerning/smushing policy. FIGlet-style fonts are a good fit for banner-style block letters because they encode glyphs as text patterns and support smushing/kerning [4]. For finer typography, the language would need bitmap font metadata or a font-loading mechanism. Font licensing, portability, and metrics are real constraints; a language should allow built-in fonts and user fonts, and should record which font was used.

### 4.3 Operations and a minimal algebra

A small set of operations can cover a large amount of art:

- `put(A, x, y, c)`, `get(A, x, y)`, `fill(A, c)`.
- `overlay(A, B, anchor, mode)`: place B on A; stacking order matters.
- `under(A, B, anchor, mode)`: equivalent to a different stack order.
- `tile(A, width, height)`, `crop(A, rect)`, `pad(A, width, height, fill)`.
- `scale(A, factor, policy)`: nearest-neighbor, area-average, or another policy; changes dimensions.
- `flip(A, axis)`, `rotate(A, angle)`: rotation on a cell grid is constrained; the language should either restrict angles, rasterize a rotated scene, or require a resampling policy.
- `map_glyph(A, f)`: replace glyphs according to a function or palette.
- `recolor(A, style_map)`: change styles without changing glyphs.
- `stack(layers)`: compose layers with blend/mask semantics.
- `frame(A, timing)` and `film(frames)`: animation values.

Some semantic notes are essential. Overlay with fixed absolute placement and opaque replacement is associative under the right conditions, but it is not commutative: which layer is on top matters. Blend modes make order semantically meaningful, so `overlay` is not a mathematical union. Scale and crop change dimensions; the type system should track that where possible. Rotation should be treated carefully because a cell grid is not rotationally symmetric; a 45-degree rotation is not the same operation as in a pixel canvas without a resampling policy.

A formal presentation could define `overlay` as a partial function with explicit alignment and blending preconditions, and state the laws it intends to satisfy. For example, with opaque replacement and fixed absolute anchors, `overlay(overlay(A,B),C) = overlay(A,overlay(B,C))` when anchors are interpreted consistently; with alpha/blend modes, the law depends on the blend definition. The paper should not overclaim universal laws. The design goal is enough structure to reason about composition and to write property tests.

### 4.4 Types and dimensions

A simple static type system can be:

`Art(w,h)`, `Scene(w,h)`, `Film(n, Art(w,h))`.

Operations that preserve dimensions can be typed directly; operations that change dimensions return new width/height. Overlay can require equal dimensions or an explicit anchor/scale; otherwise it is a type error or a runtime error with a clear message. This is one of the practical benefits of art-as-a-value: incompatible compositions become errors instead of visual surprises.

A full dependent-type system is not necessary for a first prototype. Dynamic dimensions with runtime checks are acceptable; static dimensions can be added later. The important design commitment is that dimensions are part of the value's identity and that operations declare their effect on them. Palette and style capabilities can be tracked separately, because a glyph grid may be renderable in multiple profiles.

### 4.5 Animation

Animation can be represented as `Film(n, Art(w,h))` for a fixed frame sequence, or as a function `Time -> Art` for procedural animation. The former is explicit, diffable, and easy to preview; the latter is compact and supports infinite motion. The language should support both, with conversion between them where useful. Frame rate, loop behavior, easing, and playback timing are presentation concerns, not necessarily part of the art value; a film can be rendered at different rates. This mirrors the distinction between content and presentation that is central to G3.

Temporal quality matters: frames should be coherent, and animation should not shimmer because of unstable dithering or palettes. A language should allow a fixed seed, a fixed ramp, and a fixed profile per film. For live data or generative animation, a provisional/updated frame should be distinguishable from a finalized one, especially when the underlying data is changing.

### 4.6 Rendering profiles

Rendering is an effect from art plus a profile to output. A profile should include:

- target width/height and whether the artwork is contained, covered, or fixed;
- font and cell aspect ratio;
- glyph set/ramp and calibration method;
- color depth: none, 2/8/16/256/24-bit;
- Unicode mode: ASCII, blocks, Braille, sextants, or a custom set;
- dithering policy and seed;
- background/transparency handling;
- terminal capability assumptions and fallback rules.

The renderer should be able to produce plain text, ANSI/Unicode output, and possibly other formats. The same art value can be rendered in multiple profiles. This is the practical answer to the portability problem: the artwork is not tied to one terminal. The profile makes the environment explicit, so a preview and an export can be compared and a fallback can be tested.

Quality defaults should include calibrated glyph ink, aspect correction, linear-light luminance where appropriate, dithering only when it helps, and a clear no-color/ASCII fallback. Calibration is environment-specific: a ramp measured in one font may not be optimal in another, so the profile should record the calibration and allow a fallback order [33][34]. Color and Unicode support vary; Braille and block glyphs may be treated as narrow or wide by different terminals, and ambiguous-width characters can misalign [6][8][29]. A robust design must not assume a single terminal.

## 5. Syntax and language design

### 5.1 Principles

The syntax should be made for ASCII art, not shaped like ASCII art. It should be:

- **Art-first:** nouns and operations should be art concepts (canvas, cell, layer, frame, palette), not generic programming concepts.
- **Concise and composable:** common operations should be short, and pipelines/declarations should read left-to-right or top-to-bottom.
- **Explicit about dimensions and rendering:** the language should not hide size, font, or profile choices.
- **Text-first with visual feedback:** a text format is diffable, scriptable, and versionable; a live preview supplies the visual feedback that text alone lacks.
- **Deterministic and predictable:** the same art and profile should produce the same output; randomness should be explicit and seeded.
- **Extensible but not sprawling:** a small core with libraries for domains (typography, procedural patterns, charts) is better than a large language.

These principles follow general DSL advice: keep the surface area small, design around the domain vocabulary, and be explicit about external versus embedded syntax [9][10][11]. They also respect the first-class-values idea: the syntax should allow art to be named, combined, and returned [36].

### 5.2 A syntax sketch

One plausible declarative surface is:

```
canvas 60x20
  background " "
  ramp " .:-=+*#%@"
  circle 30 10 8 fill "@"
  text "HELLO" 30 10 font "5x7"
render ascii art
```

A pipeline surface for composition might be:

```
art 60x20 =
  canvas
  |> background " "
  |> circle(30,10,8).fill("@")
  |> text("HELLO",30,10).font("5x7")

render ascii art
```

These are sketches, not a final grammar. The declarative form is good for a scene; the pipeline form is good for deriving one artwork from another. A language could support both as surface forms over a shared abstract syntax, similar to the multiple-representation idea in visual/dataflow programming [37][38]. The important semantic commitment is that both forms produce the same kind of art value.

A minimal grammar sketch:

```
program   = canvas, statement*, render?
canvas    = "canvas", INT, "x", INT
statement = "background", STRING
          | "ramp", STRING
          | "circle", NUMBER, NUMBER, NUMBER, "fill", STRING
          | "text", STRING, NUMBER, NUMBER, "font", STRING
          | ...
render    = "render", ("ascii" | "ansi"), "art"
```

This is intentionally small. The language can grow libraries for patterns, typography, and animation without adding every operation to the core grammar. The parser should report errors with source positions and, where possible, a visual indication of the offending region.

### 5.3 Semantics and effects

The core evaluation should be pure: expressions produce art values; effects are explicit. Rendering, file output, and terminal display are effects. This makes it possible to test composition without a terminal, to cache art, and to export the same value in multiple profiles. A simple semantics can define evaluation of expressions to `Art`, `Scene`, or `Film`, with `render` as a separate function. Errors should be typed or checked: dimension mismatches, unknown glyphs/fonts, unsupported profile features, and non-finite parameters should produce clear diagnostics rather than silent corruption.

The language should decide whether art literals are first-class. Allowing a raw art literal (a block of text) is useful for importing existing artwork, but the language's primary syntax should be structural. The literal is data, not the whole language; it can be parsed into an art grid with an explicit width and encoding. This avoids the trap of making the syntax look like the artwork while still supporting practical imports.

### 5.4 Porcelain and plumbing

A Git-like CLI can expose:

- Porcelain: `glyph new`, `draw`, `render`, `export`, `commit`, `log`, `branch`, `diff`.
- Plumbing: `glyph object put/get`, `glyph resolve`, `glyph hash`, low-level object inspection.

The high-level commands should be convenient and stable enough for users; the low-level commands should be scriptable and stable for tools. This mirrors Git's porcelain/plumbing split [17]. The CLI can be shell-like, but the language core should not be shell text munging. The analogy is architectural: a small core, explicit operations, and convenient façades.

## 6. The provenance tree: Git-inspired art objects

### 6.1 Mapping

| Git concept | Art analogy | Purpose |
|---|---|---|
| Blob | Immutable art grid/layer content | Content-addressed storage, deduplication |
| Tree | Composition/layer structure | Named hierarchy of components |
| Commit | Snapshot with art, parameters, renderer profile, provenance | Reproducibility and history |
| Reference/branch | Named variant, edition, or line of work | Non-linear creative exploration |
| Tag | Named release/edition | Stable handles |
| Index/staging | Draft composition pending a snapshot | Workflow without committing every edit |
| Plumbing | Low-level object/store operations | Scriptable tools and alternatives |
| Porcelain | High-level draw/render/export/commit commands | Usable interface |
| Hook | Validation/lint/export policy | Enforce project rules |

A commit should contain more than the art bytes: source text or a reference to it, parameters, seeds, renderer profile, font/calibration information, and the output hash. This makes a snapshot reproducible and auditable. Content addressing can then hash the canonical serialization of the whole snapshot, not just the grid, so equivalent-looking art with different provenance is not conflated. Deduplication can still apply to shared art blobs and layers.

### 6.2 Creative-version-control caveats

Research on creative version control shows that creative practitioners use versions as materials, value low-fidelity captures, and need parallel exploration and confidence to experiment [39]. A model that only supports a linear sequence of code-like commits may mismatch how people work. GlyphScript should therefore support:

- variants and branches as first names, not just technical refs;
- sketches and low-fidelity captures as valid artifacts;
- multiple levels of fidelity (sketch, block-in, final);
- explicit merge/visual conflict resolution for cell grids or scenes;
- metadata that records why a change was made, not just when.

This is not an argument against immutability or content addressing. It is an argument for a richer object model and a history model that fits creative practice. The Git analogy should be treated as a source of architectural ideas, not a mandate.

### 6.3 Evaluation of provenance

Evaluation could ask: Can a user find and compare variants? Can a snapshot be rebuilt from its manifest? Does content addressing reduce storage without confusing users? Do porcelain commands hide enough complexity while plumbing remains useful? What is the cost of hashing/canonicalization for large grids or animations? These are empirical questions, not assumptions.

## 7. Implementation architecture

A reference implementation could have these components:

1. **Lexer/parser:** produces an abstract syntax tree with source locations.
2. **Evaluator:** pure expressions to art/scene/film values; type/runtime checks.
3. **Rasterizer:** scene to per-cell coverage, including shapes, text, transforms, and color/luminance.
4. **Glyph calibration:** measure ink coverage for a font/glyph set; produce a calibrated ramp; record font metrics and environment.
5. **Composer:** overlay, tile, crop, scale, blend, and animation operations.
6. **Renderer:** art plus profile to plain text/ANSI/Unicode; color quantization, dithering, fallback.
7. **Terminal driver:** alternate screen, cursor handling, resize, diff updates, refresh policy; restore on exit.
8. **Storage/provenance:** canonical serialization, content hashes, object store, refs, manifests.
9. **Tooling:** preview/REPL, formatter, linter, visual error reporting, export, package/library support.

Data structures should support dense grids for small art and sparse/delta representations for large or animated art. Animation frames can share layers where possible. Canonical serialization must be deterministic: stable key order, explicit encoding, and a versioned format. Content hashes should be computed over canonical forms so equivalent values hash the same.

The terminal driver should follow established TUI practice: build a frame, compare with the previous frame, send minimal updates, and use the alternate screen where appropriate; TUI guides describe this pattern [22]. curses provides a virtual-screen update model [23][24], and Rich provides a live-display refresh model [25]. A full redraw is acceptable for small static output; for animation, diffing and double buffering reduce flicker and bandwidth. Refresh rate should be chosen from the data/update rate, not maximized: Rich defaults to four refreshes per second, and terminal animation guidance often uses 10-60 FPS depending on complexity [25][41].

For implementation language, a compiled language such as Rust or Go may be attractive for a CLI and performance-critical rasterizer; Python may be faster for prototyping and for leveraging image/numpy libraries. The language design should not be tied to one implementation. A prototype can start in Python, then move the hot path to a compiled language if needed. Libraries for image decoding, numerical sampling, Unicode width, and terminal handling are well established; the distinctive work is the art model, composition semantics, calibration, and tooling.

## 8. Evaluation plan

### 8.1 Research questions and metrics

The evaluation should test the design goals, not just whether the software runs.

- **Expressiveness/composition:** task success on tasks requiring overlay, alignment, tiling, scaling, and animation; composition depth; reuse; errors.
- **Correctness:** deterministic rendering; dimension/alignment errors; round-trip where meaningful; snapshot stability; composition laws where defined.
- **Quality:** blind comparisons against baselines; glyph calibration effects; aspect correction; color/fallback; animation smoothness.
- **Performance:** parse/render time; memory; terminal update volume; animation frame rate; large grids/films.
- **Usability:** effectiveness, efficiency, satisfaction, learnability, retention; compare with embedded scripting and existing tools [28][43].
- **Provenance:** reproducibility, reuse, storage, and ease of finding/comparing variants.

### 8.2 Formal and unit tests

Property-based tests can check invariants: overlay with opaque replacement under fixed anchors should be associative where stated; crop/pad/scale should change dimensions consistently; render should be deterministic for fixed inputs/profiles; invalid compositions should fail clearly; animation frames should be coherent. Snapshot tests can lock layout and output for representative examples. Fuzzing can test parsers, malformed art literals, and profile edge cases. These tests are necessary but not sufficient; they do not measure artistic quality or usability.

### 8.3 Benchmarks and baselines

A task suite could include: a text banner; a geometric motif; a photo-to-ASCII portrait or landscape; a data-driven chart; and a short animation. Baselines could include: manual text editing, a Python script using existing libraries, an image-to-ASCII tool, and an embedded DSL in a host language. Measures could include time to complete, number of errors, lines of code/characters, reuse of components, ability to change one layer without affecting others, and output quality ratings. For animation, measure frame rate, update volume, and perceived smoothness. For quality, use blind randomized comparisons and calibrated ratings; do not rely on a single metric such as SSIM, because art quality is not only pixel fidelity.

### 8.4 User study

A study could recruit artists, programmers, and terminal users; use within- or between-subjects designs; compare GlyphScript with a practical baseline; and measure task completion, time, errors, perceived control, learnability, and satisfaction. Think-aloud protocols and interviews can reveal mental models, especially around dimensions, layers, and rendering. The DSL evaluation literature cautions that DSL usability claims often lack systematic validation; it recommends experimental evaluation with domain users and clear task designs [28][43]. A well-designed study should pre-register hypotheses and analyses, include a realistic baseline, and report both quantitative and qualitative results. Ethical review and informed consent are required.

### 8.5 Threats to validity

Font and terminal differences affect output and usability; a study on one terminal/font may not generalize. Artistic quality is subjective; raters and tasks must be carefully designed. Participants may be biased toward familiarity with text scripting. Performance measurements depend on hardware and implementation. The design's scope may favor some tasks over others. These threats should be addressed with multiple environments, balanced task designs, and transparent reporting.

## 9. Discussion and future work

The central claim is that ASCII art benefits from being a first-class value more than from another conversion algorithm. A language can make composition explicit, make rendering environmental, and make provenance possible. The Git analogy is useful for immutable objects, content addressing, deduplication, and a porcelain/plumbing CLI, but it must be adapted to creative work that needs variants, sketches, and non-linear exploration. The craft tree is not secondary: glyph calibration, cell geometry, Unicode/ANSI capabilities, and diff rendering determine whether the design produces beautiful, portable work.

Future work includes a reference implementation, a formal semantics for composition and animation, a visual editing frontend that preserves the text model, a library of motifs/fonts, and longitudinal use in creative and terminal-tool workflows. A visual editor could be a frontend over the same art values, not a competing model. Live data/TUI applications could use the rendering profile and diff driver, but that is an application, not the core language.

Risks include syntax lock-in, overclaiming portability, font/license constraints, accessibility and color-vision issues, performance for large grids/films, and the temptation to build a general-purpose language. The design should keep a small core, explicit profiles, and strong fallbacks.

## 10. Conclusion

ASCII art has a mature visual language and a strong set of conversion tools, but its workflows usually treat art as output. GlyphScript proposes a small domain-specific language in which art is a first-class value: a typed cell grid, with scene and bitmap forms, composition operations, animation, rendering profiles, and Git-inspired provenance. The three trees—language, provenance, and craft—mutually inform the design. The language tree gives art structure and semantics; the provenance tree gives it reproducibility and reuse; the craft tree gives it quality across real terminals. The next step is a reference implementation and a disciplined evaluation, not another one-off converter.

## Sources

[1] https://en.wikipedia.org/wiki/ASCII_art — ASCII art - Wikipedia
[2] https://manpages.debian.org/bookworm/chafa/chafa.1.en.html — chafa(1) - chafa - Debian bookworm
[3] https://manpages.debian.org/unstable/caca-utils/img2txt.1.en.html — img2txt(1) - caca-utils - Debian unstable
[4] https://pypi.org/project/pyfiglet — pyfiglet - PyPI
[5] https://unicode.org/versions/Unicode18.0.0/core-spec/chapter-21 — Unicode 18.0.0 Chapter 21 - Notational Systems
[6] https://code.visualstudio.com/docs/terminal/appearance — VS Code Terminal Appearance
[7] https://blog.openreplay.com/ascii-art-browser-terminal — ASCII Art in the Browser and Terminal
[8] https://wiki.archlinux.org/title/Color_output_in_console — Color output in console - ArchWiki
[9] https://dl.acm.org/doi/pdf/10.1145/1989748.1989750 — DSL for the Uninitiated
[10] https://en.wikipedia.org/wiki/Domain-specific_language — Domain-specific language - Wikipedia
[11] https://eprints.cs.univie.ac.at/2327/1/eplop09-DSL-AD.pdf — Reusable Architectural Decisions for DSL Design
[12] https://apps.dtic.mil/sti/pdfs/AD1069638.pdf — SIRIUS: A Toolset for Building First-Class Domain-Specific Languages
[13] https://git-scm.com/book/en/v2/Git-Internals-Git-Objects — Git Internals - Git Objects
[14] https://missing.csail.mit.edu/2026/version-control — Version Control and Git - MIT
[15] https://git-scm.com/docs/gitdatamodel — Git data model - Git docs
[16] https://www.cs.princeton.edu/courses/archive/fall23/cos316/notes/Content%20Addressable%20Storage%20&%20Git.pdf — Content Addressable Storage & Git
[17] https://git-scm.com/book/en/v2/Git-Internals-Plumbing-and-Porcelain — Git Internals - Plumbing and Porcelain
[18] https://p5js.org/reference — p5.js Reference
[19] https://papers.aesthetic.computer/piece-api-26-arxiv.pdf — From setup() to boot(): Processing at the Core of the Piece API
[20] https://math.hws.edu/graphicsbook/c7/s3.html — Introduction to Computer Graphics - Textures
[21] https://www.w3.org/TR/SVG2 — Scalable Vector Graphics (SVG) 2
[22] https://gist.github.com/MangaD/cd8b8ab9b4f119ac5214fa4f3424ccd7 — The Complete Guide to Terminal User Interfaces (TUIs)
[23] https://manpages.debian.org/testing/ncurses-doc/ncurses.3ncurses.en.html — ncurses(3ncurses) - ncurses-doc
[24] https://docs.python.org/3/library/curses.html — curses — Terminal handling for character-cell displays
[25] https://github.com/Textualize/rich/blob/main/docs/source/live.rst — Rich Live Display documentation
[26] https://helpx.adobe.com/photoshop/desktop/create-manage-layers/apply-layer-effects/set-layer-opacity-and-blending-modes.html — Set layer opacity and blending modes in Photoshop
[27] https://hal.science/hal-03168615/document — Usability Evaluation of Domain-Specific Languages
[28] http://dl.acm.org/doi/pdf/10.1145/2089155.2089170?download=true — Quality in Use of Domain-Specific Languages: a Case Study
[29] https://wcwidth.readthedocs.io/en/latest/intro.html — Introduction - wcwidth documentation
[30] https://github.com/shaneholloman/ascii-motion/blob/main/docs/TYPOGRAPHY_IMPLEMENTATION.md — ascii-motion Typography Implementation
[31] http://st.suckless.org/patches/fontmetrics — fontmetrics - st - suckless.org
[32] https://github.com/turbofish-pk/linux-graphics-stack-book/blob/main/chapters/part-12-terminal-graphics/ch43-terminal-pixel-protocols.md — Chapter 43: Terminal Pixel Protocols
[33] https://jpcasabianca.com/journal/ascii-art-renderer-glyph-density — ASCII Art Renderer: Calibrate Glyph Density
[34] https://scipython.com/blog/ascii-art — ASCII art - scipython.com
[35] https://www.ascii.im/docs — ascii.im Docs: Architecture, Pipeline and API Reference
[36] https://en.wikipedia.org/wiki/First-class_citizen — First-class citizen - Wikipedia
[37] https://homepages.ecs.vuw.ac.nz/~elvis/db/references/burnett99visual.pdf — Visual Programming
[38] https://dl.acm.org/doi/fullHtml/10.1145/3660829.3660841 — In-Line Compositional Visual Programming
[39] https://www.ssterman.web.illinois.edu/assets/pdfs/towards_creative_version_control.pdf — Towards Creative Version Control
[40] https://github.com/octobanana/asciimation — Asciimation
[41] https://itsjohnnie.github.io/playground/ascii/terminal-animation.html — Terminal animation guide
[42] https://arxiv.org/html/1407.3561 — IPFS - Content Addressed, Versioned, P2P File System
[43] https://dl.acm.org/doi/10.1016/j.scico.2026.103533 — An empirical evaluation of a domain-specific language for maintenance scheduling optimization
