# M3 Provenance Slice: Implemented

Status: M3 is implemented. The content-addressed object store, commits, refs,
staging index, porcelain/plumbing commands, rebuild/verify, and branch/checkout
are covered by 136 passing tests (`make test`).

Companion: `PROVENANCE_SPEC.md`, `EXECUTION_PLAN.md`, and
`../src/glyphscript/store.py`.

## 1. What exists now

A `.glyph/` store in each workspace:

```text
.glyph/
  config
  index
  HEAD
  logs/HEAD
  objects/aa/<sha256-38>
  refs/heads/main
  refs/tags/...
```

Objects are immutable and content-addressed:

- **blob** — canonical JSON for a source file, profile, evaluated art, manifest,
  or generic file. Object ID is SHA-256 of the canonical payload.
- **tree** — ordered entries `{mode, name, object}`; IDs are content-addressed.
- **commit** — tree, parents, message, author, timestamp, source path/hash/blob,
  parameters, profile hash, calibration hash, output hash, and tool metadata.

The object file format is a small header (`glyph-object-v1`, type, length) plus
the raw payload. Reading an object re-hashes the payload and rejects corruption.

A commit written by `commit` contains the staged source, the evaluated art
(`art.json`), a manifest (`manifest.json`), and any staged profile. The manifest
records source path/raw hash, profile hash, calibration hash, and output hash.
The output hash is the evaluated art object ID, so a rebuild compares canonical
art, not terminal state.

## 2. Workflow

```text
mkdir demo && cd demo
PYTHONPATH=src python3 -m glyphscript init
printf 'canvas 8 4\nbackground " "\nrect 1 1 4 2 "#"\nrender ascii\n' > a.gs
glyph add a.gs
glyph status
glyph commit -m "first block"
glyph log
glyph verify
glyph commit-render
```

Commands:

| Command | Purpose |
| --- | --- |
| `init [DIR]` | create `.glyph`, config, HEAD, empty index |
| `add FILE...` | stage files; `.gs` becomes a source blob, valid profiles become profile blobs |
| `commit -m MSG` | write objects/tree/commit, update the current branch, reset the index |
| `log [--limit N]` | show commits from HEAD backwards |
| `show [OID]` | show a commit/tree/blob or resolve a ref |
| `status` | compare index, HEAD tree, and worktree; report untracked `.gs` files |
| `diff [--cached] [OID]` | unified diff of worktree (or index) against a commit |
| `verify [OID]` | check object hashes/tree entries, rebuild the art, compare hashes |
| `commit-render [OID] [--profile FILE]` | render a committed snapshot without the worktree |
| `tag NAME [OID]` | create `refs/tags/NAME` |
| `branch NAME [OID]` | create `refs/heads/NAME` |
| `checkout NAME` | restore tree files, switch HEAD/branch, reset index |
| `object put FILE` / `object get OID` / `object hash FILE` | blob plumbing |
| `ls-tree TREE` | list tree entries (accepts a commit or tree) |
| `rev-parse REF` | resolve a branch, tag, HEAD, or object ID |
| `mktree FILE` | build a tree from JSON entries |
| `commit-tree TREE [PARENT...] -m MSG` | create a commit object without moving a ref |

Example with a profile and a branch:

```text
glyph add a.gs profile.json
glyph commit -m "anime block"
glyph branch feature
glyph checkout feature
# edit a.gs, then:
glyph add a.gs
glyph commit -m "feature variant"
glyph verify
glyph checkout main
glyph verify
```

`checkout` restores tracked flat files, switches HEAD to the branch (or detaches
for a tag/commit), and rebuilds the index from the target commit. It does not
do three-way merges or conflict detection.

## 3. Semantics worth knowing

- `commit` requires exactly one staged `.gs` file; profiles may be staged alongside
  it. Non-script JSON is stored as a generic file blob unless it validates as a
  profile, in which case it is stored as a profile blob.
- If no profile is staged, the default ASCII profile is used and stored in the
  commit's `profile_sha256`.
- Commit timestamps are metadata. Object IDs for blobs/trees/commits are hashes
  of canonical JSON. The same source, profile, tree, parent, message, author,
  and timestamp produce the same commit ID; identical blobs are deduplicated.
- `verify` validates every tree entry, checks the source blob matches the tree,
  rebuilds from the stored source with the stored profile, and compares the
  rebuilt art hash with the commit/output/manifest hashes.
- `commit-render` reads source/profile from the commit, so it works from a store
  alone (no worktree files required).
- `logs/HEAD` records `old new message` lines for each committed update.

## 4. Tests

`tests/test_store.py` covers init/status/lifecycle, corruption and missing
object detection, clean-workspace rebuild, branches/checkout, deterministic
object IDs and blob deduplication, index/worktree changes, profile commits,
plumbing objects/trees/commits, and the CLI workflow. The full suite passes
136 tests.

## 5. Limitations

- Loose objects only; no packfiles, compression, or garbage collection.
- No merge, rebase, or conflict resolution.
- No signed commits or provenance attestations.
- No partial/index v2 semantics; the index is a flat list of staged paths.
- `checkout` restores flat files and does not detect renames or handle conflicts.
- `commit-tree` creates commit objects but does not move refs or write logs.
- Calibration is a recorded placeholder hash; no calibration measurement is run
  during commits yet.
