# GlyphScript Provenance Specification (Prerequisite)

Status: prerequisite for M3. This is a Git-inspired design, not a claim that Git is the right model for every creative workflow.

Companion: `../glyphscript_research_paper.md`, sections 2.4 and 6.

## 1. Purpose

Provide immutable, content-addressed storage for art snapshots so that work can be reproduced, compared, reused, and deduplicated. The model should fit creative practice: variants, sketches, fidelity levels, and non-linear exploration.

## 2. Design principles

- **Immutable objects.** Art content is never edited in place; a change creates a new object.
- **Content addressing.** Object IDs are hashes of canonical content.
- **Deduplication.** Identical art/layer content can be stored once.
- **Explicit provenance.** A commit records source, parameters, profile, font/calibration, and output metadata.
- **Creative workflow.** Branches/variants and fidelity metadata are first-class; not every exploratory step is a commit.
- **Porcelain/plumbing.** High-level commands for users; stable low-level commands for tools.

## 3. Object model

### 3.1 Blob

A blob stores immutable content: an art grid, a layer, or a serialized fragment.

Canonical header:

```text
glyph-blob-v1\n
<length>\n
<bytes>
```

The object ID is SHA-256 over the canonical payload or the full header, depending on the chosen convention. The convention must be fixed and documented. Recommended: hash the canonical payload, store the header separately for integrity.

### 3.2 Tree

A tree is an ordered set of entries mapping names to object IDs and modes.

Entry:

```json
{"mode": "blob", "name": "art", "object": "<sha256>"}
{"mode": "tree", "name": "layers", "object": "<sha256>"}
```

Trees give composition structure and named hierarchy. Ordering must be deterministic for hashing.

### 3.3 Commit

A commit is an immutable snapshot.

```json
{
  "format": "glyph-commit",
  "version": 1,
  "tree": "<sha256>",
  "parents": ["<sha256>"],
  "message": "short description",
  "author": "name <email>",
  "timestamp": "ISO-8601",
  "source": {"path": "examples/basic.gs", "sha256": "<sha256>"},
  "parameters": {},
  "profile": {"sha256": "<sha256>"},
  "calibration": {"sha256": "<sha256>"},
  "output_sha256": "<sha256>",
  "tool": {"name": "glyphscript", "version": "0.0.1"}
}
```

Parents may be empty for the first commit. Multiple parents imply a merge; merge is out of scope for v0, but the field should exist for later work.

### 3.4 Ref and index

A ref is a mutable name pointing to a commit or tag:

- `refs/heads/main`
- `refs/heads/variant-name`
- `refs/tags/v1`
- `HEAD`

The index/staging area records pending changes: source, profile, parameters, and intended tree. A commit promotes the index into immutable objects and a new commit.

## 4. Store layout

Proposed:

```text
.glyph/
  config
  index
  objects/
    ab/<sha256-38>
  refs/
    heads/
      main
    tags/
  logs/
    HEAD
```

Object path uses the first two hex characters as a directory. Loose objects are sufficient for v0; packfiles are a later optimization.

## 5. Canonical serialization and hashing

- Use UTF-8 and explicit line endings.
- Use stable JSON key ordering (e.g. sorted keys) or a documented binary format.
- Include format/version headers.
- Hash canonical bytes with SHA-256.
- Avoid absolute paths and timestamps inside content-addressed blobs unless they are part of the intended content.
- Commit timestamps are metadata, not part of the art blob; reproducibility should not depend on them.
- Record tool/version and font/calibration hashes.

Determinism test: encoding the same semantic value twice must produce identical canonical bytes and the same hash.

## 6. Commands

### Porcelain

- `glyph init` — create `.glyph`, default ref, config.
- `glyph status` — compare index, worktree, and HEAD.
- `glyph add FILE` — stage source/profile/parameters.
- `glyph commit -m "message"` — write objects, tree, commit, move ref.
- `glyph log` — show commit history.
- `glyph diff` — show source/semantic/output differences.
- `glyph show COMMIT` — show tree/manifest/summary.
- `glyph render COMMIT --profile ascii` — render a committed snapshot.
- `glyph verify COMMIT` — check object graph, hashes, and rebuild output.
- `glyph tag NAME COMMIT` — create a tag ref.
- `glyph branch NAME [COMMIT]` — create/list/switch variants.

### Plumbing

- `glyph object put CONTENT`
- `glyph object get OBJECT`
- `glyph object hash CONTENT`
- `glyph ls-tree TREE`
- `glyph rev-parse REF`
- `glyph mktree ENTRIES`
- `glyph commit-tree TREE PARENTS... -m MESSAGE`

Plumbing commands should be stable and scriptable. Porcelain may change affordances, but low-level IDs and behavior should remain predictable.

## 7. Workflow semantics

1. Edit source.
2. `glyph add` stages the source and any profile/parameter changes.
3. `glyph commit` writes the art/blobs, tree, manifest, and commit.
4. The current ref moves to the new commit.
5. `glyph log` shows history.
6. `glyph render` can render a commit without checking out the worktree.
7. `glyph verify` rebuilds and compares the output hash.

A commit should be reproducible from its manifest plus the immutable objects. If the source is not stored, the commit must record enough source or a source blob hash to rebuild.

## 8. Creative workflow support

- **Variants/branches:** named refs for alternative directions.
- **Sketches:** low-fidelity artifacts are valid commits or staged snapshots.
- **Fidelity:** metadata such as `sketch`, `blockin`, `final`.
- **Provenance metadata:** a `why`/note field should record intent, not only timestamps.
- **Non-linear history:** refs can point to non-linear commits; the UI/CLI should expose variants without forcing a linear narrative.
- **Merge:** not implemented in v0. Conflicts should be explicit. A future merge needs a cell/scene merge policy and tests.

## 9. Reproducibility

A rebuild should require:

- the commit/tree/objects;
- the source blob or a stored source;
- the exact renderer profile;
- the font/calibration hash or font assets;
- tool/version information.

The rebuild command should compare canonical art/output hashes, not rely on terminal state or workspace files.

## 10. Tests

- Hash stability across processes and serializers.
- Deterministic canonicalization (key order, line endings).
- Blob deduplication.
- Tree ordering and hashing.
- Commit parent/graph behavior.
- Ref movement and branch/variant creation.
- Index staging and commit promotion.
- Corruption detection: missing object, bad hash, malformed header.
- Rebuild from a clean workspace.
- Verify that a commit can be rendered without the original working tree.
- Ensure no absolute paths or timestamps are required for content hashes.

## 11. Open questions

- Hash canonical payload or full header?
- How are large grids and animations stored: dense blobs, sparse deltas, or frame references?
- What is the merge policy for cell grids and scenes?
- How should signed commits or provenance attestations work?
- Should sketches be separate object types or metadata on commits?
