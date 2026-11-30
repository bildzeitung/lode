---
id: duq7v
date: 2026-07-20
status: decided
supersedes: []
related: []
---
- **Update (lode-nt98, lode-qv5t, 2026-07-20) — the "qualifies by construction" / "no dedicated
  cleanup" claim above is falsified; lode-qv5t closes the gap it left open.** Everything above this
  entry reasoned about `land-review`'s scratch worktree correctly on the axis it was checking
  (correctness — a non-isolated dispatch could dirty the lander's tree) but rested the *worktree-GC*
  claim ("HEAD never diverges … qualifies by construction") on an assumption lode-nt98 falsified after
  this entry was written: the harness's `isolation: "worktree"` hand-off does not reliably start a
  dispatched agent at `origin/trunk` HEAD, and `land-review` shares that dispatch mechanism, so a
  recycled worktree handed to it starts already diverged before `land-review` ever runs and leaks past
  the existing worktree-GC backstop indefinitely — even though `land-review`'s **correctness** exposure
  stays nil throughout (it only ever fetches and diffs by ref; this is purely a worktree-leak fix, kept
  distinct from the correctness question in the canonical account).

  **Fix, mirroring lode-nt98 exactly:** `land-review.md`'s frontmatter role now carries the identical
  guard the builder and reviewer already carry, closing the **ancestry** axis only. Why lode-nt98 had
  not already covered it: it explicitly scoped `land-review` **out** — that same nil exposure read, at
  the time, as *no* exposure at all, and unpicking that conflation is what lode-qv5t was filed for.
  Left open on the
  **dirt** axis — a worktree recycled onto an already-landed `land/<other-id>` still slips past
  undetected — tracked separately as **lode-3v1p**, below.

  Guard predicate, remediation, and full mechanism are canonical in [agents-workflow.md —
  Recycled-worktree guard](../agents-workflow.md#recycled-worktree-guard-lode-nt98) / [Isolating
  `land-review` dispatches](../agents-workflow.md#isolating-land-review-dispatches-lode-g387); not
  re-derived here. Also documented in [`land-review.md`](../../.claude/agents/land-review.md) and
  [`land/SKILL.md`](../../.claude/skills/land/SKILL.md#2c-run-the-semantic-gate).
