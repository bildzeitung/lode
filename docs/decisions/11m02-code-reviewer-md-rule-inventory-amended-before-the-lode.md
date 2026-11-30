---
id: 11m02
date: 2026-11-21
status: decided
supersedes: []
related: []
---
- **code-reviewer.md rule inventory amended before the `lode-w18a.9` cut: repeats collapsed to one
  entry, 12 unpinned rules and 7 short pins fixed (`lode-w18a.10`, 2026-11-21, maintainer ruling).**
  `lode-w18a.5` added the approved 111-entry inventory to `tests/instruction_rules.json`; its review
  found that the list pinned retellings of one rule as separate entries (which `lode-w18a.9` may not
  delete to make a cut fit) and left distinct rules unpinned (which a cut could remove with the gate
  green). The amended list goes back to the maintainer for re-approval (`lode-9d9t`) before
  `lode-w18a.9` cuts.
  - **Decision 1: option (b), collapse each repeated rule to one entry**, pinned on the copy that
    should survive the cut. Chosen over keeping the list as approved, which would have left the
    repeats un-cuttable. Entries removed (16) and the entry that now carries each rule:
    `never-land-no-merge-close-push-trunk`, `ap-never-commit-beads-jsonl` into `never-write-trunk`
    (its phrase now runs on to the `.beads/*.jsonl` clause);
    `ready-for-code-review-label-guard` into `only-ready-for-code-review-tickets` (phrase extended
    through "I stop and report"); `ap-no-external-tracker-writes` into `no-external-tracker-write`;
    `ap-no-worktree-remove-of-own` into `never-clean-up-own-launch-worktree`;
    `gate-foreground-no-run-in-background-no-monitor`, `no-deferring-closing-message` and
    `run-every-gate-foreground-read-output` into `never-background-gate-or-end-turn-pending`;
    `technical-review-by-non-author` into `ap-never-review-own-build` (kept because the ruling also
    asks for that pin to be lengthened); `ap-no-ready-for-land-on-red-or-escalation` into
    `gates-green-before-ready-for-land` and `escalation-remove-label-add-land-escalated` (its
    phrase now starts at "**do not** mark `ready-for-land`");
    `ap-never-drive-builders-worktree` into `review-in-own-launch-worktree-not-builders`;
    `ap-no-gold-plating` into `simplest-thing-review-removes-overdesign`;
    `ap-no-skipping-code-review-or-unverified-findings` into the `code-review-*` entries and
    `no-handrolled-substitute-for-code-review`;
    `ap-no-invoking-correctness-review-workflow` into `no-correctness-review-workflow`;
    `ap-discovered-from-for-blocked-followup` into the new
    `blocked-followup-is-blocks-not-discovered-from`, pinned on step 4's copy of the rule (the
    `out-of-scope-work-own-bd-issue-deliberate-dep-type` pin stops before it);
    `ap-assuming-launch-worktree-clean` into `isolation-guard-first-action`,
    `recycled-worktree-guard-before-fetch`, `isolation-failure-stop-no-self-rescue` and
    `script-exit-127-126-bootstrap-gap-stop`. `ap-no-empty-diff-review` stays: no earlier entry pins
    it.
  - **One anti-pattern bullet is not a pure repeat, so part of it keeps a pin** (found in technical
    review). The "do not invoke the Workflow" half of the `correctness-review` bullet repeats step 4,
    but its last sentence (do not ask for pre-computed findings, do not caveat the review for the
    Workflow's absence, do not lower scrutiny) is stated nowhere else in the file. The new entry
    `ap-workflow-absence-no-caveat-no-lowered-scrutiny` pins that sentence. With it and the
    `blocks` entry above, the list is 111 entries again.
  - **Decision 2: an entry for each of the 12 unpinned distinct rules** (14 entries, since the
    "Nonzero means STOP (lode-6wgc)" line and the off-trunk merge-base clause each occur at two
    sites): the rescue ref named in the hand-off; the quick-card "flag violations" row; never
    recording a `land_head` the remote lacks; amend-the-reformat and never gating a tree still being
    edited; quoting the mermaid message instead of inventing a cause; the STOP lines; the stacked
    branch merge-base; `check-review-head.sh` exits 2 and 4; a non-Fable announced ID; flagging
    uncertainty; no separate `git fetch` before the checkout script; and the pre-`lode-0yfn` pytest
    fallback.
  - **Smaller points:** the pins of `escalation-annotate-and-dolt-push`,
    `no-dangerously-disable-sandbox-retry`, `review-head-malformed-note-not-drift`,
    `all-three-buckets-last-gate`, `env-builds-itself-no-shared-build-state`,
    `docs-nit-file-repo-relative` and `ap-never-review-own-build` are lengthened so each runs through
    the operative part of its rule. Every phrase matches exactly once in `code-reviewer.md`, outside
    any fenced block.
  - **Update (lode-w18a.11, 2026-11-21, maintainer):** the amended inventory is approved with these
    changes, built as an edit to `tests/instruction_rules.json` (`lode-w18a.10` and `lode-low0` had
    both landed). Both `Nonzero means STOP (lode-6wgc)` pins are kept (two separately pinned
    re-assert steps, worded differently). The stacked-branch merge-base keeps only
    `stacked-branch-off-trunk-merge-base-code-review`; `stacked-branch-off-trunk-merge-base-hand-pass`
    is dropped (one rule stated twice). The new `background-gate-means-listed` entry pins the list of
    means in the background-gate bullet (no `run_in_background: true`, no `Monitor`, no `&`/`nohup`,
    no closing message that defers the result), so the cut cannot drop it with the gate green. Both
    technical-review additions (`blocked-followup-is-blocks-not-discovered-from`,
    `ap-workflow-absence-no-caveat-no-lowered-scrutiny`) are accepted, and collapsing
    `technical-review-by-non-author` onto `ap-never-review-own-build` is accepted (the intro copy,
    "The split is the point: ...", then line 21 of `code-reviewer.md`, becomes cuttable). The two
    `lode-low0` rules get entries, `ruling-record-mechanism-traced-or-labelled` and
    `decision-ticket-failure-traced-before-filing`, each phrase matching once outside fenced blocks.
    The `code-reviewer.md` inventory is 113 entries (the 111 above, minus one, plus three). The two
    criteria (one entry per repeated rule, on the surviving copy; a pin runs through the operative
    part of its rule) apply to every inventory and are stated in `docs/agents-workflow.md`. No
    further re-approval is needed: closing `lode-w18a.11` unblocks `lode-w18a.9`.

