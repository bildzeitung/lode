---
id: 2w8oz
date: 2026-08-08
status: decided
supersedes: []
related: []
---
- **2026-08-08 — DECIDED (maintainer, `/sweep` escalation walk-through): the two design questions
  `lode-p8zl` escalated when investigating a `PreToolUse` worktree-isolation hook.** `lode-6wgc`'s
  markdown-checkpoint mitigation for a mid-session worktree loss depends on the agent choosing to
  re-run `scripts/isolation-guard.sh`; the structurally correct altitude — a hook that fires on
  every matching tool call with no agent cooperation — was deferred to `lode-p8zl` because it raised
  two unresolved questions. Both are now settled; the shipped guard is
  [`scripts/trunk-write-guard.sh`](../../scripts/trunk-write-guard.sh).
  - **RULING 1 (subagent-vs-main-session disambiguation) — do NOT attempt it.** The documented
    `PreToolUse` payload carries no agent-role field, and a stranded subagent and a legitimate
    main-session `trunk` edit both resolve to the same checkout root — there is no way to tell them
    apart from inside a hook. **Taken:** gate on the BRANCH instead, which IS derivable
    (`git rev-parse --abbrev-ref HEAD`, root resolved via `CLAUDE_PROJECT_DIR` falling back to
    `git rev-parse --show-toplevel`, matching all three shipped guards), and return
    `permissionDecision: "ask"` — deliberately NOT `"deny"` — when the branch is `trunk`. A human at
    the terminal can approve the prompt and proceed; a dispatched subagent cannot approve anything
    and is stopped. Human presence becomes the discriminator without the payload ever encoding it.
  - **RULING 2 (which `CLAUDE.md` passage is authoritative) — the STOP banner governs AUTHORING
    file changes; "Workflow gotchas" describes MERGE/LAND mechanics** (how to commit without
    dragging `.beads/issues.jsonl` along), not a parallel authoring path. The banner was never
    literally absolute in practice — `/land` writes `trunk` every pass and `/sweep` pushes it — but
    under an `"ask"` decision the tension is moot operationally: the doc-only `--no-verify` path
    still works, it just costs one confirmation.
  - **RULING 3 (the missing-prerequisite failure mode, `lode-p8zl`'s original design question 2) —
    does not arise.** A branch-name guard needs NO `jq` — it never parses `tool_input` — so unlike
    the three shipped `PreToolUse(Bash)` guards it adds nothing to the `lode-oii9`
    deny-everything-when-`jq`-is-missing surface.
  - Full account, the hook's own header, and the test suite:
    [agents-workflow.md](../agents-workflow.md#isolation-guard-mid-session-re-assertion-lode-6wgc),
    [`scripts/trunk-write-guard.sh`](../../scripts/trunk-write-guard.sh),
    `tests/test_trunk_write_guard.py`.
  **Update (`lode-5ido`, 2026-08-08):** RULING 1's premise is stale (the `PreToolUse` payload now carries
  `agent_id`/`agent_type`) but its conclusion stands. See the `lode-5ido` entry below.
  **Update (`lode-3cxzs`, 2026-11-25):** `git rev-parse --abbrev-ref HEAD` is no longer the guard's
  only read of the branch. On a detached `HEAD` it also reads a stopped rebase's `head-name` and
  asks when that names `trunk`. See the `lode-3cxzs` Update under the `lode-21sxk` entry.

