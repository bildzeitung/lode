---
id: 2rzbz
date: 2026-08-06
status: decided
supersedes: []
related: []
---
- **2026-08-06 (maintainer decision, `lode-3k6x` / `lode-mm73`) — HUMAN DECISIONS: `/sweep` §2b gets
  an age discriminator on `started_at` (24h), and its hand-maintained pipeline-label roster is
  enforced by a GATE TEST rather than by a list anyone must remember to update.**
  - **`lode-3k6x` — DECIDED: filter on `started_at`, threshold 24h, in `jq`.** The defect: the
    coding producer claims its ticket up front (`bd update --claim` -> `in_progress`) and only
    applies `ready-for-code-review` at hand-off, minutes-to-hours later; for that whole window the
    ticket carries none of §2b's excluded labels and is **indistinguishable from a stranding**. With
    `/code` fanning out N producers and `/sweep` ticking every 30m, the Stranded section routinely
    lists the live build queue — which is how a human learns to skim it, and a genuine stranding then
    hides among the in-flight rows. Root framing error, per the ticket: §2b was built to "mirror §2a
    exactly", but `deferred` is a TERMINAL parked state while `in_progress` is a TRANSIENT working
    state, so §2a's shape does not fit §2b's predicate. The age threshold is what restores the mirror.
    - **Mechanism, measured not assumed:** `bd list` exposes `--created-*`, `--closed-*`, `--defer-*`
      and `--due-*` but **no `--updated-*` / `--started-*` filter**, so no flag reaches this. The
      `--json` rows do carry `started_at` (alongside `created_at`/`updated_at`), and §2b already
      pipes through `jq`, so the discriminator is one added `select(...)` clause and no new
      dependency. **`started_at` over `updated_at`** deliberately: `started_at` is precisely "when
      claimed", whereas `updated_at` is refreshed by any edit and would reset the clock on a ticket
      nobody is actually building.
    - **Why 24h and not the 3 days the ticket floats:** the measured coding-builder run in this repo
      is 14m10s, so 24h is ~100x the observed build duration and cannot false-positive a live build,
      while an abandoned claim still surfaces within a day. 3 days buys no additional safety over
      that margin and delays a real stranding past several `/loop` cadences.
  - **`lode-mm73` item 1 — DECIDED: a gate test, mirroring `tests/test_bd_list_limit_gate.py`.**
    §2b's `--exclude-label` list is the only place in the repo that must enumerate ALL pipeline stage
    labels (every other call site names exactly one), so it is the only site that rots silently when
    a new stage label is introduced — new in-flight work starts reading as stranded, with no test
    failure and no grep that finds it. The repo has already answered this exact class twice:
    `lode-jhry` deleted a gate roster from `agents-workflow.md` as the staleness anti-pattern, and
    `lode-200t` added `test_bd_list_limit_gate.py` precisely because a documented roster "is no
    longer what enforces this" — a test that fails on a NEW unguarded call site beats a list trusted
    to stay current. The same remedy applies here; the test owns the scan surface and its exclusions,
    and the SKILL.md prose stops carrying that burden. **Rejected: an anchor comment naming the
    sources** — that is still a hand-maintained list, degrading the same way with a note attached.
  - **`lode-mm73` item 2 — uncontested, build it:** collapse §2a/§2b's four near-verbatim
    report-only paragraphs (the `(. // [])`/`@tsv` note, the `--limit 0` stake paragraph, and both
    "Deliberately excluded from everything else in this skill" bullets) into one shared
    "Report-only sections (§2a, §2b)" block, leaving each section its own query plus its own
    section-specific reasoning. Its stated sequencing blocker is cleared — `lode-lrg2` is closed.
  - **SEQUENCING (binding):** `lode-3k6x` and `lode-mm73` both edit §2b and must be built in
    sequence, not in parallel.

