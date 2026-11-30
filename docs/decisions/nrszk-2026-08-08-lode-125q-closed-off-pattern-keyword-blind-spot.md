---
id: nrszk
date: 2026-08-08
status: decided
supersedes: []
related: []
---
- **2026-08-08 (`lode-125q`) — closed off-pattern-keyword blind spot (1) in
  `tests/test_decisions_supersession_markers.py`; blind spot (2) filed as its own ticket, not folded
  in.** `lode-hg49`'s review had to hand-restore a `docs/decisions.md` entry that a prior commit
  silently rewrote in place using a bold-span lead-in beginning with the word AMENDMENT —
  structurally identical to the Retracted/lode-x bold-parenthetical shape the gate's own docstring
  says a *new* shape should catch, but `_OFF_PATTERNS`' keyword alternation had no
  `Amendment`/`AMENDMENT` entry, so it slipped through. Fixed: `Amendment`/`AMENDMENT` added to the
  alternation, with a sabotage-test line using the exact `lode-hg49` lead-in shape proving the scan
  now fires. Checked first that no legitimate `docs/decisions.md` prose opens a bold span,
  parenthetical, or blockquote with that word (one hit, `charter amendment` — ordinary lowercase
  mid-sentence narrative, matched by neither the case-sensitive keyword nor the span anchor).

  **Both cases had to be listed explicitly, and the alternation must stay case-SENSITIVE.**
  Case-insensitivity is not an option: it would false-positive on ordinary parenthesised lowercase
  narrative such as "(superseded -- see below)", which
  `test_off_pattern_scan_ignores_lowercase_narrative_prose` already pins. Two consequences worth
  knowing (`lode-125q`'s review): (a) the alternation's other four keywords still carry only their
  TitleCase form — the all-caps stale-flag keyword that *is* covered is covered by a **separate**
  `_OFF_PATTERNS` entry, not by the alternation — so an all-caps RETRACTED/OBSOLETE/FALSIFIED/
  OUTDATED lead-in remains uncaught, the same bug class as this one, tracked as `lode-bv9o`;
  (b) that separate bare-word entry makes the all-caps spelling of that one keyword unwriteable
  *anywhere* in this file, prose about the gate included — which is why this paragraph spells it
  around rather than quoting it, and why an entry documenting these shapes must describe them rather
  than reproduce them verbatim.

  That leaves blind spot (2) — `lode-nlk6`'s documented limitation that no check here can detect a
  *silent* in-place rewrite, since every check keys on an artifact a marker leaves behind and a
  silent rewrite leaves nothing to key on. It has now bitten once for real (the `lode-hg49` incident
  above). **Deliberately not folded into this ticket**: closing it means diffing an entry's text
  against its own git history, a materially different and more expensive check than the text-scan
  fix above, and worth its own acceptance criteria and non-vacuity proof rather than being rushed in
  alongside a keyword-list tweak. Filed as `lode-rl6s` (`discovered-from lode-125q`, independently
  buildable — not blocked on anything).

  **Update (`lode-bv9o`, 2026-08-08):** consequence (a) is closed. The alternation now carries both
  the TitleCase and the all-caps spelling of *every* keyword in it, and — on this ticket's review —
  derives the two spellings from a single keyword tuple instead of listing each twice by hand, so
  the "both cases, never lowercase" rule is stated once and the next keyword cannot land
  half-applied the way this one and `lode-125q` each did. Non-vacuity is per keyword: dropping any
  one all-caps variant makes the sabotage test go red, and that test now checks each shape
  line-by-line rather than by a total count, which a single line matching two patterns could
  otherwise have satisfied while another matched none. Case sensitivity is unchanged and still
  load-bearing. Consequence (b) is unaffected — the bare-word entry stands (it now merely overlaps
  the group for that one keyword), and that spelling remains unwriteable anywhere in this file.

