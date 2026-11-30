---
id: gmk6b
date: 2026-07-21
status: decided
supersedes: []
related: []
---
- **2026-07-21 (lode-ag7j) — CC 2.1.216 shipped three worktree fixes; recorded as a data point for
  this thread, guards KEPT unchanged.** Verified live on 2026-07-20 (main session on 2.1.216;
  `.claude/settings.json` still carried the undocumented `worktree.baseRef: "head"` at that point).
  None of the three changelog fixes is a confirmed fix for lode-nt98 — the tempting candidate ("land in
  another project's leftover worktree") is framed cross-project, whereas lode-nt98 is same-project,
  same-repo. **Verdict: keep every guard, unchanged** — cheap defensive assertions against a
  catastrophic and irreversible failure mode, and "probably fixed upstream" is not grounds to retire
  on. Sets up a falsification test: watch whether the guard ever fires again on `>= 2.1.216`; if it
  stops firing over a sustained window, file a follow-up to retire the lode-nt98 guard family and
  revisit `baseRef`.

  Full honest-mapping analysis (fix by fix), the verdict's reasoning, and the falsification test are
  canonical in [agents-workflow.md — Recycled-worktree
  guard](../agents-workflow.md#recycled-worktree-guard-lode-nt98); not re-derived here.

