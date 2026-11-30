---
id: anexs
date: 2026-11-17
status: decided
supersedes: []
related: []
---
- **The builder takes no worktree lock of its own, and its unlock is dropped (`lode-t76f`,
  2026-11-17).** `coding.md`'s fresh-build cycle told the builder to `git worktree lock .` before its
  first write and `git worktree unlock .` after its first commit (`lode-oqr`). On Claude Code 2.1.326
  the harness already holds a lock on every launch worktree, so the lock call exited 128 and took
  nothing, and the unlock exited 0 and removed the harness's lock. Both steps are deleted. The live
  account is [agents-workflow.md](../agents-workflow.md#the-builder-takes-no-worktree-lock-of-its-own-lode-t76f);
  this entry is the dated record.
  - **The other shape the ticket offered, not taken:** keep the lock call and tolerate exit 128.
    It leaves the unlock undecidable (an unlock is right only when the builder's own lock was the
    one taken), and a builder-held lock records no pid, so `scripts/worktree-lock-stale.sh` could
    never clear it for a builder that died holding it.
  - **Earlier entries that reasoned from "the builder unlocks after its first commit"** each carry
    an `Update (lode-t76f, 2026-11-17)` marker: the `lode-amif` entry's note on `coding.md`'s explicit lock, the
    `lode-9hgu` entry's "exactly two lock sources", the `lode-ux1n` answer that a locked landed
    builder worktree is "believed unreachable", and the `lode-yrtu` age-floor rationale.
  - **Cost taken on, in the safe direction.** A finished builder's worktree whose harness lock was
    not released at agent exit (`lode-7ndi`: one of two for reviewers, unmeasured for builders) is
    `keep-locked` to `/land`'s sweep, landed or abandoned, until the orchestrating session's process
    ends. `/code`'s per-ticket reclaim does not cover it: it matches only `land/<id>--*`. A directory
    held for the rest of a session, never lost work. Measuring it and deciding who releases such a
    lock: `lode-lo0q`.
    **Update (lode-lo0q, 2026-11-18): decided, accepted; no release mechanism.** See the
    `lode-lo0q` entry below.
  - **Not established.** The Claude Code version at which the harness began locking: the builds
    `lode-oqr` lost (2026-07-10) were recorded as unlocked, and a harness lock is first on record a
    few days later (`lode-amif`). Nothing asserts the lock is present when a build starts; whether
    to: `lode-gro8`.
    **Update (lode-gro8, 2026-11-17): decided, no assertion; the residual is accepted.** See the
    `lode-gro8` entry below.

