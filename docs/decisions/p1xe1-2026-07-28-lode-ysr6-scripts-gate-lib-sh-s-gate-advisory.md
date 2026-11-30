---
id: p1xe1
date: 2026-07-28
status: decided
supersedes: []
related: []
---
- **2026-07-28 (lode-ysr6) — `scripts/gate-lib.sh`'s `GATE_ADVISORY` contract made structural, not
  an ordering convention.** `GATE_ADVISORY` used to be set by a separate `GATE_ADVISORY=(...)`
  statement each consumer wrote below its own source line, so a `gate_could_not_run` call site placed
  above that statement still exited 2 with a correct banner while silently emitting only half the
  contract — and nothing mechanical caught it: not `set -u`, not shellcheck, not the library's own
  tests. **Decided: bind `GATE_ADVISORY` at source time instead**, from positional arguments on the
  source line itself (`. gate-lib.sh "advisory line 1" "advisory line 2"`) — the assignment becomes
  part of the `source` command, so there is no longer a separate statement for a call site to sit
  above.
  - **Correction the original proposal did not anticipate, verified empirically on bash 5.2:** `source
    file` with ZERO trailing tokens does not clear `$@` inside `file` — it inherits the calling
    script's own positional parameters unchanged. A naive, unconditional `GATE_ADVISORY=("$@")` would
    therefore have leaked a no-advisory consumer's own CLI argv (e.g. `release-bump.sh`'s range
    argument) into the advisory trailer. Closed by requiring an explicit `--no-advisory` sentinel:
    every consumer now passes either its advisory strings or that literal sentinel, never nothing — a
    narrower discipline than the old ordering convention, and swept once per consumer file by
    `tests/test_gate_lib.py`.
  - **Weighed and rejected: keeping the separate assignment because it reads better.** The ticket
    raised this explicitly — a plain `GATE_ADVISORY=(...)` near the top of a consumer is arguably
    easier to read than threading two strings through a source line. Overruled because the two are
    not comparable: the readability cost is paid once, visibly, by whoever writes the source line,
    while the ordering hazard was silent and unpoliceable by any of the three mechanisms above. The
    ticket also predicted the positional-parameter restore behaviour would need its own comment to be
    safe; it does, and the header carries it. Recorded here so the trade is not rediscovered a third
    time: the header states the outcome, not the alternative that lost.
  - **`scripts/gate-lib.sh`'s header comment (its `GATE_ADVISORY` section) is the OPERATIVE copy** —
    the full usage contract, the bash-5.2 verification and the enforcement story live there, and are
    corrected in place as the mechanism changes. The prose above is this log's dated snapshot of what
    was decided and why; if the contract later changes, it changes in the header, and this entry gets
    a dated supersession marker rather than a rewrite (see this file's preamble). (Recorded late:
    `lode-ur6o` was normalizing this file when `lode-ysr6` landed, so `lode-ysr6` left the record in
    the header and `lode-szgb` folded it in here afterwards.)
