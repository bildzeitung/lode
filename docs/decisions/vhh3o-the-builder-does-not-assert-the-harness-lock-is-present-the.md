---
id: vhh3o
date: 2026-11-17
status: decided
supersedes: []
related: []
---
- **The builder does not assert the harness lock is present; the residual is accepted (`lode-gro8`,
  2026-11-17).** After `lode-t76f` the only cover for the pre-first-commit window (`lode-oqr`) is the
  harness's lock on the launch worktree. On Claude Code 2.1.326 every live launch worktree carried
  it, builders at zero commits included. The live account, with what stays unestablished, is
  [agents-workflow.md](../agents-workflow.md#the-builder-takes-no-worktree-lock-of-its-own-lode-t76f).
  - **Not taken: a read-only `locked` check before the first write.** The window needs a harness
    that did not lock plus a `/land` sweep before the builder's first write outside ignored paths.
    The outcome is a stopped build that a human re-dispatches, with nothing committed to lose: the
    mid-session isolation guard (`lode-6wgc`) checkpoint stops the builder ahead of its first write,
    and `trunk-write-guard.sh` stops an `Edit`/`Write` on `trunk` if the checkpoint is skipped (a
    write made through `Bash` has the checkpoints only). The builder cannot repair a miss (taking
    the lock itself reopens the lock/unlock pairing `lode-t76f` removed), so the check could only
    stop builds, on a harness behavior last recorded before the lock first appears on record
    (`lode-oqr`'s builds).
  - **Revisit trigger:** a live launch worktree seen without a `locked` line, or a fresh build that
    stops with its worktree gone while a `/land` sweep reported a full reclaim. Nothing watches for
    either.
