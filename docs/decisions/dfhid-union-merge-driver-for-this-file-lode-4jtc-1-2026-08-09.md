---
id: dfhid
date: 2026-08-09
status: decided
supersedes: []
related: []
---
- **Union merge driver for this file (`lode-4jtc.1`, 2026-08-09).** Every branch that records a
  decision appends at EOF, so any two concurrent branches conflict here BY CONSTRUCTION, independent
  of content. Measured by replaying every merge in history that touches this file with `git
  merge-tree --write-tree --name-only`: 66 merges touch it, 23 (35%) genuinely conflict on it; the
  rate tripled from 15% in July to 48% in the first nine days of August. A committed root
  `.gitattributes` now declares `docs/decisions.md merge=union` — git's built-in `union` merge
  driver, which needs no per-machine `merge.union.driver` entry in `.git/config` anywhere, so the
  committed file is sufficient on its own and travels on the git wire exactly like code. Verified
  lossless against a real conflicting merge from history (`b63ce7e`, `land/lode-d7pm` vs
  `origin/trunk`): all lines either side added survive, zero pre-existing base lines dropped, no
  conflict markers left behind — and it cannot fail
  [`scripts/check-decisions-no-silent-rewrite.sh`](../../scripts/check-decisions-no-silent-rewrite.sh)
  (which fires only when a pre-existing non-blank line disappears; a union merge is structurally
  incapable of removing a line) or
  [`tests/test_decisions_supersession_markers.py`](../../tests/test_decisions_supersession_markers.py)'s
  marker-shape scans (union merges at hunk granularity, so a marker cannot be split across sides). A
  gate, [`tests/test_decisions_union_merge_driver.py`](../../tests/test_decisions_union_merge_driver.py),
  proves the driver is actually IN EFFECT — it builds two real diverging commits that each append a
  different entry, runs an actual `git merge`, and asserts a clean result with both entries and no
  conflict markers — rather than only grepping `.gitattributes` for the string, which would pass
  vacuously on a typo'd or unrecognized driver name. This does **not** solve axis 2 of the parent
  epic (`lode-4jtc`) — the lookup/retrieval cost of a large flat file — which moved to its own epic;
  this ticket is scoped to the landing-conflict axis only. **The new failure mode this introduces:** a
  union merge silently accepts both sides with nothing flagging the combination for human review —
  correct, and the entire point, for an ordinary append-only log, but two branches appending
  *contradictory* entries about the same decision will both survive with nothing catching it.
  Accepted deliberately as cheaper than the append-at-EOF conflict rate this replaces. The same
  mechanism has a second, sharper edge worth naming (noted at technical review): union resolves an
  overlap by keeping BOTH sides, so if two branches ever edit the *same* pre-existing region — which
  this file's append-only rule forbids, but which the correction-marker convention does occasionally
  license — the merged result silently carries both variants of that region, duplicated. Nothing
  catches it: `check-decisions-no-silent-rewrite.sh` fires only on a line *disappearing*, and
  duplication removes nothing. The mitigation is the append-only rule itself, not a gate.
  - **Update (lode-tikr, 2026-11-21, maintainer):** the union driver has a third failure mode. A
    marker appended to the file's LAST entry is detached from it when another branch lands an EOF
    append first: both sides add lines at the same position, union keeps both, and the marker ends
    up after the other branch's lines. It has happened once: `lode-1pnt`'s two `##` sections landed
    between the `lode-vlok` entry and `lode-ucpu`'s Update. Nothing catches it: the branch is
    correct in isolation, and the two checks named above test removal and shape, not position.
    Accepted without a gate. A post-merge test was rejected because it would catch one shape only,
    a marker stranded under a `##` heading; when the other branch's append is another bullet entry,
    the marker silently reads as that entry's. The mitigation is a by-hand step in the merging
    stages (`/land`'s batch merge and the `coding` rebase pickup): after any merge that brings an
    Update marker into this file, confirm it still follows the entry it names. Decision only: the
    step is `lode-l8b7`'s, and until it lands neither stage's instruction file carries it.
    - **Which marker moves** (technical review, `git merge-tree` run in both directions on
      `land/lode-tikr` and `land/lode-w18a.11`): union writes the receiving side's lines first, then
      the incoming side's. So a marker is detached only when it is on the incoming side and the EOF
      append is on the receiving side: at `/land`, a branch's marker merged into a trunk that
      already has the append; in a rebase pickup, trunk's marker merged into a branch that holds
      the append. With the sides swapped the marker stays on its entry.
  - **Update (lode-w7gp, 2026-11-21, maintainer):** a second mitigation is ruled for the third
    failure mode: `/land` is to merge a marker-adding branch ahead of the rest of its batch (build:
    `lode-g78l`). As ruled it covers same-batch collisions only, and review traced same-batch
    shapes it also misses. The by-hand step stays. Ruling, limit and trace: the `##` entry
    "(decided, lode-w7gp)" below.

