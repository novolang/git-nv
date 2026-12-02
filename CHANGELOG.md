# Changelog

All notable changes to git-nv are recorded here. The format is
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
package follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
with the pre-1.0 rule that a breaking change bumps the MINOR number.

## 0.1.2 — 2026-12-02

### Changed

- Internal: `gitwork.find_flat` calls `list.binary_search_by` in place of a hand-written loop. The flat entries are sorted by path and hold each path once, so the answer is that of the loop. No public signature and no answer changed.

### Known

- `tests/gitwork_edge_tests.nv` case "the same size and the same time but other content" fails on about one run in five, with or without this release: the test sets a file's mtime and then asks git for the status, and the answer depends on the second boundary the run crosses.

This release requires novo 0.26.10 or later.

## 0.1.1 — 2026-11-29

### Changed

- The private `hex_val` of `gitwire` is `ascii.hex_value`, 9 lines.  No signature or answer of the package changed.
- The toolchain floor is 0.26.3, the release that has these calls.

## 0.1.0 — 2026-10-30

Every function is implemented, and each answer is compared with the `git`
program in the tests.

- The object, pack, ref and index modules, and the ignore grammar and the blob
  diff, are git-core-nv's. This package depends on `git-core-nv ^0.1.0` and
  no longer carries copies. `gitignore` and `gitdiff` replace the names that
  were in `gitwork`: `parse_gitignore`, `gitignore_matches`,
  `gitignore_reason`, `diff_blobs`, `similarity` and `paths_to_rehash`.
- `flate-nv` moves to `^0.1.0`.

Changes to the signatures:

- `GitRepo` gains `common_dir`, the directory that holds the objects and the
  shared refs. It is `git_dir` except in a linked worktree.
- `GitPackFile` gains `index_bytes`, the bytes of the `.idx`.
- `GitRepoFault` gains `GitBadRefName` and `GitCorruptIndex`.
- `discover`, `open_from`, `status` and `is_clean` declare `[fs, io]`: they read
  `GIT_CEILING_DIRECTORIES`, and `status` opens a checked-out submodule.
  `blame` declares `[fs, io]` for the same reason.
- `ls_refs`, `fetch` and `capabilities` declare `[io, net, time, async]`, the
  row of the standard library's HTTP client.

Behaviour the interface left open, now fixed:

- A repository is found by climbing to the root or to a directory named in
  `GIT_CEILING_DIRECTORIES`. The standard library reports no device number, so a
  change of filesystem does not stop the climb.
- `status` compares the size, the mode and the modification time of a file with
  the index, and reads the file when they differ or the index is no older than
  the file. The standard library reports no inode, owner or change time.
- A file that was replaced by a directory is deleted. A submodule is modified
  when the HEAD of its checked-out repository is not the commit the index names.
- `untracked` answers the untracked files in the order git lists them, and a
  directory that holds another repository as one entry ending in a slash.
- Renames pair identical files first, preferring the same name, and the rest by
  similarity, best first.
- `log` takes the commit with the latest committer time next, and the earlier
  one found first when two are equal, as git does.
- `blame` follows a line to the first parent that holds it, and a file through a
  rename of at least the default similarity.

Known differences from git:

- The SHA-1 is the plain one, not the collision-detecting variant.
- The index timestamp is compared in whole seconds.
- Content filters, `core.excludesFile` and `.gitattributes` are not read.

This release requires novo 0.23.0 or later.

## 0.0.5 — 2026-10-28

The dependency requirement is raised: `flate-nv` from ^0.0.2 to ^0.0.4.  The newest version of each builds with no migration warning under the 0.22.0 compiler, and the older one drew E2050, E2052 or E2055 warnings into this package's build.  No signature and no behaviour changed.

## 0.0.4 — 2026-10-25

A file that names a sibling module's type, function or constant now has the `use` line for that module (E2033, E2003).  No signature and no behaviour changed.

## 0.0.3 — 2026-09-28

The dependency ranges move to the dependencies' current releases.  A
pre-1.0 caret range admits only the release it names, so the old
ranges held this package on interface releases, and a program could
not take this package beside those packages' current releases.  No
signature in this package changed.

- diff-nv: `^0.0.1` to `^0.1.0`.

## 0.0.2 — 2026-09-15

README rewritten to the package README style guide (docs/writing-a-readme.md); no change to the interface.

## 0.0.1 — 2026-09-11

The **interface**: every signature and every effect row, and no bodies.
`stability = "draft"`, and the release is recorded `implemented = false`.

### Added

- `gitobj` — the four object types to and from bytes, ids under SHA-1 or
  SHA-256 with the algorithm carried on every id, names and messages as
  ranges into the caller's bytes, and git's tree order published as a
  predicate.
- `gitpack` — `GitPackStep`, the ask-and-answer pack reader; the pack
  index with its fanout kept; the offset-delta base encoding on its own;
  and the two bounds a pack from a stranger needs.
- `gitref` — `check_ref_format` answering every rule a name breaks,
  `packed-refs` with its capabilities, and the loose-beats-packed merge
  with the empty-file tombstone.
- `gitindex` — the index file at versions 2, 3 and 4, the `stat` cache
  `status` runs on, the racy-clean rule, and conflicts as stages.
- `gitrepo` — discovery through a `gitdir:` file, the object store over
  loose objects, packs and alternates, refs, `HEAD`, and a paginated
  history walk.
- `gitwork` — status as two independent comparisons per path, the
  `.gitignore` grammar with its three rules a glob does not have, diff
  over diff-nv with rename detection, and a bounded blame.
- `gitwire` — protocol v2's `ls-refs` and `fetch` over HTTPS, the
  `pkt-line` codec as a pure feed-and-drain, and the side-band channel
  check.

### Known

- **`GitPackStep` is the load-bearing interface**, and a packfile leaves
  no other shape: the core asks for a byte range and the host answers.
- **`git-core-nv` earns a row.** Four of the seven modules are `[]`
  already; the README names exactly what would move.
- **The subprocess table is in the README**: which `gitwire` and
  `gitrepo` call replaces each `git` invocation `novo pkg add` spawns
  today, and the three things that buys.
- **Push, SSH, merge, `.git/config` and credential helpers are absent**,
  each with its reason.
- **The SHA-1 is the plain one, not SHA-1DC**, which differs from git on
  crafted collisions and nothing else.
- **A toolchain defect was filed on the way**: a wrapper that returns
  another module's `?Int` lowers the callee's unboxed result as a
  pointer and the IR fails to verify.
- **No device claim.** `Bytes`, `Str` and `Result` are throughout.
- **Three dependencies**, all `core`: crypto-nv, flate-nv, diff-nv.

### Design notes

- The `git-core-nv` split was published as a separate `core` package
  rather than spelled inside this one. The alternative — `layer =
  "core"` with `host_modules = ["gitrepo", "gitwork", "gitwire"]` —
  would also have worked, and would have moved this package's cell on
  the Orbit map away from where the must-have plan put it.
- Replacing the `git` subprocess buys three things beyond removing a
  dependency on a program being installed. `ls_refs` takes a ref
  prefix, so resolving one tag out of a repository with fifty thousand
  refs stops downloading all fifty thousand. The errors become values
  with a status number on them, so a 404 and a 401 lead to different
  messages rather than both being "git clone failed". And the resolver
  stops shelling out, which makes it usable from a program that has no
  shell.
- `gitwork` holds functions that perform no input or output beside
  functions that read files. The `host` layer permits that, and the
  git-core-nv split separates them.
