---
id: r6j8u
date: 2026-11-26
status: decided
supersedes: []
related: []
---
## docs-index: usage evaluation, verdict, and ranked agent-input alternatives (open, lode-a55l6)

Raised by `lode-2e6x`, the evaluation `lode-t6o1`'s index was always owed. Nothing is built under
it. Every number below was measured on 2026-11-26 from the two instruments `lode-dozi` shipped:
`scripts/docs_index_log.py` over the invocation log, and `scripts/docs_index_usage_report.py` over
the Claude Code transcripts, plus throwaway scripts of mine over the same transcripts (not
committed; see "Method" below). The verdict, argued below: keep the index, with proposals A and B.
The decision is open.

**Data window and its limits.** The log snapshot is 342 lines, 2026-09-13 to 2026-11-26. It is
thin until the middle of November: 18 lines from 2026-09-13 to 2026-09-27, then 324 lines on the 13
days from 2026-11-14 to 2026-11-26 (about 25 a day, peak 64). So the dense window is 13 days, one
day short of the ticket's two weeks. The gap before it is the repo standing idle, not lost logging:
`trunk` has no commit from 2026-09-18 to 2026-11-13 (checked at review). The transcripts on this
machine start 2026-11-14, so every transcript figure covers those same 13 days, 1,718 transcript
files, 32,544 distinct tool calls. **One machine's traffic only**: another
maintainer's, or this one's before November, may differ. The log cannot tell producer from reviewer
from lander: `cwd` separates a launch worktree (309 lines after the fallback landed) from the main
checkout (29), and `CLAUDE_CODE_CHILD_SESSION` is `1` on all 342, so it separates nothing. The
fallback (`lode-qcp0`) landed 2026-09-13 19:39 local, so 338 of the 342 lines post-date it and a
before/after comparison has 4 lines on the before side: not measurable. This entry reports
the 342-line snapshot; probes run while writing it added a few lines to the live log.

**Method for the transcript figures.** A tool call is counted once per distinct `tool_use` id and
classified by the shipped report's own `_classify`. A Bash call is attributed to the command of its
first segment: "`git` is 21%" means 21% of all tool calls are Bash calls that start with `git`, and
a guard script is counted the same way. At review every transcript figure was re-run with a second
script and matched, to within the growth of a live corpus; a figure the review added or measured
differently is marked "at review".

**Measured usage and hit rate.**

- 342 invocations in 69 sessions; median 80 ms; median query 3 words.
- 14 of 342 returned nothing (4.1%). **All 14 are a bare bd id** (12 distinct ids). The fallback
  fired on 84 queries (25%) and none of them stayed empty. Had the tool stayed AND-only those 84 would
  have been empty too, a 29% miss rate against the observed 4%.
- A non-empty result is weak evidence of a useful one. 116 of the 342 queries (34%)
  returned exactly the 5-result default limit, and 82 of the 84 fallback queries did: an OR
  over several terms is almost always satisfiable. The log records no outcome, so relevance is
  **unmeasured**.
- 163 queries (48%) contain a bd id: 95 (28%) are a bare id and 68 mix one with words. The other
  179 (52%) contain none.
- Of the 12 zero-hit ids, 5 appear nowhere in `docs/` today, and 7 appear there now. Of the 3 of
  those I re-ran (`lode-6pjf`, `lode-vlok`, `lode-xuoz`) all return hits today, so the likely
  cause is a lookup run before the entry landed or from a worktree whose base predates it. Not
  checked: which of the 7 were that.

**Index against direct reads of `docs/*.md`.**

- The shipped report's headline is wrong. It counts a tool call once per transcript line that carries
  it, and Claude Code writes most calls on two lines, an `assistant` line and an `api-request-blob`
  line that has no timestamp and no `cwd` (5,321 classified blocks, 3,385 distinct ids: a 1.57x
  inflation), so its "819 index / 4,501 direct / 15%" is not the figure. Its main-session row is
  further off: a repeat has no `cwd`, so the report counts it as main (1,747 direct on a run at
  review, against 79 by distinct id). Its index marker also matches any command that merely names
  the script, such as a `bd` note. Both defects are filed as `lode-yt7q2` and do not wait on this
  entry's decision.
