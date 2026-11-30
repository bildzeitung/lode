---
id: vuoyc
date: 2026-08-05
status: decided
supersedes: []
related: []
---
- **2026-08-05 (lode-nwqb) — REJECTED: replacing `gate-lib.sh`'s `--no-advisory` sentinel with an
  assignment-prefix binding (`GATE_ADVISORY_LINES=... . gate-lib.sh`).** Filed while reviewing
  `lode-ysr6`, which adopted the source-positional-args shape (see the entry immediately above) plus
  the `--no-advisory` sentinel. The alternative: bind the advisory through a variable-assignment
  *prefix* on the source command instead of positional args — `gate-lib.sh` reads
  `GATE_ADVISORY_LINES` and `mapfile`s it into `GATE_ADVISORY`; "no advisory" becomes the natural
  unset default, so the sentinel, its enumerate-and-assert sweep, that sweep's non-vacuity proof, and
  the per-consumer sentinel comments all disappear.
  - **Re-measured empirically on bash 5.2.21 (not taken on the ticket's word, per its own AC):** a
    prefix assignment on a `source`/`.` command does **not** persist into the calling shell in
    default mode (`GATE_ADVISORY_LINES` reads unset immediately after the source returns) but **does**
    persist under `set -o posix` (confirmed: it survives with the exact value intact). `.` is a POSIX
    special builtin, and the persistence of assignment prefixes on special builtins is specified
    behaviour, not an accident of this bash build.
  - **Decided: keep the `--no-advisory` sentinel.** Three reasons, weighed together rather than any one
    being decisive:
    1. This is a redesign of finished, gated, behaviour-verified shared gate infrastructure, not a
       review cleanup — `lode-ysr6`'s own ticket text said "decide before building," and a reviewer
       swapping the already-decided mechanism wholesale is out of remit for a follow-up ticket to do
       unilaterally without a fresh, deliberate decision. This entry is that decision, and it declines.
    2. The measured mode-dependent persistence trades one *documented, already-tested* subtlety (the
       positional-parameter restore behaviour `lode-ysr6` already covers) for a *less-known,
       mode-dependent* one. No consumer runs POSIX mode today, but this is the same class of
       bash-vs-sh divergence `lode-zlg8` exists to guard against — swapping a known hazard for a
       differently-shaped one is not a demonstrated improvement.
    3. It loses the bash array at the point the value is built: advisory lines become a
       newline-joined string that must be reconstituted with `mapfile`, which is more machinery, not
       less, exactly where `lode-ysr6` was trying to remove machinery.
  - Honest assessment carried over from the ticket that raised this: the prefix-binding shape is
    arguably cleaner at consumer call sites (no sentinel token to remember), but "arguably cleaner
    at the call site" was not enough to outweigh points 1–3 above. Recorded here, and in
    `scripts/gate-lib.sh`'s own header, so this is not rediscovered a third time.
