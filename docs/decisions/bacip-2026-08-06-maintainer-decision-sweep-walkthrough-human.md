---
id: bacip
date: 2026-08-06
status: decided
supersedes: []
related: []
---
- **2026-08-06 (maintainer decision, `/sweep` walkthrough) — HUMAN DECISIONS: the `land-lock.sh`
  ownership cluster (`lode-yuwt` / `lode-l7mj` / `lode-cp4o`) resolves as one decision, not three.**
  These three tickets were surfaced together by a `/sweep` pass and stepped through with the
  maintainer in that order deliberately: `lode-l7mj`'s own text says "Evaluate together" with
  `lode-yuwt`, and `lode-yuwt`'s deeper option **dissolves** `lode-l7mj` rather than fixing it, so
  deciding `lode-l7mj` first would have built something the other ticket then deletes.
  - **`lode-yuwt` — DECIDED: the ownership check becomes an INVARIANT of `scripts/land-lock.sh`.**
    `acquire` writes the token file; `heartbeat`/`release` read it themselves. This collapses all
    per-call-site threading to zero — `land/SKILL.md`'s four read-back sites and
    `scripts/land-merge-one.sh`'s optional 3rd positional — so a future call site cannot silently
    lose the check by forgetting an argument. This is the option lode-q9pm's review considered and
    **deferred, not rejected**; it is now taken.
    - **The hazard that blocked it, and how it is closed:** `land-lock.sh`'s release contract
      permits a caller that never held the lock to call `release` harmlessly. A naive self-reading
      `release` would, after a FAILED acquire, read the *previous* pass's token, match the live
      record, and delete a lock it never held — strictly worse than the argument form. **Decided
      remedy: `release` refuses unless `acquire` succeeded in the SAME invocation** — a control-flow
      gate, chosen over the alternative of per-pass token-file scoping because it makes the
      guarantee structural rather than a naming/lifecycle discipline. Today's argument form is safe
      from this hazard only by accident of `land/SKILL.md`'s skipped-tick path exiting 0 before
      reaching any `release`; the invariant must not inherit that dependence.
  - **`lode-l7mj` — DECIDED: shape (c). Folded into `lode-yuwt` and closed as subsumed.** The bug:
    Section 0 persists the pass's own token to `$STATE_DIR/land-lock-token`, and Section 1's
    `rm -rf "$STATE_DIR"` (lode-wjw4's per-pass scratch hygiene) deletes that exact directory before
    any consumer reads it — so `MY_TOKEN` resolves empty at all four read-back sites, `land-lock.sh`
    treats empty exactly as absent, and **the ownership check lode-q9pm exists to provide has never
    actually run in production.** Verified live on the 2026-08-06 pass (`ls .git/land-state` after
    Section 1: no such directory). Shapes (a) (move the token write after the wipe) and (b) (preserve
    the one file across the wipe) were both rejected in favour of (c) because the `lode-yuwt`
    invariant leaves no `$STATE_DIR`-resident token to wipe at all — the bug ceases to exist rather
    than being patched. **An interim fix was explicitly considered and declined:** the exposure needs
    a concurrent second lander to bite, and `/land` is documented to run on ONE machine, so the
    interim would buy a throwaway edit plus a regression pin that `lode-yuwt` must then unwind.
    - **`lode-yuwt` inherits `lode-l7mj`'s acceptance criteria 1-5**, two of which are load-bearing
      and must not be softened: **verification BY EXECUTION, not by reading** (run Section 0 then
      Section 1 as separate Bash invocations, then read the token back exactly as Section 2a does),
      and a **MECHANICAL** regression pin — the three existing lode-q9pm pins are *textual* (they
      prove the call sites spell `"$MY_TOKEN"`) and are blind to this bug by construction, so a
      fourth pin of that shape does not count.
  - **`lode-cp4o` — DECIDED: SPLIT. The heartbeat-gap half folds into `lode-yuwt`; the measurement
    half stays `deferred`.** `LAND_LOCK_STALE_SECONDS` **stays at 1800s.**
    - **Folded in now:** heartbeat call sites covering gap (a) (acquire -> the first Section 2a
      heartbeat, spanning Section 1's networked `bd dolt pull` + `git fetch` and Section 1a's
      queue-size-dependent merge-base graph) and gap (c) (last heartbeat -> release at the end of
      Section 4 — the re-gate plus `git push trunk`, per-ticket `bd close`, per-ticket
      `epic-completion-check.sh`, networked `bd-dolt-push.sh`, branch deletes and the worktree-GC
      sweep). Gap (c) is the worst of the three: ordinary green path, scales with landed-ticket
      count, and it is exactly when `trunk` is being written. Done now because `lode-yuwt` puts
      `land-lock.sh` on the operating table anyway.
    - **Left deferred:** instrumenting a real distribution of `land-review` dispatch durations (the
      unmeasured 2a->2a interval) and re-deriving the default against a measured p99. The failure
      asymmetry is what makes 1800s the safe place to sit while unmeasured: too LOW reclaims a live
      lock and puts two landers on `trunk` (unbounded); too HIGH only delays landing a few `/loop 5m`
      ticks (bounded, self-healing, explicitly not latency-critical).
    - **`lode-yuwt` also settles the interaction `lode-cp4o` flags:** a heartbeat that does not check
      it still OWNS the lock lets a losing pass keep re-stamping the winner's record, making a
      two-lander state self-concealing. Under the invariant, `heartbeat` reads the token itself, so
      that concealment path closes as a side effect.
  - **Update (`lode-yuwt`, 2026-08-07)** — the `lode-yuwt` half of this entry is **withdrawn**, and
    with it the `lode-l7mj` folding and the `lode-cp4o` heartbeat-gap folding. The invariant shape
    decided above is not implementable, and the reasoning that picked it over the argument form does
    not survive contact with where the token actually lives. See the 2026-08-07 entry below for the
    replacement. What stands unchanged from this entry: the `lode-l7mj` bug diagnosis and its live
    verification, `lode-l7mj`'s acceptance criteria 1-5 (including the two load-bearing ones),
    `LAND_LOCK_STALE_SECONDS` staying at 1800s, and `lode-cp4o`'s measurement half staying deferred.

