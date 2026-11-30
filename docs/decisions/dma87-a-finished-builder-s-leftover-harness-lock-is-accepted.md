---
id: dma87
date: 2026-11-18
status: decided
supersedes: []
related: []
---
- **A finished builder's leftover harness lock is accepted until the session ends; no release
  mechanism is built (`lode-lo0q`, 2026-11-18, maintainer ruling).** After `lode-t76f` the builder
  no longer unlocks. If the harness does not release the lock at agent exit, a finished builder's
  worktree stays `keep-locked` to `/land`'s sweep until the orchestrating session's process ends.
  The live account is
  [agents-workflow.md](../agents-workflow.md#the-builder-takes-no-worktree-lock-of-its-own-lode-t76f).
  - **Measurement.** `/code` fan-out of 2026-11-17 on Claude Code 2.1.326: ten finished builders,
    none observed keeping the lock after completion. A reviewer saw all five then-finished builder
    worktrees unlocked mid-session, and `/land` reclaimed eight builder worktrees while the
    orchestrating session was still alive, impossible for a locked one.
  - **Decision.** Accept the leak-until-session-end and build no release mechanism. Not taken:
    (A) `/code` unlocks the builder worktree on its completion notification; (B) `/land`'s sweep
    treats a lock naming the worktree's own directory as released once HEAD is captured and the
    ticket is closed.
  - **Not established.** A rate over many fan-outs: this is one session on one harness version.
  - **Revisit trigger:** a finished builder's worktree ever seen still locked.
