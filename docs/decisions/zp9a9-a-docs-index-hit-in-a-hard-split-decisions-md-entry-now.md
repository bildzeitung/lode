---
id: zp9a9
date: 2026-11-19
status: decided
supersedes: []
related: []
---
- **A docs-index hit in a hard-split `decisions.md` entry now names the entry's Update markers
  (`lode-funp`).** The chunker hard-splits a top-level entry over `MAX_UNIT_BYTES` (16384 bytes) at
  blank-line paragraph boundaries, so an Update marker appended at the end of such an entry can sit
  in a different unit from the stale claim a query matched, and the reader who reads only that range
  sees the claim with no correction.
  - **Measured (2026-11-18).** Of 145 entries in `docs/decisions.md`, 2 exceed the limit: the
    review-architecture entry from line 389 (57,686 bytes, 21 markers) and the `/land` worktree GC
    entry from line 1351 (19,992 bytes, 1 marker). The problem was real, not a guard-only case.
  - **Decided (builder's pick, option (b) of the ticket; the measurement made it plain).**
    `scripts/docs_index_query.py` prints, under any hit that is one chunk of a split entry, a `NOTE`
    line listing every marker line number in the entry. The note is derived at output time from the
    file, so the chunker's tiling invariant (units gapless and non-overlapping, body equal to the
    line range) is untouched. The entry is found as the block between the structural lines (any
    heading, any top-level bullet) either side of the hit, and a hit is a split piece when it lies
    strictly inside that block; the test makes no assumption about how the file is chunked.
  - **Corrected at technical review, before landing.** As built, the lookup returned nothing for any
    file with an ATX heading, on the premise that `decisions.md` has none and is chunked at bullets
    directly. It has one — the H1 title on line 1 — and reaches its bullets through the heading
    unit's hard-split, so the note never printed for the one file it was written for; the fixtures
    had no title line and passed. The same premise stood in the chunker's module docstring, now
    corrected. The built version also listed only the first eight markers, which on the line-389
    entry left the thirteen newest unlocatable. A test now runs the lookup over the real file.
  - **Not taken.** (a) copying markers into sub-units breaks the tiling invariant; (c) an authoring
    rule would not cover the existing markers and rests on the author knowing the entry is
    oversized; (d) cannot know which paragraph a marker corrects.
  - **Update (lode-skv8, 2026-11-21):** "It has one" in the technical-review bullet above no longer
    holds: this file now has `##` sections as well as the H1, and entries are appended after them.
    The chunker cuts each such entry into its own unit; the rule is in the `lode-skv8` Update on
    the `lode-t6o1` entry. The lookup described here is unchanged: those units start on a
    top-level bullet, which is a structural line.
  - **Update (lode-pe38, 2026-11-23):** "The entry is found as the block between the structural
    lines" in the Decided bullet above no longer holds for one case, and "makes no assumption
    about how the file is chunked" no longer holds with it: a `##` section of this file that the
    chunker cut at the headings inside it is one entry, and the lookup asks the chunker for that
    section's range. The rule is in the `lode-pe38` Update on the `lode-t6o1` entry. No section
    of this file is cut that way today.
  - **Update (lode-tb0j, 2026-11-23):** "that the chunker cut at the headings inside it" in the
    `lode-pe38` Update above no longer holds: every `##` section of this file over
    `MAX_UNIT_BYTES` is one entry, with a heading inside it or without. The rule is in the
    `lode-tb0j` Update on the `lode-t6o1` entry. No section of this file is over the limit today.
  - **Update (lode-8cp63, 2026-11-25):** "under any hit that is one chunk of a split entry" in the
    Decided bullet above no longer names every hit that gets the `NOTE`: a hit at or after the
    first `##` of this file also gets it for the Update markers below it, up to the next `##`,
    whether or not an entry was split. The line now reads "see the Update markers at line ...".
    The rule and its limits are in the `lode-8cp63` Update on the `lode-t6o1` entry.
  - **Update (lode-nsq11, 2026-11-28):** the docs index is retired and the chunker and query
    script are deleted, so no `NOTE` is printed any more. The record is the `lode-nsq11` Update
    on the entry "docs-index: usage evaluation, verdict, and ranked agent-input alternatives"
    (`lode-a55l6`).

