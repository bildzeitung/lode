---
id: 9z44l
date: 2026-08-08
status: decided
supersedes: []
related: []
---
- **2026-08-08 (`lode-d7pm`) — wired `scripts/check-decisions-no-silent-rewrite.sh` into the
  code-reviewer's technical-review pass (`.claude/agents/code-reviewer.md` step 4), not
  `land-review` and not a `nox` session.** Of the three candidates the ticket named: a `nox`
  session was rejected first — it needs a base ref, and there is no natural default one inside an
  isolated worktree (the same reason the script itself was never wired into an automatic gate).
  Between the remaining two, the code-reviewer was chosen over `land-review`'s precheck because it
  is cheaper (the reviewer already has both `origin/trunk` and `HEAD` in hand from its own step 2
  fetch, and is already reasoning about `decisions.md` conformance as part of the same correctness
  pass) and because it is the agent that would actually act on a finding — `land-review` catches
  the same defect one gate later, and only for branches whose review predates this wiring, so it
  is a worse *first* fit even though nothing prevents adding it as a second backstop later if the
  reviewer proves an insufficient chokepoint. The invocation passes `origin/trunk` — never a
  hand-computed merge-base — exactly as the script's own header prescribes, so a stacked branch
  (`lode-02v`) is handled correctly by construction. Exit 2 is wired as a machine fault
  (`gate_could_not_run`, `lode-9i2p`): the reviewer notes it in its hand-off and continues the rest
  of the review rather than reading it as "no rewrite found."