- By distinct tool-call id: **2,838 direct reads** (2,759 from worktrees or subagents, 79 from the
  main session) against **273 to about 324 index invocations**, so the index's share of docs
  lookups is **about 9% to 10%**. 324 is the log's count for the same 13 days; 273 is a transcript
  match on any segment whose command is an interpreter or `uv` and that names the script as an
  argument (at review). A strict "runs the script" match gives 205 and undercounts; the report's
  loose match gives 547 (16%) and counts commands that only name the script.
- Direct reads are `grep` 1,302, `sed` 1,036, the `Read` tool 373 (all but 2 with an offset or
  limit, so no one is reading whole docs), `awk` 84, the rest 43. 1,148 (40%) touch
  `decisions.md`, then `agents-workflow.md` 527, `stack.md` 303, `configuration.md` 249. 250 of the
  Bash reads name a bd id: the `grep -n lode-xxxx` convention that `lode-2e6x`'s ticket text
  predicted. 836 transcripts (each one agent's run; about half of them) read docs directly, a
  median 3 times and at most 23 (at review).
- Share of all tool calls: docs-direct 8.7%, index about 1%. `git` is 21%, `grep` and `sed`
  together 19%, `bd` 7%.

**Verdict: KEEP, with small changes (proposals A and B). Do not retire it and do not invest
further than that.** It earns its keep on phrase queries that carry no id to grep for: 179 of
the 342 queries (52%) contain no bd id and another 68 mix an id with words, and the fallback turns
what was a roughly 29% miss rate into about 4% on a count of results alone. It is not the main
route, and cannot become one by routing, because it does not save calls: an index pointer followed
by `sed -n` is two calls, the same as `grep -n lode-xxxx` followed by `sed -n`. What it saves is
context (no file load) and the phrase search. Judge it on those, not on call counts.

*What would falsify the verdict.* Retire if a pointer-follow measurement (proposal B) shows fewer than
about half of the non-id queries are followed by a read of the cited range. Change the verdict
upward if agents that use it finish tickets in measurably fewer tool calls, or load measurably less
`docs/` text, than agents that do not (neither is measured here; there is no per-ticket count
joined to index use).

**Ranked proposals** (expected effect per unit of build cost; each is tied to a measured signal).

- **A. Make the bd-id lookup first-class (small).** Signal: 28% of queries are a bare id and all 14
  misses are one. Do: rank an exact-token match on the id first, and on zero hits say whether
  the id exists in `bd` but has no docs entry, so the agent stops searching. Optionally print
  the `sed -n` line. The signal supports the zero-hit message only: how id hits rank was not
  measured. *Falsified if* the 7 ids that now have docs mentions turn out to
  all have been looked up before their entry existed, in which case the tool is already correct
  and only the message is worth changing.
- **B. Measure the pointer-follow rate (small, a prerequisite).** Signal: the log has no outcome, so
  hit rate says nothing about usefulness (34% of queries sit at the result cap). Do: in the report,
  for each index call, check whether one of the next few calls in the same transcript reads a range
  overlapping a cited one. It needs the report's counting fixed first (`lode-yt7q2`). *Falsified if*
  the number is not stable across two windows, or if a hand-read sample of index calls shows a
  follow is a poor stand-in for use (an answer taken from the snippet counts as no follow). Either
  way it cannot steer anything.
- **C. Fold the guard ritual into fewer calls (small to medium).** Signal: `isolation-guard.sh`
  1,159, `recycled-worktree-guard.sh` 629, `bd-dolt-push.sh` 319, `handoff-sha.sh` 298 and
  `checkout-land-branch.sh` 199 are 2,604 calls, 8.0% of all tool calls, the same size as docs
  lookup and fully deterministic. This is not an input mechanism; it is where the data shows calls
  going, and the guards are safety-critical, so it needs a debate before a build. *Falsified
  if* most of the 1,159 `isolation-guard.sh` calls are the single mandatory first one. At review
  that is narrowly so: the calls sit in 612 transcripts, so 612 are a transcript's first and about
  550 are the later re-assertions `lode-6wgc` requires. C therefore rests on the other four scripts
  (1,445 calls, 4.4% of all tool calls) and on those re-assertions. For the debate:
  `scripts/trunk-write-guard.sh` (`lode-p8zl`) already runs as a `PreToolUse` hook, which costs no
  tool call. Not checked: whether it covers what the re-assertions check.
- **D. Trim the instruction prose loaded per dispatch (medium to high; going further needs
  `lode-9d9t` reopened).** Signal: a producer loads `CLAUDE.md` and its imports (about 33 KB) plus
  `coding.md` (58 KB), a reviewer 33 KB plus 52 KB, and `/land`'s skill is 137 KB. Of the 1,383
  `Agent` dispatches in the window, 226 were `coding`, 201 `code-reviewer` and 206 `land-review`
  (at review). This is a cost per dispatch in tokens, not tool calls, and I did not measure tokens.
  `lode-w18a.2` measured a dispatch on 2026-11-15, before any trimming, and derived from it that
  `coding.md` was about 40% of a builder's starting context and `code-reviewer.md` about a third
  (recorded on `lode-w18a`). `lode-w18a` closed on 2026-11-25 having deduped these files or moved
  text out of them under `lode-9d9t`, so the sizes above are what is left. `lode-9d9t` allows
  dedupe and rules out shortening: going further needs that ruling reopened, and no open ticket
  owns it.
  *Falsified if* a token count per dispatch shows the prose is a small fraction of a dispatch.
- **E. A `decisions.md` digest or per-section summaries (low).** Signal: 40% of docs reads touch the
  7,788-line file. Against it: a generated digest costs provider calls (directive 10), a hand-kept
  one drifts from an append-only log, and a read that follows a `grep -n` of an id already
  lands on the passage. *Would become worth doing if* agents are shown to read a cited range and
  still miss its Update marker. B does not measure that: it records a follow, not what was read.
- **F. A code graph or symbol index (lowest, not recommended now).** Signal: Bash `grep`, `sed`,
  `awk`, `head`, `tail` and `cat` naming `src/` or `tests/` came to about 3,300 calls by one
  rough match with write forms left out, as the docs figure leaves them out (about 3,400 with
  them; at review), plus 286 `Read`s of `src/` and 348 of `tests/`. That is about 3,900 calls
  against 2,838 for docs, 1.4 times as many, which on call count meets the revisit trigger the
  ticket named. But nothing shows those calls fail or repeat, and the 2026-09-13 objections
  (provider calls, hooks and committed artifacts colliding with the worktree discipline) stand.
  *The "not now" is falsified if* a sample of sessions shows repeated greps for the same symbol
  inside one session.

**Open (`lode-a55l6`).** Accept KEEP, or retire the index? And which of A to F, if any, become
an epic with debated children? Proposals A and B together are the smallest useful step. If only
one is taken, B: the retire condition rests on it.

  - **Update (lode-a55l6, maintainer ruling 2026-11-26):** decided, no longer open. The index is
    KEPT PROVISIONALLY. The "Retire if" falsifier above is the condition it stands on: retire it if
    proposal B shows that fewer than about half of the id-less queries are followed by a read of the
    cited range. Proposals A, B and C become epic `lode-fg7w7`, one child each (A `lode-fg7w7.1`,
    B `lode-fg7w7.2`, which waits on `lode-yt7q2`, and C `lode-fg7w7.3`). Each is debated before
    it is built, and C's child is a debate only, with no guard changed under it. D, E and F are
    not taken. The maintainer chose this over plain KEEP so the verdict cannot outlive the
    measurement it rests on, and took C although it is outside the "agent inputs" question
    because it is the largest deterministic cost the data shows.
  - **Update (lode-vly6z, 2026-11-26):** wording only, no claim changes. Three first-person
    phrases above are reworded: "throwaway scripts of mine" (opening paragraph) means the
    evaluator's throwaway scripts, "those I re-ran" (the zero-hit ids bullet) means those re-run
    while writing this entry, and "I did not measure tokens" (proposal D) means tokens were not
    measured.
  - **Update (lode-fg7w7.2, 2026-11-27):** proposal B is built and run, and the retire condition
    is evaluated against the `lode-fg7w7` maintainer ruling of 2026-11-27 (one window, a hard
    50% line, a snippet-corrected hand read of at least 40 id-less calls, and what a follow is;
    recorded on `lode-fg7w7` and `lode-fg7w7.2`, and in that ruling's own Update marker on this
    entry).
    - **What the script counts.** `scripts/docs_index_usage_report.py` prints the raw rate. A
      call is followed when a read at one of the next 5 tool-call positions of the same
      transcript (`--window`) overlaps a range the call cited. A position is one assistant
      turn: parallel calls count once, and a read made in the index call's own turn is not a
      follow. Cited ranges are parsed from the call's recorded result: every `path:lo-hi`, and
      each Update-marker line a `NOTE` names. Paths are reduced to `docs/<name>.md`. Reads: the
      `Read` tool (no offset and no limit is the whole file), `cat`, `sed -n a,bp` with one
      range or several, `head`, `tail -n +K`, `awk` on `NR` comparisons alone, and any of the
      last four fed by `git show <ref>:docs/<name>.md`. A `grep` does not count. The
      denominator is the calls whose result cites a range. Left out, and counted: calls
      answered `No results.`, calls whose result cites nothing for another reason (a failed
      command, `--help`, output filtered away), and calls with no recorded result.
    - **Where the script departs from the ruling.** Four reads are missed, not counted: `tail
      -n K`, whose range depends on the file's length; a `sed` address written as shell
      arithmetic or a regex (15 such reads in all the transcripts, in a window or not); a path
      with no `docs/` in it after `cd docs` (seen once); and `git show <ref>:<path>` with no
      range reader after it. One is counted too widely: `cat <file> | head` counts as the whole
      file (4 such pipes in all the transcripts; 1 follow here rests on a whole-file read).
    - **The id rule.** An id query is one whose index command names a `lode-` word of 3-6
      characters. An id elsewhere in the same Bash call (`bd show lode-xxxx; <index> "words"`)
      does not make it one, unless the query is a shell variable, when the whole call is
      searched.
    - **Raw rate.** This project's transcripts from 2026-11-14, index calls made before
      `lode-fg7w7.1` landed (`--before 2026-11-27T22:36:52`, UTC): 299 calls, 264 of them
      citing a range. All queries: 139 of 264 followed (53%). **Id-less queries: 51 of 126
      followed (40%)**; 37% at window 3 and 44% at window 10. The 35 calls left out are 7
      answered `No results.`, every one an id query, and 28 that cite nothing for another
      reason, 16 of them id-less. No call lacks a recorded result.
    - **Corrected rate.** 60 of the 126 id-less cited calls were read by hand at review, drawn
      at random (Python `random.Random(20261127).shuffle` of the calls sorted by tool-call id,
      first 60). 24 are followed, as the script says (40%, the rate of the whole set). 3 more
      were answered from the result with no read: a review finding built on a returned row's
      title, a report citing a returned pointer, and a recommendation matching the one
      sentence returned. 33 are neither. No read the script missed was found among the 36 it
      calls not followed. **Corrected rate: 27 of 60 (45%).** The call-by-call classes are in
      the notes of `lode-fg7w7.2`.
    - **Verdict.** 45% is below 50%, so by the rule as ruled **the retire condition is met**,
      narrowly. Three things bear on how much weight it carries. The sampling error on 60 of
      126 is about 5 points. In 6 of the 33 the result was on topic and the next steps fit its
      having been used, but nothing in the transcript shows it; counting all 6 gives 33 of 60
      (55%). And 5 of the 60 are queries run to test the index itself (1 of them followed);
      without them it is 26 of 55 (47%). A `human` ticket (`lode-13i8j`) carries the
      confirmation and any retire.
    - **Earlier figures, superseded.** As built: 36 of 105 (34%), the id rule searching the
      whole Bash call. After the first review narrowed the id rule and read several-range
      `sed` scripts: 44 of 126 (35%), every tool call its own position and no cutoff. Counting a
      turn as one position, the `NOTE` lines and the `git show` pipe bring it to 51 of 126.
      The built hand read (24 calls, drawn under the first id rule, snippet answers not
      classified) is replaced by the one above.
  - **Update (lode-fg7w7.3, 2026-11-27):** proposal C's "Not checked: whether it covers what the
    re-assertions check" is now checked, read from the scripts: partly. See the entry "Fold the
    deterministic guard-script ritual into fewer tool calls" (`lode-fg7w7.3`) below.
  - **Update (lode-fg7w7, maintainer ruling 2026-11-27, from a `/challenge` of the epic):** the
    retire condition above is made exact, and it changes. All of it is recorded on `lode-fg7w7`
    and `lode-fg7w7.2`.
    - **One window, not two.** B is measured once, on the existing transcripts. The falsifier's
      "not stable across two windows" no longer applies, so the outcome rests on one 13-day,
      one-machine run.
    - **A hard 50% line.** Below 50% of id-less queries followed means retire; 50% or more
      means keep. There is no grey zone. B records the number as an Update marker here and files
      a `human` ticket to confirm it and, if it triggers, to carry out the retire.
    - **The snippet case.** A hand-read sample of at least 40 id-less index calls (raised from
      20; at 20 the margin is about ±11 points) is classified by hand. A call answered from the
      snippet alone counts as a follow, and the 50% line applies to that corrected rate. This
      replaces "an answer taken from the snippet counts as no follow" in proposal B.
    - **What a follow is.** The read must overlap a cited range. It can be an explicit range read
      (`sed -n a,b`, the `Read` tool with offset and limit, an `awk` `NR` range, `head` or
      `tail`), or a whole-file read (`Read` with no range, or `cat`) of a cited file. A `grep`
      alone does not count. Paths match as `docs/<file>`, whichever checkout or git ref they
      come from. The read must come within the next 5 tool-call positions, and calls made in
      parallel in one turn count as one position. A read credits every index call whose window
      it falls in and whose own cited range it overlaps; a re-query gets no special case. The
      cited ranges are every printed `path:lo-hi` plus the Update-marker lines a `NOTE` names.
      The denominator is id-less calls with at least one hit. Zero-hit calls and calls with no
      saved output are left out, and their counts are reported.
    - **A probe before the ruling.** 192 id-less calls; any read of a `docs/` range before a
      re-query counted, with no overlap check. The upper bounds were 30% at N=1, 41% at N=3, 45%
      at N=5, 52% at N=10 and 55% at N=20. At N=5 the raw rate is therefore likely below 50%, and
      the snippet correction will probably decide the verdict. The maintainer saw these numbers
      and was warned not to tune the parameters to the verdict. They were chosen for what they
      mean.
    - **Proposal A.** Its optional "print the `sed -n` line" is dropped: it would raise the follow
      rate by design. The zero-hit message checks a local `git grep` of `trunk` as well as `bd`,
      since a stale worktree base is the likely cause of the zero-hit lookups above.
  - **Update (lode-nsq11, maintainer ruling 2026-11-28 on lode-13i8j):** the index is RETIRED. The
    corrected id-less pointer-follow rate (45%, 27 of 60) is below the 50% line ruled above, and
    the maintainer confirmed the retire. Removed: the `docs_index_*.py` scripts (query, build,
    chunker, loader, log, usage report), `scripts/decisions_lookup_baseline.py` (it built on the
    usage report), their tests, `docs/docs-index.md` and its `@import` in `CLAUDE.md`, and the
    "Docs lookup index" section of `docs/agents-workflow.md`. `CLAUDE.md` and the agent files now
    point at `grep` over `docs/`. The gate in `tests/test_decisions_supersession_markers.py`
    against an Update marker the index would cut off from its entry is removed with the chunker
    it keyed on. Proposals A and B of this entry are moot; the entries above stay as the
    historical record, and their `docs_index_query.py` pointers no longer run.
    - **Decided at code review, not by the maintainer.** (1) Two links in the `lode-7l68` entry
      point at files this removes. The entry is not edited; `scripts/check_links.py` excuses the
      two links by name (`HISTORICAL_DEAD_LINKS`), following the `lode-1dmu` paragraph of this
      file's preamble, which calls a reference to a since-deleted path expected. (2) The
      `lode-t6o1`, `lode-dozi`, `lode-7l68` and `lode-funp` entries get a pointer Update to this
      one. The `lode-wtk2` and `lode-yt7q2` entries, which correct the deleted usage report, do
      not. (3) The indent rule the removed gate enforced is left standing, in an Update on this
      file's preamble.
    - **Left open (`lode-811mk`).** `lode-ebayj`'s re-measure names
      `scripts/decisions_lookup_baseline.py`, and all but one of its thresholds measure index
      lookups. The script cannot run without the usage report, so it stays removed, and what
      replaces the re-measure is the maintainer's to decide.

