---
id: 9kq6l
date: 2026-08-05
status: decided
supersedes: []
related: []
---
- **The beads passive-export relpath list (`.beads/issues.jsonl`,
  `.beads/interactions.jsonl`) is canonicalized into a plain text file, not
  left as three independent hardcoded copies (2026-08-05, lode-do3q).**
  Discovered mid-review of lode-qg6g, which added the third copy: the same
  two-path list was hardcoded independently in `scripts/worktree-gc-classify.sh`'s
  `wt_provably_clean()` dirty-tree guard (a git pathspec `:(exclude)` pair —
  the code lode-9owc had already moved out of `SKILL.md` into this script by
  the time this ticket was picked up, so the ticket's original `SKILL.md:1293`
  citation is stale; the script is now the live location), the `Stop` hook's
  command string in `.claude/settings.json`, and
  `tests/test_land_lock.py`'s `_STALL_HOOK_SCAN_EXCLUDED_RELPATHS` Python set.
  Three files, three syntaxes (bash pathspec, JSON-embedded shell, Python),
  with nothing keeping them in sync — a fourth candidate already exists and is
  live rather than hypothetical (`.beads/config.yaml`'s `events-export`,
  currently `false`, would add `.beads/events.jsonl`).

  **Decision: canonicalize**, rejecting the WONTFIX the ticket flagged as a
  live possibility. The ticket's own text argued a shared *code* artifact
  couldn't span all three languages — true, but the actual content that
  drifts is not code, it's a two-line list of relpaths, and a plain
  newline-delimited text file is readable natively by both consumers that
  matter (`bash`'s `read`/`mapfile`, Python's `.read_text().splitlines()`).
  The third consumer, the `Stop` hook, was the one genuine obstacle — a JSON
  string can't `source` a file — but this repo's own `settings.json` already
  established the fix for exactly this shape: every other hook in the file
  (`bd-deps-blocks-guard.sh`, `gh-write-guard.sh`, `sha-fabrication-guard.sh`)
  shells out to a script under `scripts/` rather than inlining logic in the
  JSON string. Applying that same pattern here — extracting the hook's one
  line of logic into `scripts/discard-beads-passive-export-churn.sh`, which
  itself reads the canonical list — removed the obstacle rather than forcing
  an abstraction across it.

  **Mechanism:** `scripts/beads-passive-exports.txt` (one relpath per line)
  is now the single canonical copy. `scripts/worktree-gc-classify.sh`'s
  `wt_provably_clean()` reads it to build its `:(exclude)` pathspec list;
  `scripts/discard-beads-passive-export-churn.sh` (new, called from the
  `Stop` hook) reads it to build its `git checkout HEAD --` argument list;
  `tests/test_land_lock.py`'s `_STALL_HOOK_SCAN_EXCLUDED_RELPATHS` reads it
  directly into the set. **Adding** a passive export is now a one-file edit.
  No behaviour changed at any of the three sites — each still excludes exactly
  the same two relpaths it did before, verified by building the pathspec list
  standalone and diffing it against the retired literals.

  **Scope, stated precisely so the next reader is not misled:** what is
  canonical is the *exclusion-list* trio above, not every mention of these
  paths in the repo. A separate cluster still names `.beads/issues.jsonl`
  literally, under a different verb (`git restore --staged --worktree`, i.e.
  *unstage before merging*, not *exclude from a judgment*) and naming only the
  one path: `scripts/land-merge-one.sh`, the executable bash blocks in
  `.claude/skills/land/SKILL.md` and `.claude/skills/release/SKILL.md`, and the
  command-string allowlist entry in `tests/test_assert_main_checkout.py`. So a
  *rename* is NOT yet a one-file edit. Bringing that cluster on is deliberately
  left out of scope here — it is a different operation with a different failure
  mode — and is filed separately.

  **What canonicalizing cost, since it is not free.** It replaced three
  self-contained literals with an indirection chain
  (`settings.json` → script → data file) in which every link swallows its own
  errors: the `Stop` hook ends in `; true` and its script always exits 0. That
  is right for best-effort hygiene, but it means a rename or deletion anywhere
  along the chain leaves the hook a permanent no-op with nothing red — a
  failure mode the inline copies could not have had. Two mitigations, both
  added during technical review rather than left to the next incident:
  `scripts/worktree-gc-classify.sh` is a *gate*, so it fails LOUD (exit 2) on
  an unreadable or empty list instead of degrading to an empty exclude set,
  which would silently invert lode-bns3; and `tests/test_beads_passive_exports.py`
  pins the whole chain — the list is non-empty and well-formed, the `Stop` hook
  still names an existing executable script, both bash consumers still read the
  canonical file, and no consumer has re-inlined a literal copy.
