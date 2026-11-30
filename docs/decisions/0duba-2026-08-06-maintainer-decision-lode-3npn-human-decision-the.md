---
id: 0duba
date: 2026-08-06
status: decided
supersedes: []
related: []
---
- **2026-08-06 (maintainer decision, `lode-3npn`) — HUMAN DECISION: the rich Console "consequences
  under test" are canonicalized BY KIND — the design conclusion stays in `docs/stack.md` and
  `src/lode/cli.py`; the underlying mechanism is stated in full exactly once, in
  `tests/test_cli_console.py`.** `lode-3npn`'s acceptance criterion 1 reserved this for a human, and
  the reservation was real: consequence (a) — colour is off under `CliRunner` because pytest's
  default capture had already replaced stdout **by import time**, not because CliRunner's sink is not
  a TTY, and `pytest -s` from a real terminal freezes it the other way and leaks ANSI — is arguably a
  DESIGN fact `stack.md` legitimately owns, since it is *why* `cli.py` has no test seam. Consequence
  (b) (`monkeypatch.setenv("NO_COLOR", ...)` after import is a silent no-op, so that path must be
  asserted in a subprocess) is pure test mechanics and was never contested.
  - **Why not the binary the ticket posed.** The ticket framed this as "stack.md keeps its own full
    copy of (a), or delegates like the other two". Consequence (a) splits cleanly instead: the
    *conclusion* (one process-wide Console, no test seam, and that this is forced rather than chosen)
    is what `stack.md` and `cli.py` each need locally and in their own words; the *mechanism*
    (import-time stdout replacement, `pytest -s` leaking ANSI) is what neither needs to restate.
  - **What this buys.** It honours CLAUDE.md's docs-are-source-of-truth rule without a third full
    restatement — the exact topology that already forced two correction passes over this material
    (lode-kq4v -> lode-1f5u -> lode-qv91: three independent full statements, no anchor). It also
    satisfies the ticket's criterion 3 (a reader of production source still learns from `cli.py` why
    there is one process-wide Console and no test seam) without reopening criterion 4 (no fork of
    lode-qv91's canonical mechanism block in `tests/conftest.py`).
  - **Rejected: full collapse** (test file canonical for both, `stack.md` reduced to a pointer) —
    it puts a design fact's canonical home under `tests/` rather than `docs/`, against CLAUDE.md.
    **Rejected: `stack.md` keeps (a) wholesale** — two full statements of (a) surviving by decision
    is the same fork topology, just sanctioned.

