# GlyphScript Open Questions

Status: prerequisite tracker. These are decisions needed before or during implementation.

## Language

1. v0 syntax: single scene with layers, or named layers from the start?
2. Should a raw art literal be allowed for importing existing artwork?
3. Exact circle fill rule: cell centers, distance, or another raster rule.
4. Text clipping: warn and clip, or error?
5. Are composition operations in v0 syntax or API only?
6. What built-in fonts are mandatory? Is a 3x5 font enough for v0?
7. How should fonts be identified and recorded for provenance?

## Provenance

1. Hash the canonical payload or the full object header?
2. Dense blobs, sparse deltas, or frame references for large/animations?
3. Merge policy for cell grids/scenes, or explicitly defer?
4. Are sketches separate object types or metadata on commits?
5. How should branches/variants be exposed in the CLI?
6. Signed commits/attestations: in scope or later?
7. Large-file storage or external storage: later?

## Craft

1. Mandatory terminal/font targets for v0.
2. Default handling for ambiguous-width characters.
3. Calibration per font, per terminal, or both.
4. Default animation frame rate and loop policy.
5. Diff granularity: cell-level or region-level.
6. Which color depths are required: 16, 256, or truecolor?

## Evaluation

1. Participants: artists, programmers, terminal users, or mixed?
2. Baselines: manual text editing, scripting, image-to-ASCII, embedded DSL?
3. Primary quality metrics: blind preference, task success, calibration effect?
4. How to handle subjective art quality without overclaiming?
5. Pilot size and stopping criteria.

## Process

1. Who owns decisions when open questions conflict?
2. How often should the paper and execution docs be updated?
3. What counts as a milestone release?
