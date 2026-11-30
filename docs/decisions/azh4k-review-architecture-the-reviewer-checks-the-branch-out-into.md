---
id: azh4k
date: 2026-07-09
status: decided
supersedes: []
related: []
---
- **Review architecture — the reviewer checks the branch out into its own worktree; the `git -C
  <builder-worktree>` architecture is retired (lode-k5e, lode-8k3).** Both `code-reviewer` (its
  technical review) and `coding`'s rebase-pickup cycle used to stay in their own launch worktree and
  drive the *builder's* existing worktree in place via `git -C <path>`, reasoning that `EnterWorktree`
  into a path-entered worktree was refused for a worktree-isolated subagent. **That premise was
  falsified by a direct probe (2026-07-09):** `EnterWorktree(path=…)` reports success, but a separate
  isolation guard still hard-pins `Bash`/`Edit`/`Write` to the agent's own launch worktree regardless —
  so `git -C` was never a workaround for a nonexistent constraint, the constraint (no writing outside
  the launch worktree) is real, and it was never possible to `EnterWorktree` around it either way.
  Worse, `git -C` alone can only *read* the builder's worktree; every `code-reviewer` fix had to go
  through a `bash` single-match-replacement workaround (`Edit`/`Write` can't reach `$WT`), and a launch
  worktree freshly branched off `trunk` HEAD has an *empty* diff against the builder's actual branch —
  so `/code-review`/`/simplify` (both cwd-relative, no working-directory argument — they always review
  the current tree and cannot be pointed at another worktree's directory — even though a base/target
  rev-range or file/branch IS accepted, which is exactly why the explicit `trunk...HEAD` below works)
  silently reviewed **nothing**
  (lode-k5e), a false-green that six of six fan-out reviewers missed on one observed day. Separately,
  `coding`'s rebase-pickup cycle had *no* mechanism at all for writing a conflict resolution once it
  hit the same guard, so it escalated every conflict to a human — including trivially mechanical ones
  (lode-8k3) — undermining `/code`'s "no manual nudge needed" claim.

  **Decision: fetch `origin/land/<id>` and check it out into the agent's *own* launch worktree**
  (originally `git fetch origin land/<id> trunk && git checkout -B land/<id> FETCH_HEAD`, or `--detach`
  if that branch name happened to be checked out elsewhere — see the lode-em6v update below for why the
  bare name and the detach fallback were retired), instead of reaching into the builder's worktree at
  all. Builders themselves never contend for the name: they work on `worktree-agent-<hash>` branches and
  only *push* `land/<id>` as a remote ref. Once checked out locally, `Edit`/`Write`/`nox` all work
  natively — no guard to work around — and `/code-review high --fix trunk...HEAD` / `/simplify` see the
  real diff (the explicit `trunk...HEAD` base matters: `checkout -B` leaves no upstream, and
  `/code-review`'s own fallback base is `main...HEAD`, the wrong default branch for this repo).
  `coding`'s rebase pickup gets the identical treatment and, as a consequence, gains a real capability: a
  **mechanical** conflict (both sides add independent, non-overlapping content) is now resolved directly
  with `Edit` and the rebase continues; a **genuine disagreement** (the two sides changed the same
  content incompatibly) still aborts and escalates — that remains a deliberate judgment boundary, not a
  tool-guard consequence, and it should stay that way even though the tooling limitation that used to
  force *every* conflict down that path is gone.

  **Update (lode-em6v): the "no `land/<id>` branch is ever checked out elsewhere" assumption above held
  only for a single isolated cycle, not in steady state.** Neither `code-reviewer` nor `coding`'s rebase
  pickup ever removed its own launch worktree when it finished, so a *second* review/rebase cycle on the
  same ticket (or one that ran later, after the first cycle's worktree was simply left on disk) found
  `land/<id>` already checked out and fell back to `git checkout --detach FETCH_HEAD`. A detached
  worktree owns no branch ref, so back when `/land`'s worktree GC was still branch-name-keyed (walking
  `git worktree list --porcelain`'s `branch refs/heads/...` lines, or enumerating branch refs directly)
  it structurally could not see it — at the time, the only net that ever caught it was a separate
  by-SHA/by-detached-state sweep, added in lode-mxeu specifically because the name-keyed sweep couldn't
  see a worktree with no branch. (lode-jiyk has since **unified** those *two* worktree sweeps — and only
  those two — into a single loop keyed on HEAD-sha ancestry, which is why both are described here in the
  past tense.) Worse, the leak was self-compounding: every leaked worktree was exactly the "already
  checked out elsewhere" state that forced the *next* cycle onto the same detaching path.

  The actual fix is on the agent side, not `/land`'s: `code-reviewer` and `coding`'s rebase pickup now
  check `land/<id>` out under a local name suffixed with their own launch worktree's directory name
  (e.g. `land/<id>--agent-<hash>`), which is unique by construction, so the
  collision — and with it the detaching fallback — can no longer arise. The suffixed name still starts
  with `land/`, but `/land`'s worktree GC (lode-jiyk) doesn't match on that prefix, or on any branch
  name at all, any more: it reclaims any worktree under `.claude/worktrees/` that is **unlocked** and
  whose **HEAD commit** is already an ancestor of `trunk` (`git merge-base --is-ancestor`), so this
  worktree is reclaimed exactly as it always was, once merged into trunk. That name-independence is
  scoped to the worktree loop only — `/land`'s dangling-**ref** backstops still match `land/*` and
  `worktree-agent-*` by name (they must: `refs/heads/*` is shared with human branches, so a name-blind
  "delete any merged local ref" would eat them too). One `/land` sweep did have to follow the rename,
  though: the dangling-**ref** sweep over `land/*` keys on an **exact** name match against `git
  ls-remote`'s listing to decide "remote gone ⇒ stale", and a suffixed `land/<id>--agent-<hash>` can
  never equal origin's `land/<id>` — left alone, its keep-the-in-flight-ref arm becomes dead code and
  the sweep silently degrades into "delete every `land/*` ref not currently checked out", taking an
  in-flight ticket's unpushed commits with it the moment its worktree goes away by any route. It now
  strips the suffix (`${BR%%--*}`, safe because a bd id never contains `--`) before comparing, restoring
  the original semantics for both the suffixed and the bare shape. A detached worktree is still caught,
  by that same HEAD-sha-ancestry test — as defense against a crash mid-cycle, not steady-state
  operation, since the rename means the detach fallback no longer fires at all. The mechanism of record
  for all of the above is [`.claude/skills/land/SKILL.md`](../../.claude/skills/land/SKILL.md#4-land-the-survivors)
  §4 — check this prose against it, not the other way round.

  **Accepted costs:** (1) the reviewer's launch worktree has no venv, so `./scripts/python-init.sh`
  rebuilds one every review — a few extra seconds per review, not a correctness issue. (2)
  `metadata.review_worktree` is now vestigial for the reviewer and the rebase pickup — neither opens it
  — but it is **not** removed from the hand-off: `/land`'s worktree GC still keys off it to reclaim the
  builder's local worktree after a clean land, so the builder keeps recording it. **Update (lode-h1vn)
  — superseded, below: that GC loop is deleted, so `review_worktree` is now vestigial outright —
  recorded by the builder, read by nobody. The builder's worktree is still reclaimed after a clean
  land, but by the backstop sweep, which discovers it from `git worktree list` instead.** `/code`'s
  step-1 stranded-review guard is re-keyed onto `metadata.review_head` instead (the field the reviewer
  actually consumes). (3) Uncommitted work left in the builder's worktree is now structurally invisible
  to the reviewer (it never opens that worktree at all) — accepted because the builder's hand-off
  contract already requires a clean tree before recording `review_head` (lode-tpt); if that contract is
  ever violated, this architecture can no longer even detect it as a "dirty builder worktree" the way
  the old `git -C` architecture nominally could (though in practice the old detection existed only in
  prose, not in a proven catch). (4) **Which `/code-review` resolves inside a subagent is now recorded
  and confirmed (2026-07-09), closing lode-k5e's acceptance criterion that was never written down**:
  it is the built-in first-party skill, not the marketplace `claude-plugins-official/code-review`
  plugin of the same name. The evidence is behavioral, not just nominal — `/code-review high --fix
  trunk...HEAD` wrote a fix directly to the reviewer's own working tree, which the marketplace plugin
  cannot do under any invocation: its `commands/code-review.md` scopes `allowed-tools` entirely to `gh`
  subcommands (`gh pr view`, `gh pr diff`, `gh pr comment`, …) and its whole flow is "review a GitHub
  PR, then comment back on it via `gh pr comment`" — there is no path from that command to a local
  working-tree edit, and a `land/<id>` branch has no PR to comment on in the first place. If the
  marketplace command ever shadows the built-in in some environment, this review step would silently
  no-op again in a new way (the same failure shape as the `git -C` false-green above).

  **Update (lode-axyq, 2026-07-20) — (4) is not wrong, it is STALE: an upstream dependency changed
  underneath it.** `/code-review` is now **USER-GATED** — a human keystroke can invoke it anywhere, but
  *no model context, main session or subagent, can invoke it at all*, regardless of cwd or which
  `/code-review` would resolve. Two independent confirmations: a direct keystroke test by the
  maintainer (it runs when typed), and its absence from the model-invocable skill listing handed to
  both subagents and the main session (so there is no `Skill`-tool handle and nothing resolves).

  **This does not impugn (4)'s 2026-07-09 behavioral test.** Both records are literally true, because
  the capability was removed between them, deliberately, by upstream. The Claude Code 2.1.215
  changelog entry reads verbatim:

  > Claude no longer runs the `/verify` and `/code-review` skills on its own; invoke them with
  > `/verify` or `/code-review` when you want them

  The installed version is exactly 2.1.215 (`claude --version`), and 2.1.215 is the newest published
  release, so nothing has restored it since. On 2026-07-09 the model *could* invoke `/code-review` and
  (4) recorded that faithfully; the upgrade to 2.1.215 removed it, which is why the breakage surfaced
  abruptly rather than having always been there. So the pipeline was never built on a false premise —
  this is dependency drift, not a design defect, and the earlier claim that step 1 "has been inert for
  every branch this pipeline has reviewed" is retracted: the inert window is only branches reviewed
  after the 2.1.215 upgrade.

  **This claim is therefore version-bound, and that is the one thing a future reader must not lose.**
  Every other file states it flatly ("unreachable from any model context") and points here; *here* is
  where the version pin lives. **WATCH ITEM [RETIRED 2026-07-21 — see the maintainer-decision note at
  the end of this thread; do NOT re-file a watch ticket for this]:** because this was a deliberate
  upstream product decision rather than a stable constraint, a later release could revise it or add an
  opt-in — re-check the changelog for an entry restoring model invocation before assuming this still
  holds. If it is restored, the correct fix collapses to simply un-breaking the old step 1 rather than
  keeping the hand-reasoned pass. **Tracked as lode-ebhk** so this does not live only as prose here — a
  watch item with no owner goes stale exactly the way (4) above did. Likely rationale for the removal (LIKELY — not stated in the changelog):
  `/code-review` and `/verify` are both expensive multi-agent skills and the `ultra` variant is
  separately billed, so gating them behind a human keystroke stops an autonomous agent firing them in
  a loop at unbounded cost.

  **Update (lode-ebhk, 2026-07-20) — re-checked; NOT restored, watch item re-affirmed.** Installed
  version is now **2.1.216** (`claude --version`), one release past the 2.1.215 regression recorded
  above, and 2.1.216 is the newest published release — confirmed against the local changelog cache
  (`~/.claude/cache/changelog.md`), whose newest heading is `## 2.1.216` with nothing newer beneath it.
  The 2.1.216 entry contains exactly one line touching `/code-review`: "Improved `/code-review ultra`
  empty-diff message to name the exact base ref and suggest passing an explicit base" — a cosmetic
  error-message improvement, not a restoration of model invocation. No entry in 2.1.216, nor anywhere
  else in the changelog, reverses or qualifies the 2.1.215 removal quoted above. **`code-reviewer.md`
  step 4's hand-reasoned correctness pass is therefore still the correct design, unchanged** — the
  acceptance (a) approach from lode-axyq stands, and nothing collapses back to the old direct-invocation
  step 1. Re-filed as **lode-cbc0** for the next check, per this entry's own instruction that a watch
  item with no owner goes stale as prose alone.

  **Update (lode-cbc0, 2026-07-21) — re-checked; NOT restored, watch item re-affirmed again.**
  Installed version is still **2.1.216** (`claude --version`) — no release has shipped since the
  lode-ebhk check the day before — and the local changelog cache
  (`~/.claude/cache/changelog.md`) confirms `## 2.1.216` is still the newest heading, with nothing
  newer beneath it. The 2.1.216 entry's sole `/code-review`-touching line is unchanged: "Improved
  `/code-review ultra` empty-diff message to name the exact base ref and suggest passing an explicit
  base" — still cosmetic, still not a restoration of model invocation. Nothing in the changelog
  reverses or qualifies the 2.1.215 removal quoted above. **`code-reviewer.md` step 4's
  hand-reasoned correctness pass stands, unchanged.** Re-filed as **lode-01tv** for the next check.

  **Update (lode-01tv, 2026-07-21) — re-checked; NOT restored, watch item re-affirmed again.**
  Installed version has moved to **2.1.217** (`claude --version`) — one release past the lode-cbc0
  check earlier the same day — and the local changelog cache (`~/.claude/cache/changelog.md`)
  confirms `## 2.1.217` is the newest heading, with nothing newer beneath it. The 2.1.217 entry
  contains **no `/code-review`-touching line at all** (`grep -ni "code-review"` against the full
  changelog cache finds nothing under the `## 2.1.217` heading; the nearest hit above it is still
  2.1.216's cosmetic empty-diff-message line, unchanged from the prior check). Nothing in the
  changelog reverses or qualifies the 2.1.215 removal quoted above. **`code-reviewer.md` step 4's
  hand-reasoned correctness pass stands, unchanged.** Re-filed as **lode-fr6z** for the next check.

  **Update (maintainer decision, 2026-07-21) — watch item RETIRED; the re-file loop is struck.** By
  maintainer decision, the recurring re-check-and-re-file cycle (lode-axyq→ebhk→cbc0→01tv→fr6z) ends
  here: **lode-fr6z is closed and will not be re-filed, and no successor watch ticket is to be stood up
  for this.** This supersedes the standing WATCH ITEM directive above — treat the upstream user-gating
  of `/code-review` as settled and not expected to revert. `code-reviewer.md` step 4's hand-reasoned
  correctness pass is the standing design regardless of what upstream does, so nothing here depends on
  continued monitoring. If upstream ever does restore model invocation of `/code-review`, re-open this
  thread **on explicit request only** — do not re-create a self-perpetuating watch ticket to poll for
  it. (The version pin above stays as the historical record of when and why the capability was removed.)

  Either way, one thing stays rejected regardless of what upstream does: do **not** hand-roll a local
  copy of the bundled skill into a project-scope `.claude/skills/code-review/SKILL.md` to make it
  nominally invocable. That forks a prompt whose source we cannot see, drifts silently as the real
  skill gains features, and reads as official while being a local hand-roll — precisely how this class
  of bug regenerates under a new name. `code-reviewer.md` instead runs its own reasoned correctness
  pass (see `.claude/agents/code-reviewer.md` step 4 and `docs/agents-workflow.md`'s landing-loop
  section).

  **Update (lode-1fyb, 2026-11-14) — thread RE-OPENED on explicit maintainer request; upstream has
  restored model invocation.** On Claude Code 2.1.325, `code-review` is back in the `Skill` tool's
  listing for the main session and for a dispatched general-purpose subagent (both asked only whether
  it was listed; nothing was invoked). So the claims above and in the instruction files that it "never
  appears in the skill listing" and is "unreachable from any model context" no longer hold. Not yet
  verified: that a dispatched `code-reviewer` can invoke it against the checked-out `land/<id>` diff,
  and what a run costs. Whether the reviewer keeps the hand-reasoned pass, adds `/code-review`, or
  replaces the pass with it is an open human decision carried by `lode-1fyb` — a one-off decision
  ticket, not a successor watch ticket. Until it is decided, `code-reviewer.md` step 4 stands as
  written. The rejection of a hand-rolled project-scope copy, just above, is unaffected.

  **Update (lode-bldq, 2026-11-16) — DECIDED: option (b), `/code-review` at effort medium first, then
  the hand-reasoned pass.** The decision, both trials and the two open unknowns are recorded in the
  `lode-1fyb` entry at the end of this file; `code-reviewer.md` step 4 no longer stands as it was
  written when the update above was made.

  **Update (lode-905v, 2026-07-20) — the multi-agent bug hunt is rebuilt as a Workflow, invoked by the
  `/code` ORCHESTRATOR, not by the reviewer.** lode-axyq made the definitions honest about the loss
  above; this ticket restores the CAPABILITY without touching the two rejected paths (extraction from
  the Claude Code binary, a hand-rolled skill impersonating `/code-review` — both stay rejected).

  The first build attempt (superseded — see below) wired the workflow *inside* `code-reviewer.md` step
  4, on the assumption the reviewer's own dispatched context could invoke the `Workflow` tool. That
  assumption was checked and falsified: **two direct probes, both invocation-gated (a `ToolSearch`
  attempt, not just a tool-list inspection), on both a `coding` producer and a `code-reviewer`,
  dispatched the same way this pipeline dispatches every producer and reviewer (Agent tool, `isolation:
  "worktree"`), found `Workflow` absent from the tool set in both cases.** The `/code` orchestrator's
  own (main) session is the only context confirmed to reach it. So the boundary is main-session-only
  vs. every dispatched subagent, not a coding-vs-reviewer difference — and the agent registry's own
  "Tools: All tools" label for both subagent types is not a reliable guide to their actual runtime tool
  surface.

  **Update (lode-rlyx, 2026-07-27) — superseded: `/code` no longer invokes the workflow at all.
  Everything from here down to the lode-rlyx update at the end of this thread is the record of a
  design that was shipped and then removed; read that update before relying on any of it.**

  **Rescoped design (shipped): the orchestrator runs the workflow, the reviewer consumes its output as
  input.** `.claude/workflows/correctness-review.js` (FIND — one agent per correctness dimension:
  logic/edge cases, error handling, concurrency/ordering, API/contract misuse, test adequacy, sensitive
  data exposure — → VERIFY, a refute-biased skeptic per finding, default-refuted when uncertain → REPORT,
  ranked survivors; `pipeline()` over the dimensions so one dimension's findings verify while another is
  still finding, no barrier without a cross-item reason) is unchanged from the first attempt — its
  defect was *where it was invoked from*, not what it does, so it is salvaged rather than rewritten.
  What moved is the call site: `.claude/skills/code/SKILL.md` Phase 2 now runs
  `Workflow({ scriptPath: ".claude/workflows/correctness-review.js", args: { refRange: "trunk...land/<id>" } })`
  itself, right after verifying each builder's hand-off and right before dispatching that ticket's
  `code-reviewer`, and folds the surviving findings into the reviewer's dispatch prompt as
  **orchestrator-supplied, pre-computed candidates** — the reviewer still independently confirms each
  one against the real diff before acting on it (`.claude/agents/code-reviewer.md` step 4), and still
  runs its own hand-reasoned pass regardless of whether the workflow ran, errored, or returned nothing.
  This preserves the property that mattered from the start: the main session did not write the code
  under review, so an orchestrator-run correctness pass is still not the author's own review.

  **Concurrency (lode-2cf): one workflow call at a time, chosen over capping its internal fan-out.**
  The workflow fans one agent out per correctness dimension (six today) inside a *single* call; running
  two calls concurrently for two different tickets in a fan-out batch would silently double that
  fan-out on top of whatever builders/reviewers are already in flight, against the same memory budget
  `CODE_MAX_CONCURRENT_AGENTS` protects. `/code` Phase 2 runs each ticket's workflow call to completion
  before starting the next ticket's — the *reviewer dispatches themselves* still run concurrently as
  before, since each reviewer receives its own findings already computed and needs nothing further from
  the workflow once dispatched. Chosen over capping the workflow's own internal concurrency because it
  needs no new per-workflow knob and the added serialization is bounded (six agents' worth of one
  correctness pass per ticket, not a whole review pipeline).

  **The benchmark acceptance criteria remain open — both comparisons need a `Workflow`-capable session,
  which no producer dispatch is.** The ticket requires (a) a live head-to-head against a
  keystroke-invoked `/code-review high trunk...HEAD` on a real branch, and (b) a retrospective run
  against a genuine pre-upgrade review commit, with the exact verified ref ranges for five candidates
  already recorded on the ticket (`bd show lode-905v`) — best first candidate `b70be43`/lode-gpzn.13
  (`77960d8...22e4341`), which alone contains two distinct genuine correctness catches spanning two
  different dimensions. Neither comparison is buildable from a `coding` producer's dispatched context
  (this build's own re-probe reconfirmed `Workflow` absent, matching the first attempt) — (a) never was,
  since no model context can type a keystroke, and (b), even though the rescoped design makes the
  *production* wiring run from a `Workflow`-capable session, still needs a human (or the maintainer's own
  interactive session) to actually invoke it and record the result; a `coding` producer building this
  ticket is not that session. Do not declare parity or close this ticket's comparison criteria until both
  have actually been run and recorded here.

  **Update (2026-07-23) — both comparisons have now been run; the acceptance bar is reframed from
  parity to additive-value; the gate lands (lode-905v).** The retrospective (b) came back 2/2 and
  green (best candidate `b70be43`/lode-gpzn.13, `77960d8...22e4341`). The live head-to-head (a) was
  run by the maintainer's interactive session (runbook `specs/11-correctness-review-live-benchmark.md`):
  a keystroke `/code-review high trunk...HEAD` on `land/lode-568v.2 @ fe31ecf` (the
  "behavior-preserving LLMProvider seam" refactor) as the baseline, then the workflow 3× on the
  identical range, scored finding-by-finding by a fresh session (full table on `bd show lode-905v`).
  Result: **zero false positives across all three runs** — the refute stage killed every non-bug —
  and the workflow recalled the `lode config` ModelTier display regression (2/3 runs) and the
  batch-collect failure-isolation narrowing (1/3). It **missed the baseline's dominant finding in all
  three runs** (the Q&A synthesis timeout silently cut 600s → 120s), and worse, every run's finder
  *inverted* it — asserting trunk was unbounded when the Anthropic SDK's default client timeout is in
  fact 600s. That is a **systematic FIND blind spot** — finders trusting a diff's own
  "behavior-preserving" self-description instead of independently establishing prior behaviour
  (including implicit library defaults) — filed as **lode-eohb**, and distinct from the *stochastic*
  single-pass recall caveat **lode-p5gf**.

  **The decision: parity with `/code-review` is NO LONGER the bar — this supersedes the paragraph
  above.** **Update (lode-rlyx) — superseded by the lode-rlyx update at the end of this thread: the
  wiring described in this paragraph no longer exists; "supersedes the paragraph above" was not
  terminal.**
  correctness-review is wired as an **additive backstop**: Phase 2 folds its survivors into
  the reviewer's dispatch as pre-computed candidates, and the `code-reviewer`'s own hand-reasoned pass
  runs regardless of whether the workflow ran, errored, or returned nothing. A recall miss therefore
  *degrades the backstop on that run; it can never suppress the reviewer's own review*. So the honest
  bar for landing is **"adds real findings at an acceptable false-positive rate," not finding-count
  parity** — and on that bar the live evidence clears cleanly (0 FP, two genuine catches that
  `/simplify` alone would not have made). lode-905v lands on this bar. The two residual FIND-quality
  gaps — lode-p5gf (stochastic recall; a K-round-union mitigation is built but **unvalidated**, so it
  does not land with this ticket) and lode-eohb (the systematic blind spot) — are tracked as
  follow-ups and validated together via `specs/12-correctness-review-recall-validation.md`; neither
  blocks landing an additive backstop, because the failure mode of both is "sometimes adds less,"
  never "removes the reviewer's reasoning."

  **Update (lode-eohb) — the FIND-prompt fix for the "behavior-preserving" blind spot is built; the
  dev-loop validation is NOT, for the same structural reason lode-905v's own benchmarks needed a
  human.** `.claude/workflows/correctness-review.js`'s Find prompt (shared verbatim across all six
  dimensions — logic, errors, concurrency, contracts, tests, exposure — so the fix is general, not a
  timeout special-case) now instructs: treat a diff's own "behavior-preserving" / "no-op" / "pure
  refactor" self-description as a claim to **disprove**, not a fact; independently establish the
  PRIOR (base-of-range) behavior for every changed call — reading the base commit directly, not
  inferring it from the diff's framing — **including implicit library/SDK defaults** (timeouts,
  retries, pagination, …) that the diff may silently tighten. A new `reviewBase` (the left side of
  the range, when the caller passes a two-sided one) is threaded into the prompt alongside the
  existing `reviewTip`, so the instruction can point agents at a concrete `git show <reviewBase>:
  <path>` rather than leaving "check the prior behavior" unanchored. Verified end-to-end (script
  syntax + prompt rendering, both branches of the `reviewBase` ternary) against a stub Workflow
  harness (`bun`, the only JS runtime available in this producer's dispatched context — `node` is
  not installed) since the real `Workflow` tool is unreachable from here, same finding as every prior
  ticket in this thread.

  **Why this ships escalated, not `ready-for-code-review`:** the ticket's own acceptance bar requires
  a **dev-loop re-run against the saved fe31ecf baseline** (does the fixed prompt now recall the B1
  Q&A-timeout finding, still 0 false positives, B2/B3 not regressed) — that requires actually
  invoking `Workflow`, which no dispatched `coding`/`code-reviewer` context can do (confirmed once
  more this build: `ToolSearch` for `Workflow` and `select:Workflow` both return nothing). Sending
  this to `code-reviewer` first would hit the identical wall the reviewer also cannot cross, spending
  an Opus review cycle on a gap that isn't about code quality — so this escalates directly, mirroring
  exactly how lode-905v's own two required benchmarks were handled.

  **A second, compounding gap found this build**: the raw fixture files lode-905v's hand-off said
  were "preserved" and would be "committed onto the FIND-quality follow-up branch" —
  `specs/905v-live-results/` (the `/code-review` baseline text + 3 saved workflow-run JSONs) — **do
  not exist anywhere on this machine.** Searched recursively across the main checkout and every
  worktree under `.claude/worktrees/`: nothing. Only the *scored*, finding-by-finding table survived,
  pasted verbatim into `bd show lode-905v`'s notes. The extended `specs/12-...md` runbook (Part B)
  reproduces that scored table so a human running the validation isn't blocked on the missing raw
  files — re-running the workflow against the *code* at the verified-reproducible range
  `51dc7c2...fe31ecf` (confirmed via `git diff --stat` to touch exactly the files B1–B5 cite) doesn't
  need the old raw JSON, only the scored baseline to compare against — but the original runs can no
  longer be diffed byte-for-byte against new ones, which is worth knowing before anyone goes looking
  for them.

  **Explicitly out of scope**, filed as a follow-up (lode-3ci): whether the builder still needs to
  *keep* its worktree at all now that neither the reviewer nor a rebase pickup opens it, and whether
  `/land`'s worktree GC should change as a result. **Resolved below — kept as-is.**

  **Update (lode-p5gf) — FIND-recall reliability: K-round union + semantic dedup, mitigation shipped,
  validation still pending.** lode-905v's own retrospective already showed FIND recall is stochastic
  run-to-run — the tombstone bug above was found by 0 of 6 finders in one run and 4 of 6 in another,
  identical code and prompts — filed separately as lode-p5gf per maintainer decision to land lode-905v
  and treat reliability separately. Chosen mitigation, implemented in
  `.claude/workflows/correctness-review.js`: run each dimension's FIND prompt `FIND_ROUNDS` times (2,
  a starting default) independently and union the results via a shared near-duplicate merge, rather
  than loop-until-dry (rejected: no natural cost ceiling for a dimension that stays flaky every round,
  where a fixed K has a hard, predictable bound) or more finders/a completeness-critic pass (rejected:
  adds a whole extra reviewing role rather than reusing the redundancy the stochasticity itself calls
  for). **Cost tradeoff, explicit since this runs inside every `/code` pass:** Find calls multiply by
  `FIND_ROUNDS` (12 finder calls instead of 6, at the K=2 default); Verify calls do **not** multiply by
  `FIND_ROUNDS` — a dimension's own cross-round duplicates are merged *before* Verify runs, so a bug
  found in every round of the same dimension still costs exactly one Verify call.

  **Semantic dedup, not just line-proximity.** The original REPORT-stage dedup collapsed survivors only
  on an *exact* file:line match — deliberately, since a raw proximity window risked collapsing two
  genuinely distinct bugs. That left the residual gap this ticket names directly: the tombstone was
  cited at `:319` by some finders and `:322` by others, the *same* bug, missed by exact-location dedup.
  The fix (`mergeNearDuplicates` in the script) requires **both** a location match (same file, line
  within a small window) **and** title-token-Jaccard similarity above a threshold before two findings
  are treated as the same bug — closing the residual gap without reintroducing the risk the original
  exact-match rule was guarding against. The same function also unions a single dimension's own
  `FIND_ROUNDS`, so the K-round mitigation does not reopen the duplicate-findings problem lode-905v's
  REPORT dedup was built to close.

  **What is NOT yet true: `FIND_ROUNDS = 2` is a starting default, not a validated optimum, and the
  distribution-level acceptance bar (run the gpzn.13 retrospective, `77960d8...22e4341`, N≥5 times and
  report per-run recall) has NOT been executed.** That validation needs a `Workflow`-capable session —
  the same constraint as lode-905v's own benchmark above: no `coding` producer or `code-reviewer`
  dispatch reaches the `Workflow` tool, only the `/code` orchestrator's own main session does. A
  producer building this ticket is not that session, so it cannot run or record that validation itself.
  `specs/12-correctness-review-recall-validation.md` is the runbook (mirroring `specs/11`'s precedent
  for lode-905v's own live-benchmark step) for a human or the maintainer's own interactive session to
  run the retrospective N≥5 times against both the pre-mitigation and post-mitigation script and record
  per-run recall on lode-p5gf. **Do not declare this ticket's reliability bar met until that has
  actually been run and recorded there** — the code above is built and reviewable now, but "solved" is
  a claim only the runbook's result can support.

  **Reconciliation (2026-07-24) — the lode-eohb "ships escalated" note above is now historical, not
  current.** The `specs/12-correctness-review-recall-validation.md` Part-B validation this thread
  called for was run from a `Workflow`-capable session: B1 (the qa.py `600s`→`120s` timeout finding)
  went from missed-and-inverted 0/3 to surfaced-and-correctly-characterized 3/3, at 0 false positives.
  The B2/B3 recall dip observed under eohb-alone was single-round stochastic variance, not a
  regression from the FIND-prompt fix — it recovered to ~pre-fix rates once measured under the
  combined eohb+p5gf production config (the K-round union + semantic dedup this ticket describes
  above, which is what actually ships once both land). lode-eohb subsequently landed on `trunk` via
  `/land` (merge `3e4f3c4`), after lode-p5gf. The paragraphs above are left as-is as the accurate
  record of what was true at build time.

  **Update (lode-wtwb, 2026-07-24) — a crashed VERIFY agent was defaulting its finding to
  `refuted`, silently discarding real bugs; fixed to a third `unverified` state.** During the
  `/code` run of 2026-07-24, the workflow was invoked over `trunk...b760b3d` (lode-ns3r) and hit an
  API session limit: 14 of 22 agents errored, most of them VERIFY skeptics. The workflow returned
  `findings: []` — an apparently clean review — but every one of the 10 entries in `refuted[]`
  carried the reason `'verifier produced no verdict — defaulted to refuted'`. Zero of the
  refutations were real; a High-severity `set -o pipefail` + `grep -q` SIGPIPE finding in
  `scripts/release-bump.sh` (mechanically confirmed true, see lode-ns3r's own comment thread) was
  discarded this way, and the orchestrator only caught it by hand-inspecting refutation-reason
  strings. The failure mode is fail-**open** on the wrong side, and gets *worse* under load — the
  more agents in flight, the more likely a verifier dies, exactly when review matters most.

  **Fix, in `.claude/workflows/correctness-review.js`:** a verifier that produces no verdict is now
  a genuine third state — neither confirmed nor refuted — returned in its own `unverified` array
  (never folded into `refuted`), each entry carrying an `unverifiedReason` instead of a
  `refutationReason`. The same near-duplicate merge `survivors` already used (lode-905v's
  `mergeNearDuplicates`) applies to `unverified` too — within that array only, so the several copies
  one infra fault leaves unverified across dimensions collapse to one. It deliberately does NOT
  collapse across the three arrays: they partition findings by verification *state*, so a bug one
  dimension confirmed and another left unverified legitimately appears in both, each label true of
  its own copy. Cross-pool merging is the thing to avoid — dropping an unverified copy because a
  similar-titled entry sits in `refuted` would re-create this very bug. The top-level
  result also gains **`degraded`** (true the moment any Find round, Verify agent, or whole dimension
  in the run failed to produce output) plus `stats.{findRoundsFailed,verifyAgentsFailed,
  dimensionsFailed,unverifiedCount}` — a partially-failed run is now distinguishable from a clean
  one by the caller checking one boolean, never by parsing reason strings by hand.

  **Wiring — the fix alone doesn't help unless the two consumers actually read the new fields.**
  `.claude/skills/code/SKILL.md` Phase 2 now folds `result.unverified` (labeled plainly as
  "unverified, not refuted") and `result.degraded` into the reviewer's dispatch prompt, alongside
  the existing survivors, and step 5's user-facing report calls out a degraded run explicitly.
  `.claude/agents/code-reviewer.md` step 4 now says an `unverified` finding gets at least as much
  scrutiny as a confirmed survivor (its skeptic never weighed in at all, unlike a `refuted` one that
  was actively checked and rejected), and that a degraded run's silence on a failed dimension is not
  evidence that dimension is clean.

  **Acceptance criterion 3 (regression replay of the lode-ns3r run, `resumeFromRunId
  wf_9b60ff50-0c6`) is NOT executed by this fix — same structural reason lode-p5gf's and lode-eohb's
  own validations needed a human.** `Workflow` is reachable only from the `/code` orchestrator's own
  main session (verified empirically, lode-905v); a `coding` producer building this ticket is not
  that session, so it cannot invoke `Workflow` (with or without `resumeFromRunId`) to confirm the
  SIGPIPE finding now survives to the reviewer as `unverified` rather than vanishing. The runbook for
  a human (or the maintainer's own interactive session) to execute this replay and record the result
  is `specs/13-correctness-review-verify-crash-regression.md`, following the `specs/11`/`specs/12`
  precedent. **Do not treat lode-wtwb's acceptance bar as fully met until that replay has actually
  been run and its result recorded on this ticket** — the code above is built and reviewable now,
  but the regression-replay criterion specifically needs the runbook's result.

  **Update (lode-rlyx, 2026-07-27) — REVERSED: the `correctness-review` Workflow is removed from the
  `/code` path entirely. Everything above about how `/code` *invokes* it is now historical.** The
  script (`.claude/workflows/correctness-review.js`) is deliberately **kept on disk** and remains
  manually invocable from a Workflow-capable session — `specs/11`–`specs/13` still reference it, and a
  one-off review of a genuinely hairy diff is a reasonable use. What changed is that `/code` Phase 2 no
  longer runs it before dispatching a reviewer; the `code-reviewer`'s own reasoned pass **is** the
  correctness review, not a backstop to one.

  **Why — measured, not asserted.** *Provenance of the figures below: the harness's per-agent token
  accounting as reported in that invocation's task notifications, read by the orchestrating session as
  the batch ran. They are not reproducible from anything in this repo and no artifact of them was
  persisted — treat them as a faithful contemporaneous record, not as a citation a later reader can
  independently check. The orders of magnitude are what the decision rests on, not the third digit.*
  The 2026-07-26 fan-out (16 tickets dispatched) ran four workflow
  passes. They consumed **~8.1M subagent tokens, roughly 80% of the entire invocation's spend**, against
  ~1.6M for eleven builders and ~0.4M for five reviewers *combined*. That exhausted the operator's
  session limit in about twenty minutes, killing four in-flight reviewers mid-work and stranding more
  work than the batch landed (one ticket merged; two reached `ready-for-land`; ten sat built-but-
  unreviewed). The workflow was additionally single-flight by design — its per-dimension fan-out draws
  on the same memory budget `CODE_MAX_CONCURRENT_AGENTS` protects (lode-2cf) — so it serialized every
  reviewer dispatch behind it and was the batch's throughput bottleneck as well as its cost centre.

  **What the spend bought did not justify it, on that same run's evidence:**
  - Reviewers **overturned** workflow findings repeatedly, on facts the workflow had not checked.
    `lode-wtwb`'s reviewer refuted a four-finding cluster by reading the persisted artifacts of the very
    crash that motivated the ticket (10 failed verifiers ↔ 10 no-verdict entries, a 1:1 match proving
    `agent()` resolves falsy rather than rejecting), and rejected a `falsePositiveRate` finding outright.
    `lode-hwbm`'s reviewer falsified its ticket's entire premise with two `bd list` calls.
  - The two branches that received **no** workflow at all (`lode-cs5u.1`, `lode-k9ef`) produced findings
    at least as good as the workflow-backed ones — `cs5u.1`'s reviewer caught a wrong cross-reference
    that pointed readers at exactly the stale record the ticket existed to retire.
  - Near-duplicate survivors (nine entries for four distinct bugs on `lode-wtwb`; seventeen for two
    regressions plus a test gap on `lode-3dlt`) meant the reviewer spent effort de-duplicating a list
    before it could reason about the diff. That is lode-lgvv, which is real — but fixing it would have
    made an unjustified cost merely cheaper, not justified.
  - One verify agent attempted `rm -rf /land-state`, constructing an absolute path from a relative one.
    It failed harmlessly (no such path exists), but a review mechanism that can attempt destructive
    filesystem operations on a bad path inference is carrying risk the reviewer's read-and-reason pass
    does not.

  The honest read is that the signal was coming from the Opus reviewer's own reasoning throughout, and
  the fan-out was buying volume rather than accuracy. **Do not reintroduce it to the `/code` path
  without new evidence that it beats the reviewer's own pass per token** — the bar is comparative, not
  "does it ever find something real." It does find real things; so does the reviewer, for ~5% of the
  cost. **What would actually meet that bar:** the head-to-head runbooks already written for exactly
  this question — `specs/11-correctness-review-live-benchmark.md` (workflow vs. a real review on the
  same diff) and `specs/12-correctness-review-recall-validation.md` (recall against known-seeded bugs)
  — re-run with per-side token cost recorded alongside the findings, showing findings-per-token in the
  workflow's favour on diffs the reviewer alone had already passed. Absent that, an argument that it
  "would have caught X" is not evidence: the reviewer has to have *missed* X first.

  **Enforcement is instruction-only, deliberately.** By the lode-kt6g rule (below), an
  irreversible-and-public act earns a mechanical fence and a local-and-recoverable one earns
  instruction — a stray workflow run costs only tokens. More decisively, a `PreToolUse` hook *could not
  work here*: the forbidden call (inside `/code` Phase 2) and the deliberately retained one (a manual
  one-off, or `specs/11`–`specs/13`) are the same tool, the same `scriptPath`, from the same main
  session, so any deny broad enough to stop the first would destroy the second. Don't build one.

  **Consequences for dependent tickets.** `lode-arx1` (gate the workflow on diff content) was built and
  pushed before this decision and is now moot — a gate on a call that no longer happens. `lode-lgvv`
  (mergeNearDuplicates under-merges), `lode-m73d` (per-run telemetry), `lode-eltr` (no empty-range
  guard) and `lode-dwtp` (make the unverified path demonstrable) all remain *correct* descriptions of
  real defects in a script that is now off the hot path; all five are **deferred rather than closed**, so
  nothing is discarded if the workflow is ever revived for manual use at scale.

  **`lode-arx1`'s built branch is deliberately left on origin, and its stale `ready-for-code-review`
  label was removed (lode-rlyx's technical review).** `origin/land/lode-arx1` (`157e44b`) edits the very
  `/code` Phase 2 block this ticket deletes, so it can never merge cleanly again and must not be landed
  as-is; if the workflow is ever revived, that branch is a design reference, not a mergeable change.
  Deferring the ticket keeps it off `/land` (which queues on the `ready-for-land` label) and off
  `/code`'s stranded-review sweep (which filters `--status in_progress`), but the ticket was still
  carrying `ready-for-code-review` — inert only because of that status filter, and armed the moment
  anyone moved it back to `in_progress` to un-defer it, at which point a reviewer would have been
  dispatched at a moot branch and pushed it to `ready-for-land`. The label is gone; the deferred status
  is now the single thing holding it. Two residues are accepted, not bugs: `/land` §1a enumerates
  **every** `origin/land/*` ref for its stacked-branch graph, so a parked branch adds pairwise
  merge-base work to every pass forever (bounded, and the graph is only consulted for branches actually
  in the queue), and `/sweep` will list the five deferred tickets report-only each pass, which is the
  intended visibility.

  **Update (lode-blrl, 2026-08-09) — FULLY RETIRED: the script is deleted from the tree, and the five
  deferred tickets are closed. Everything above about the workflow being "kept on disk" and manually
  invocable is now historical.** lode-rlyx kept it for deliberate manual use on the reasonable argument
  that "a one-off review of a genuinely hairy diff" would justify it. **That did not happen.** In the
  thirteen days between lode-rlyx (2026-07-27) and this entry, the preserved-run directory
  (`~/.claude/projects/-home-dmklein-PROJECTS-lode/metrics/correctness-review/`) still held exactly the
  three runs from 2026-07-25 — zero manual invocations. Retaining it was costing a live bug (`lode-eltr`),
  four parked tickets, and a `/sweep` report line every pass, in exchange for a capability nobody reached
  for. `.claude/workflows/correctness-review.js` is therefore removed; `.claude/workflows/` is now empty
  and gone with it.

  **One artifact, not two — worth recording, because it was not obvious.** There is no
  `correctness-review` SKILL.md anywhere on disk and never was. The `correctness-review` entry that
  appeared in a session's available-skills list was generated from the `meta` block *inside* the workflow
  `.js` file, so deleting that single file removed both the Workflow and the apparent skill. Anyone
  reconstructing this should not go looking for a second file to restore.

  **Retrieval.** The full 29,680-byte source is one command away and always will be:
  `git show 974f832246cd4d42ca002f5bc8e21c40ad2148a6:.claude/workflows/correctness-review.js`. That SHA
  is the last commit that touched the file (lode-rlyx's own technical review). Deletion was chosen over
  an `attic/` copy deliberately: a 30KB script no test guards and no doc owns reads as live-but-mysterious
  to the next reader, whereas git is a perfectly good attic with a citation.

  **Tickets closed with it (all five, reversing the "deferred rather than closed" disposition above):**
  `lode-arx1` (gate on diff content — moot, gates a call that cannot happen), `lode-m73d` (per-run
  telemetry — its acceptance criterion was "every invocation *from /code* leaves a record", and there are
  none), `lode-lgvv` (mergeNearDuplicates under-merges), `lode-dwtp` (make the unverified path
  demonstrable), and `lode-eltr` (no empty-range guard). **`lode-eltr` deserves its own note**: it was
  briefly un-deferred *earlier in the same session* as this entry, on the correct-at-the-time reasoning
  that the manual retrospective mode was the workflow's only surviving exposed path and its empty-range
  fail-open therefore still bit. Full retirement removed that path minutes later, so it closed unbuilt.
  The un-defer was not wrong on its own facts; it was overtaken. Recorded rather than folded silently
  into the cleanup, per this file's append-only rule.

  **`specs/11`–`specs/13` are KEPT, and stamped.** Each of the three runbooks carries its own
  "Delete it once the result is recorded" exit condition, and every ticket they serve (`lode-905v`,
  `lode-p5gf`, `lode-eohb`, `lode-wtwb`) is closed — so by their own terms they were already deletable,
  independent of this retirement. They stay anyway (maintainer call): `specs/` is a numbered sequence and
  a `10` → `14` hole is a worse artifact for a reader than three stale runbooks. Each now opens with a
  **RETIRED — NOT EXECUTABLE** banner naming the deleted script and the retrieval SHA, so nobody follows
  a step into a file that is gone.

  **The bar for ever reconstructing this is now strictly higher than the one stated above, and that is
  intended.** "What would actually meet that bar" named re-running `specs/11`/`specs/12` with per-side
  token cost — which now presupposes reconstructing the script from the SHA first. A reconstruction is
  therefore a deliberate project, not a low-friction experiment. The comparative bar itself is unchanged
  and still binding: findings-per-token in the workflow's favour on diffs the reviewer alone had already
  passed. The reviewer has to have *missed* something first.

  **The `PreToolUse`-hook argument above is now moot, and no hook should be built.** That reasoning
  turned on the forbidden call (`/code` Phase 2) and the deliberately retained one (a manual one-off)
  being indistinguishable — same tool, same `scriptPath`, same session. With the script deleted there is
  no legitimate call left to protect, but there is also nothing to fence: the `scriptPath` does not
  resolve, so an attempt fails on its own. Enforcement stays instruction-only for the simpler reason that
  the target no longer exists.

  **`origin/land/lode-arx1` is DELETED, reversing the "deliberately left on origin" disposition above
  (maintainer instruction, 2026-08-09).** That branch was kept as a design reference in case the workflow
  was revived for manual use at scale. With the script deleted, it edits a `/code` Phase 2 block that no
  longer exists, for a script that no longer exists — a reference to two absences. It was at
  `157e44b20063e771676643a9a14111dd2ffb462b` and is gone from origin, which also retires the accepted
  residue noted above: `/land` §1a no longer pays pairwise merge-base work for a parked branch on every
  pass, forever.

  **Do not read that SHA as a promise of retrievability.** Unlike the deleted *script*, whose bytes are
  reachable from a commit on `trunk`'s own history, this commit is on no surviving ref — recording its id
  does not make it durable, and it is GC-eligible. What the branch *did* is described in prose in this
  thread, and that prose is the durable record; the branch content should be treated as gone. This is the
  distinction to keep in mind before citing any SHA as an archive: a commit reachable from a permanent ref
  is an archive, and a dangling one is a receipt.

  **Update (lode-vs7g): eliminating the collision (lode-em6v, above) closed the *invisible*-worktree
  half of the leak, but not the *proactive-cleanup* half.** lode-em6v's own acceptance criterion 1 —
  "a clean code-reviewer run and a clean rebase-pickup run leave NO worktree behind" — was satisfied
  only in the sense that the worktree is now always branch-attached and hence *reachable* by `/land`'s
  backstop 1; it was never actually **removed** on a clean run, only left for that backstop to sweep up
  later, once the branch **merges into `trunk`**. Two gaps followed directly from that: (1) a ticket
  reviewed or rebase-picked-up N times across N cycles left N such worktrees standing simultaneously,
  all waiting on the same eventual land; (2) an **escalated** ticket's branch never merges into `trunk`
  at all, so backstop 1 structurally cannot reach it — that worktree leaked **indefinitely**, until a
  human resolved the escalation and the branch eventually landed.

  **Fix: `/code`'s own orchestrating session reclaims the worktree, right after the subagent that used
  it returns — on *either* outcome (`ready-for-land` or `land-escalated`) — and *derives* which worktree
  that was, rather than being told.** Neither `code-reviewer` nor a rebase pickup can `git worktree
  remove` the worktree it is currently standing in, so `/code` (never itself worktree-isolated — it runs
  from the repo root, the same place `/land`'s own GC already runs its `git worktree remove --force`
  from) does the removal immediately after collecting that agent's result, per ticket, not batched to
  the end of a fan-out.

  The derivation is the load-bearing choice, and it falls straight out of lode-em6v: the agent's branch
  is always `land/<id>--<its-own-worktree-dir>`, so the **ticket id alone** recovers both the worktree
  path and the branch name from `git worktree list --porcelain`. An earlier draft had each agent
  *report* its path and branch in its final message and had `/code` act on that string; deriving instead
  is strictly better on the cases that actually leak. It needs no cooperation from the agent, so it
  still fires when the agent **crashed**, **escalated**, or returned a garbled path — whereas a reported
  string is exactly what a crashed agent never sends, leaving the very case this ticket exists to close
  (an escalated branch, which never merges into `trunk`, so backstop 1 can never reach it) uncovered a
  second time. It also reclaims **every** worktree a ticket accumulated across N review/pickup cycles,
  not just the last one, and it removes the trust boundary (and the path-validation guard that boundary
  would otherwise need). It cannot touch the **builder's** worktree: that is branch-named
  `worktree-agent-*`, never `land/<id>--*`, so the filter skips it by construction and `/land`'s
  `review_worktree` GC still finds it. **Update (lode-h1vn) — superseded, below: `/land` reclaims
  the builder's worktree via its backstop sweep now — the `review_worktree`-keyed loop is deleted.
  The guarantee is unchanged; only the mechanism is.**

  Two `git` behaviours this depends on, both verified live: `rtk` reformats `worktree list --porcelain`
  and breaks the field parse, so the reclaim uses **plain `git`** (same hazard as lode-9j7); and the
  agent harness **locks** a launch worktree while its agent runs (`locked claude agent <name> (pid …)`)
  and unlocks it on exit, so a **single** `--force` removes a finished agent's worktree but *refuses* a
  still-locked one — it fails safe. `-f -f` must not be used: it would override the lock and rip a
  worktree out from under a live agent.

  Safe on both outcomes, for the same reason the fetch-and-checkout architecture is: by the time either
  agent returns, its worktree holds nothing `origin/land/<id>` doesn't already have — a clean pass
  pushes first, and an escalation's aborted merge (rebase pickup) or reverted-to-green commit (reviewer)
  leaves the checkout an exact mirror of what is already on origin. `/land`'s backstops 1-4 are untouched
  and remain a *partial* net — they still only reach a worktree whose branch eventually merges into
  `trunk`, which is precisely why the reclaim above must not depend on the agent saying anything.
  Scope: `.claude/skills/code/SKILL.md` (one reclaim block, defined at step 0 and referenced by step 1
  and Phase 2), `.claude/agents/code-reviewer.md` and `.claude/agents/coding.md`'s rebase-pickup section
  (both now say plainly that they neither remove nor report their own launch worktree). Docs-only
  change, no code/tests affected — same shape as lode-em6v.

  **Update (lode-7ndi): the unlock-on-exit premise above is falsified in production.** "The harness
  locks a launch worktree while its agent runs and unlocks it on exit, so a single `--force` removes a
  finished agent's worktree but refuses a still-locked one" does not hold: one of two finished
  `code-reviewer` dispatches stayed locked for 10+ minutes after its completion notification, and a
  60-second retry loop of the single `--force` never cleared it. The lock's pid+starttime token turned
  out to be the **orchestrating session's own**, not the agent's — so while that session stays alive,
  nothing can prove the pid dead, and the lock is invisible to every liveness-based backstop for the
  whole session's lifetime. The single `--force` is kept, but it is no longer what makes the reclaim
  safe — the call **timing** is: the reclaim now runs only after the agent's own completion
  notification, the positive evidence that the agent has actually stopped, and it unlocks explicitly
  (only when the lock reason names that worktree's own directory) before the single-`--force` remove,
  rather than waiting on a harness unlock that may never come. Full rule:
  [`docs/agents-workflow.md`'s lode-7ndi discussion](../agents-workflow.md#the-step-0-pickup-merges-it-never-rebases-lode-cln)
  and `scripts/code-reclaim-launch-worktree.sh`'s own header comment.

