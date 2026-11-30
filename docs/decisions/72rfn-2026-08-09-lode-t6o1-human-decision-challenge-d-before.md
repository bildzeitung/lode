---
id: 72rfn
date: 2026-08-09
status: decided
supersedes: []
related: []
---
- **2026-08-09 (`lode-t6o1`, HUMAN DECISION, `/challenge`d before recording) — `docs/` lookup
  without loading: an on-demand, never-committed SQLite FTS5 index over `docs/*.md`, queried by a
  standalone Typer CLI that returns pointers, not answers.** Closes axis 2 of the `lode-4jtc` split
  (axis 1 — write concurrency on this file's EOF — was closed separately by a union merge driver in
  `lode-4jtc.1`). The problem: this file measured 411 KB / 4630 lines on 2026-08-09 and grows ~4
  commits/day under a strict append-only rule, so it cannot be pulled into an agent's context to
  answer "what did we decide about X"; `agents-workflow.md` (305 KB) and `storage.md` (130 KB) carry
  the same cost. Constraints settled *before* this entry and not re-litigated here: `docs/` stays
  authoritative and an index may be **derived from** the record but never **become** it; Dolt/beads
  are excluded as a home for the record; the index is never a tracked file; the mechanism is
  independent of lode's own embedding/FTS retrieval pipeline (so "what did we decide about
  retrieval" stays answerable while retrieval is mid-refactor); append-only history and the existing
  gates survive.

  **The four open questions, decided.** *Scope* — all 15 files of `docs/*.md`, because indexing cost
  is measured identical at this size (28 ms for the whole 1.26 MB corpus) and answers live in
  `agents-workflow.md`/`storage.md`/`stack.md` as often as here, so a decisions-only index would
  answer wrong and silently. *Granularity* — **one** rule plus a size invariant: split at the
  deepest heading level present in a file (h3 if any, else h2, else h1); a file with no recurring
  heading splits at top-level `- ` bullets; then hard-split any unit over 16 KB at the next boundary
  down. `max(unit_bytes) <= 16384` is asserted by a test. *Freshness* — full rebuild on every
  invocation, no cache, built into a temp/XDG cache dir outside the worktree. *Consumption* — a
  Typer CLI (per [`conventions.md`](../conventions.md)) over stdlib `sqlite3` FTS5, no new
  dependencies, returning ranked `file:line-range` + first-line + snippet; the caller then reads the
  exact range itself, so it stays a lookup tool and never becomes a second Q&A system.

  **What `/challenge` overturned, and why it is recorded rather than quietly fixed.** The shape as
  first decided had **two** chunker rules — bullets for this file, "shallowest recurring heading"
  everywhere else — on the reasoning that this file's single-heading shape made it a special case.
  Measurement refuted that: at h2, `agents-workflow.md` yields a **172 KB** unit (mean 50 KB),
  `storage.md` 64 KB, `configuration.md` 41 KB, `stack.md` 36 KB. A 172 KB retrievable unit is 42x a
  bullet from this file and 42% of this whole file — retrieving it is *worse* than the problem the
  work exists to solve. This file is the extreme end of a continuum, not an exception, so the
  two-rule design would have fixed the loudest instance and shipped the same defect in four other
  files. Hence the single rule + 16 KB invariant above. Descending to the deepest heading alone was
  insufficient: it fixes `storage`/`configuration`/`stack`/`externals` (all <= 13.4 KB) but leaves
  `agents-workflow.md` at 53 KB max, and this file's own bullets at 48.8 KB max / 556 lines — the
  "~45 lines per bullet" figure is a mean that hides that outlier.

  **Also rejected, with reasons.** *Uniform heading-chunking* — degenerates to one 411 KB unit on
  precisely the file the work was filed about. *Fixed-size overlapping windows* — structure-agnostic
  and one code path, but units stop aligning to decision boundaries, so results cite arbitrary line
  ranges instead of "this decision". *A cache keyed on git HEAD + mtimes* — buys back a fraction of
  the measured 26-35 ms and adds an invalidation failure mode. *A CI-built artifact* — needs an
  untracked-but-reachable home, and goes stale against uncommitted local doc edits, which is exactly
  when a mid-task agent needs it. *Returning full matching units* — partially recreates the load
  problem; median unit is 2.5 KB and p90 8.2 KB, so following 3-5 pointers costs ~7-40 KB against
  411 KB, a 10-50x saving that holds **only** because of the 16 KB invariant. *A skill or hook that
  auto-queries mid-session* — injects retrieved doc text unasked and is a larger build than the
  first increment needs.

  **Two findings that became acceptance criteria rather than implementer's discretion.** (1) Raw
  user input must never reach FTS5 `MATCH` unescaped: measured, `lode-nt98` fails with `no such
  column: nt98` (the hyphen parses as a column filter), `what did we decide about /land?` is a
  syntax error, and `push-vs-pull` fails the same way — so **every bd issue id**, the most natural
  query key in this repo, errors on query one. Tokenizing and quoting each term as a phrase fixes
  all three (verified: `lode-nt98` then correctly returns `agents-workflow.md`'s Recycled-worktree
  guard). Each of those three inputs gets a regression test. (2) "The tool is actually used at least
  once" was dropped as unfalsifiable — nobody can write that test or fail it — and replaced by a
  concrete doc edit: [`CLAUDE.md`](../../CLAUDE.md) names this tool as the *first* step for answering
  "what did we decide about X", ahead of reading a doc, so reaching for it stops being an act of
  discipline. The never-tracked constraint gets **both** enforcement mechanisms, not one: the index
  builds only outside the worktree (structural), *and* a gate test asserts no index artifact is
  git-tracked, in the shape of
  [`tests/test_bd_list_limit_gate.py`](../../tests/test_bd_list_limit_gate.py).

  **Left open, deliberately.** Whether the reference/process docs (`keybindings`, `release`,
  `onboarding`, `tui`, `editing`, `test-suite-audit`) dilute ranking for decision lookups was *not*
  established — the "indexing cost is identical" argument is measured true but answers a different
  question, since cost and precision are different axes. Rather than guess, each file is tagged at
  index time as decision-record vs reference/process and exposed as a `--class` filter, so the
  question can be settled empirically once the tool exists. Non-goal, inherited and unchanged: no
  existing entry in this file is rewritten, compacted or moved — this work changes how entries are
  **found**, never what they say.
  - **Update (lode-skv8, 2026-11-21):** the single-heading premise above no longer holds: this file
    now has `##` sections, and entries are appended after them. The heading split put each such
    entry in the unit of the section before it. `scripts/docs_index_chunker.py` now names this file
    as the one entry log: in it, each top-level bullet after a `##` section's own text starts a
    unit. A section's own text ends at its last column-zero line that is not a bullet, so a
    section's own list with prose after it stays in the section's unit. A section that ends in its
    own list is cut at that list, since nothing tells it from appended entries. This is a step for
    this file only, on top of the one rule above. The mechanism is the builder's and the technical
    review's choice under the `lode-tikr` ruling, which asked for the fix and named no rule. The
    file is named, not detected by shape: as first built, the test was "the text before the first
    deepest-level heading is over `MAX_UNIT_BYTES` and holds top-level bullets", which
    `stack.md`, `configuration.md` and `agents-workflow.md` also meet, and their sections were cut
    at their bullets (measured at review: `stack.md` went from 28 units to 84). Not fixed here, and
    the same before this change: the split level is the deepest heading in the file, so one `###`
    anywhere in this file puts every `##` section in the unit of the entry before it (run at
    review on this file with a `###` appended; open in `lode-kys3`).
  - **Update (lode-kys3, 2026-11-22):** the "Not fixed here" sentence of the `lode-skv8` Update
    above no longer holds. In this file the split level is now capped at `##`: the chunker splits
    at `##` when a deeper heading is present, and a `###` is text of the `##` section it sits in.
    Every other file keeps the deepest-level rule. Run at review on this file with `## New`, prose
    and a `### Sub` appended: every existing unit starts on the line it starts on today, and the
    appended section is one unit. The ticket named two candidates and left the choice open: a
    gate test forbidding a heading deeper than `##` in this file, or a split at every
    `##`-or-deeper heading. The cap is neither; it is the builder's choice, kept at technical
    review, with no maintainer ruling. The split at every `##`-or-deeper heading was run at review
    on synthetic text and not taken: it cuts a section's own list off as entries wherever a `###`
    follows the list, and in a section under `MAX_UNIT_BYTES` it puts a claim and its Update in
    different units with no split-entry `NOTE`. Two limits of the cap, both run at review.
    (1) A `###` is a column-zero line, so by the `lode-skv8` rule above it extends its section's
    own text: entries appended after a section and before a `###` that has no `##` of its own stay
    in that section's unit. (2) A `##` section over `MAX_UNIT_BYTES` is cut at its bullets, then
    at paragraphs, never at its `###` headings, and the split-entry `NOTE` for a piece of it lists
    only the markers between the nearest heading or bullet on each side. Not reachable today (no
    `###` in this file; its largest `##` unit is 4640 bytes); open in `lode-vt7x`.
  - **Update (lode-vt7x, 2026-11-23):** the first half of limit (2) in the `lode-kys3` Update
    above no longer holds. In this file a `##` section over `MAX_UNIT_BYTES` is now cut at every
    heading inside it, whatever its level, before it is cut at bullets or paragraphs, so a `###`
    and the text under it make one unit. The cut is made in `chunk_file`, on a section's own text
    once the entries appended after it are cut off, and `_hard_split` is unchanged; no maintainer
    ruling. The ticket's candidate was a rung in `_hard_split` ahead of the bullet rung, and the
    ticket left what that rung does to the other files unmeasured. As first built it was that
    rung, switched on for every oversized range of this file, the text before the first `##`
    included. That text is the entry list: run at technical review on synthetic text, a `###`
    there took the entries after it into its unit wherever they fit in one. The cut was moved at
    review to where only a `##` section of this file reaches it, so a heading before the first
    `##` is still not a boundary. Measured at review with trunk's chunker and this one over
    all 21 `docs/*.md` files: the unit lists are identical, this file's 241 units included, since
    no `##` section here is over the limit. Run at review on this file with a 24 KB `## New` section
    appended, holding `### A` and `### B` at 12 KB each: the appended units are `## New`, `### A`
    and `### B`, and every existing unit starts on the line it starts on today. Two limits, both
    run at review on synthetic text, neither reachable today. (1) The second half of limit (2)
    still holds: a hit under `### A` gets no split-entry `NOTE` for an Update placed under
    `### B`, since each sub-heading starts a block of its own; open in `lode-pe38`. (2) The cut
    is at every heading level at once, so a `###` directly followed by a `####` becomes a unit
    holding only its heading line, even where the `###` and its sub-sections would fit in one.
  - **Update (lode-pe38, 2026-11-23):** limit (1) of the `lode-vt7x` Update above no longer
    holds. A `##` section of this file that the chunker cut at the headings inside it is now one
    entry for the split-entry `NOTE`: a hit on any unit of it, the `##` unit included, lists every
    Update marker in the section's own text, so a hit under `### A` is pointed at an Update under
    `### B`. The entries appended after the section are not part of it. The chunker reports the
    range of each such section (`heading_cut_sections`) and `split_entry_markers` reads it; this
    is the technical review's mechanism, with no maintainer ruling. As first built, the lookup
    worked the section out from each unit's first line: a unit opening on a `###` or on no
    structural line continued the section of the unit before it. Run at review on synthetic
    text, with `### A` over the limit and holding eight of the section's own bullets: the
    post-pass cut `### A` at those bullets, each bullet unit started a group of its own, and the
    `##` unit and the `### A` unit still got no `NOTE` for the Update under `### B`. A unit's
    first line does not tell a section's own bullet from an entry appended after the section;
    the chunker's cut does. Measured at review with trunk's chunker and this one over all 21
    `docs/*.md` files: the unit lists are identical, and no section of this file is cut at its
    headings, so no `NOTE` printed today changes. One limit, run at review on synthetic text, not
    reachable today: a `##` section over `MAX_UNIT_BYTES` with no heading inside it is still cut
    at its own bullets, and a hit on one of those units gets no `NOTE` for an Update elsewhere in
    the section (what is left of limit (2) in the `lode-kys3` Update); open in `lode-tb0j`.
  - **Update (lode-tb0j, 2026-11-23):** the one limit in the `lode-pe38` Update above no longer
    holds. Every `##` section of this file over `MAX_UNIT_BYTES` is one entry for the split-entry
    `NOTE`, whether the chunker cut it at the headings inside it or, having none, at its own
    bullets or paragraphs: a hit on any unit of it lists every Update marker in the section's own
    text. The chunker's function is renamed `oversized_sections` (it was `heading_cut_sections`)
    and reports all of them. Candidate chosen is the one the ticket named; its open question is
    answered by accepting the cost: a hit on an own bullet that carries its own Update marker also
    lists the markers of the section's other bullets, as it already does under a sub-heading. The
    builder's choice, kept at technical review, no maintainer ruling. No section of this file is
    oversized today, so the `NOTE` line's length on one cannot be measured. Measured at review
    instead: the longest `NOTE` this file prints today lists 21 markers (the review-architecture
    entry the `lode-funp` entry measured), and two of the eight `##` sections have the shape this
    change is for, top-level bullets of their own with prose after them (`lode-3s4d`, 8,590
    bytes, and `lode-w7gp`, 3,659 bytes). One limit, run at review on synthetic text, not
    reachable today. A section's own text ends at its last column-zero line that is not a bullet
    (the `lode-skv8` rule), so one such line in an entry appended after a section, an unindented
    continuation line say, makes every entry before it part of the section's own text. Once that
    text is over `MAX_UNIT_BYTES`, a hit on any of those entries lists the markers of all of
    them. This change moves no unit. Before it, only a column-zero heading line did that (run at
    review on trunk: limit (1) of the `lode-kys3` Update, seen through the `lode-pe38` rule); now
    any column-zero line does. Counted at review: the entry list before the first `##` of this
    file holds no such line.
  - **Update (lode-8cp63, 2026-11-25):** "The entries appended after the section are not part of
    it" in the `lode-pe38` Update above now holds only for a hit inside an oversized section's own
    text. The `lode-skv8` rule cuts a section that ends in its own list at that list, and the
    markers of such a section, written after its closing text as the preamble asks, sit under its
    last bullet. A hit on the section's heading unit or on an earlier bullet got no split-entry
    `NOTE` for them: run at review with the new lookup switched off, on the "Accepted limit"
    bullet of the `lode-21sxk` section (8,795 bytes, under the limit). Now every other hit at or
    after the first `##` of this file lists the Update markers between its own last line and the
    next `##`. The chunker reports each `##` range (`heading_sections`) and `split_entry_markers`
    reads it; no unit moves. The ticket's candidate was to read every `##` section as one entry,
    and as first built the lookup did: every unit between two `##` headings listed every marker
    between them. Narrowed at technical review to the markers below the hit, since a marker is
    appended after the text it corrects; no maintainer ruling. Measured at review on this file,
    against trunk. As built, 10 units gained a `NOTE`, and three of them (the `lode-sflg` section
    unit and the two entries appended after it, `lode-9t7u` and `lode-w18a.10`) each listed all
    five markers of the three. As narrowed, 8 gain one: the `lode-21sxk` heading unit and its five
    bullets above the last list that section's three markers, and the `lode-sflg` section unit and
    the `lode-9t7u` entry each list the `lode-w18a.11` Update on the `lode-w18a.10` entry below
    them. Three limits. (1) A hit lists the markers of every entry appended between it and the
    next `##`, since nothing tells those entries from the section's own bullets: the two
    `lode-w18a.11` listings above, and one more for each marker-carrying bullet entry appended
    after the last `##` of this file until a `##` follows it. The unit each entry is indexed in
    (the `lode-tikr` ruling) is unchanged. (2) A marker placed above the text it corrects is not
    listed for a hit on that text (run at review on synthetic text). Before this change a whole
    unit after a `##` listed nothing, and a piece of a hard-split entry there listed every marker
    of its entry; such a piece now lists only those below it. No unit after the first `##` is
    such a piece today. (3) A hit inside an oversized section's own text still lists only that
    text's markers, not one under a bullet after it (run at review on synthetic text; no section
    is oversized today); open in `lode-ineef`. The `NOTE` line now reads "see the Update markers
    at line ...", since "this chunk is part of a split entry" was not true of every hit that gets
    one.
  - **Update (lode-ineef, 2026-11-26):** limit (3) of the `lode-8cp63` Update above no longer
    holds, and "now holds only for a hit inside an oversized section's own text" in the same
    Update with it. A hit inside an oversized `##` section's own text now also lists the Update
    markers between the end of that text and the next `##`: the section's own closing bullets
    and the entries appended after it, which nothing tells apart, so a hit there lists the
    markers of those entries too. Candidate chosen is the ticket's suggested fix, not its notes'
    single-rule alternative (which would delete `oversized_sections`); the builder's choice, kept
    at technical review, no maintainer ruling. The single rule would stop listing a marker above
    the hit, which the `lode-pe38` and `lode-tb0j` rule lists today (read in the code, not run);
    the fix chosen only adds markers. The two pinned cases
    (`test_split_entry_markers_in_a_section_cut_at_its_h3_headings` and
    `test_split_entry_markers_in_an_oversized_section_with_no_heading`) change accordingly: the
    section's units gain the marker of the entry after the section. Kept at review as the cost
    of the fix: before it, a section's heading unit listed the markers under its closing bullets
    while the section was under the limit (the `lode-8cp63` rule) and stopped listing them once
    the section grew over it (run at review: the new test fails against trunk's lookup). No
    section of this file is oversized today, so no `NOTE` printed today changes. Two cases
    changed at technical review, both run on synthetic text against the branch as built. (1) A
    log with no `##` is as it was before this change. As built, a hit in an oversized H1
    section's own text listed every marker from the end of that text to the end of the file,
    those of the later H1 sections included; it lists its own text's markers only, since
    `heading_sections` reads no H1 as a section. (2) An oversized section with nowhere to cut is
    one unit. As built, a hit on it listed the markers inside the hit itself; it lists only the
    markers after its own text. One limit: limit (1) of the `lode-8cp63` Update now holds for
    every unit of an oversized section as well, so once the last `##` section of this file is
    over the limit, each of its units lists the marker of every bullet entry appended after it
    until a `##` follows.
  - **Update (lode-nsq11, 2026-11-28):** this decision is reversed. The index is RETIRED on a
    maintainer ruling and its scripts are deleted, so nothing in this entry or its markers above
    is live; look a decision up with `grep` over `docs/`. The record is the `lode-nsq11` Update on
    the entry "docs-index: usage evaluation, verdict, and ranked agent-input alternatives"
    (`lode-a55l6`).

