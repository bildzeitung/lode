---
id: 0pnyl
date: 2026-11-18
status: decided
supersedes: []
related: []
---
- **Agents make no LLM-provider call without maintainer approval, and approved spend runs against
  a scratch `LODE_HOME` (`lode-3xzy`, 2026-11-18, maintainer).** The rule is `CLAUDE.md` General
  Directive 10; the reasons, the approval flow and the backstop weighed are in
  [agents-workflow.md](../agents-workflow.md#no-llm-provider-spend-without-maintainer-approval-lode-3xzy).
  - **Also ruled.** The `lode-g2ko` incident gets no `MISTAKES.md` entry.
  - **Open (`lode-v3xd`).** What an agent does mid-run without approval (a free probe where one
    answers the question, otherwise escalate and stop) is a builder's proposal refined in
    technical review, not a maintainer ruling. Ask-and-continue was not taken: a headless
    sub-agent has no channel to the maintainer.
  - **Departs from the ticket.** The ticket named tests marked `network` as provider spend. They
    send nothing to a provider and the offline gates run them; the directive lists the live eval
    (`LODE_RUN_LIVE_EVAL=1`) instead.
  - **Rejected.** Unsetting credentials and a fail-closed provider; no new mechanism built.
  - **Update (lode-v3xd, 2026-11-19):** the Open point above is settled: the maintainer confirmed
    the mid-run behaviour as built. See the `lode-v3xd` entry directly below for that and its
    other rulings. (Marker added 2026-11-25, `lode-px81z`.)
