---
id: 5yvzr
date: 2026-07-20
status: decided
supersedes: []
related: []
---
- **lode-3v1p (2026-07-20) closes the dirt-axis residual left open above: `git clean -fd` now runs
  unconditionally at every recycled-worktree guard site, not just inside the failed-ancestor-check
  branch.** The gap and why it's harmless on the ancestry axis but not the dirt axis are covered in the
  canonical account — [agents-workflow.md — Recycled-worktree
  guard](../agents-workflow.md#recycled-worktree-guard-lode-nt98); not re-derived here.

  **Three options were on the table; picked the first as the simplest thing that actually closes the
  gap:**
  1. **Run the existing remediation's cleanup arm unconditionally** — move `git clean -fd` out of the
     `if ! merge-base --is-ancestor …` block so it runs every time the guard is reached, pass or fail,
     still gated by the same `.claude/worktrees/`-only `case` that already wraps the destructive branch.
     **Chosen.** It is a one-line move at each guard call site, touches nothing outside the guard
     itself, and needs no new precondition: `git clean -fd` (no `-x`) never removes `.gitignore`d build
     state (`venv/`, `.nox/`, `__pycache__/`), so on a genuinely fresh worktree — the overwhelming
     common case — it is a pure no-op; on an undetected recycle it removes exactly the leftover dirt.
     It also keeps the two concerns cleanly separated: the ancestor check stays a narrow, commit-graph-
     only predicate (never widened into a general clean-tree assertion, which would blur what it's
     actually testing), and cleanup becomes an unconditional, independent step run right after it.
  2. **Have `/land`'s Section 4 backstop sweep judge "recycling dirt" separately from ordinary dirt.**
     Rejected: the sweep has no way to distinguish, from outside, dirt left by a recycled prior
     occupant from dirt that is a live agent's genuine uncommitted work it must never destroy — that
     distinction is exactly why the lode-9hgu dirty-tree guard exists as a blanket "never reclaim a
     dirty worktree" rule in the first place (full account: the lode-9hgu entry, `land/SKILL.md`
     Section 4). Teaching the shared, heavily-audited sweep script a special case for "dirt I should
     actually be willing to nuke" reopens exactly the risk lode-9hgu closed, in the one place (a
     landing-critical, cross-ticket shared script) where a mistake is most expensive — versus a
     one-line, per-site fix that costs nothing shared.
  3. **Have each role assert a clean tree after the guard and escalate/report rather than silently
     clean.** Rejected as unnecessary caution: the worktree being asserted against, at this point in
     each cycle, is understood by construction to be either a genuinely fresh checkout or scratch left
     behind by a *previous*, already-superseded dispatch (the guard runs as the very first action, before
     any of this cycle's own real work begins) — there is no live human or in-flight agent whose work
     could be sitting in that dirt (the `case` precondition already rules out the one class of worktree
     where that could be true, the user's main checkout). The existing failed-ancestor-check branch
     already cleans silently rather than escalating; there is no reason for dirt discovered via the
     ancestor-check-*passed* path to be treated more cautiously than dirt discovered via the
     ancestor-check-*failed* path, since both are the identical class of pre-cycle scratch.

  Documented at every guard site and in [agents-workflow.md — Recycled-worktree
  guard](../agents-workflow.md#recycled-worktree-guard-lode-nt98).

