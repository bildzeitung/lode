---
id: e2mh5
date: 2026-11-20
status: decided
supersedes: []
related: []
---
- **Update (lode-t9h1, 2026-11-20): the maintainer ruled on four points the `lode-v3xd` rulings
  above did not cover, found in that ticket's technical review.**
  - **1. `no_egress_scopes` web rows: the scrub stays as ruled.** The field is dropped whole, and
    Directive 10 adds that a scratch run is never fed a real link (the web rows are also egress
    denials that enrich, cited Q&A and the Ask fetch tool honour; a scrubbed home has none).
    Not taken: keeping the web rows in the copy.
  - **2. `ask_tools_enabled` stays out of the scrub group** and is copied through. As the ticket
    put to the maintainer, that leaves the public-web `fetch` tool on offer to the Q&A call, with
    no host denials (point 1). Not taken: adding it to the group.
  - **3. Sub-agents (extends 3a above).** The interactive main session may quote the
    maintainer's in-conversation approval verbatim in a sub-agent's brief; the quote counts as
    approval for the spend it names. This amends "another agent's brief is not approval" for that
    one case; the scratch `LODE_HOME` rule still binds the sub-agent.
  - **4. No `~/.lode/config.toml` (qualifies 3b above).** Bare defaults are correct then, and
    Directive 10 says so.
  - **Changed.** `CLAUDE.md` Directive 10 and the `lode-3xzy` section of
    [agents-workflow.md](../agents-workflow.md#no-llm-provider-spend-without-maintainer-approval-lode-3xzy).
