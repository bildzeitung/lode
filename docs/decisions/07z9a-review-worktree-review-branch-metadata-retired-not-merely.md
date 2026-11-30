---
id: 07z9a
date: 2026-07-14
status: decided
supersedes: []
related: []
---
- **`review_worktree`/`review_branch` metadata — RETIRED, not merely deprecated (lode-2m89, follow-up
  to lode-h1vn above).** lode-h1vn deleted `/land`'s per-ticket worktree-GC loop, the last consumer of
  these two bd metadata fields; every remaining reader was already gone by construction — the backstop
  sweep discovers worktrees live off `git worktree list --porcelain`, `/code`'s own reclaim derives its
  target from the ticket id rather than trusting a recorded path (lode-vs7g), and the code-reviewer
  reads only `review_head` (live — it's what it actually checks out and diffs for drift). Confirmed by
  grep at the time this ticket was built: zero readers of either field anywhere in `.claude/` or
  `docs/`.

  **Decision: (a) stop writing them**, not (b) keep them as documented forensic bookkeeping. Two fields
  maintained forever for a dead consumer is exactly the kind of orphaned machinery the "simplest thing
  that works" principle argues against, and the risk the ticket named — a future reader "restoring" a
  phantom consumer because the fields are still there, looking load-bearing — is real precisely because
  they *were* load-bearing once, under the deleted per-ticket loop. Retiring the write is the more
  legible signal: no field, no expectation. `review_head` stays exactly as-is — it is live and this
  ticket does not touch it. Its two real readers, named precisely so this entry does not repeat one
  field over the very mistake it records: the **code-reviewer** (it is what the reviewer checks out and
  compares against for drift, `code-reviewer.md`) and **`/code`'s step-1 stranded-review guard**, which
  refuses to dispatch a reviewer at a ticket whose `metadata.review_head` is empty
  (`.claude/skills/code/SKILL.md`, lode-k5e/lode-t83). **`/land` is *not* a reader** — its 2a drift
  precheck reads `land_head` (written by the code-reviewer and refreshed by a rebase pickup);
  `.claude/skills/land/SKILL.md` never mentions `review_head` at all.

  **What changed:** `coding.md`'s hand-off (step 9, both the green path and the build-time-escalation
  path) no longer calls `--set-metadata review_worktree=…` / `--set-metadata review_branch=…` — only
  `review_head` is written. `code-reviewer.md`, `.claude/skills/code/SKILL.md`, and
  `.claude/skills/land/SKILL.md` had their cross-references updated: passages describing the fields as
  "still recorded" or "vestigial-but-written" now say they no longer exist; passages describing the
  *historical* per-ticket loop that used to key off them are left as history (they are still accurate
  descriptions of what the old, deleted loop did). The worktree-must-not-be-removed-by-its-builder
  invariant, and `/land`'s backstop-sweep-reclaims-it-on-a-clean-land invariant, are both **unchanged**
  — this ticket only removes a write nobody was reading, not any part of the reclaim mechanism itself.
  **Update (`lode-8n4k`, 2026-08-08):** this entry says twice that the code-reviewer checks out
  `review_head`. It checks out `origin/land/<id>` and only compares `review_head` for drift. See the
  `lode-8n4k` entry below.

