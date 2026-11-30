---
id: ik8uz
date: 2026-09-14
status: decided
supersedes: []
related: []
---
- **2026-09-14 (`lode-dozi`) — CORRECTION to the two entries above: the tightened classifier, and
  the transcript depth those earlier numbers were measured at.** Appended, not rewritten in place,
  per this file's preamble. The `/land` escalation the entry above records was resolved by a human
  as option 2 — the classifier over-counted `direct` — and acceptance criterion 3 was rewritten
  accordingly: the pinned `56 / 118` figure is **dropped** (hand-mined at a different scope, not
  reproducible), and the `~50% miss` half is **reassigned** to `docs_index_log.py stats`, which is
  the instrument that can actually see `hit_count`. The measured figures in both entries above
  (`25 / 158`, and the `27 / 176` the human re-measured) are therefore superseded by what this entry
  records.

  **Three classifier narrowings, each with a unit test on a synthetic transcript**
  (`tests/test_docs_index_usage_report.py`), so that `direct` means a READ of `docs/*.md`:

  1. **Command names match at command POSITIONS, not as substrings of the whole line**
     (`_bash_command_names`). A `bd create --description="...docs/x.md... ahead ..."` spells `head`
     and names a docs file, and was counted as a read of it; 12 of the 176 rows on the calibration
     machine were exactly that. A name is recognized at the start of the command or after a
     separator (`;` `|` `&` `(` newline, backtick, `$(`) or an argument-forwarding wrapper
     (`xargs`/`sudo`/`time`/`env`/`nohup`). A wrapper not on that list is *missed*, which
     under-counts — the direction this fix exists to move.

     **Update (lode-61w6, 2026-09-14):** the sentence above inverts what the code does.
     `_COMMAND_POSITION_RE` knows nothing about argument-forwarding wrappers, so a name reached
     only through `xargs`/`sudo`/`time`/`env`/`nohup` is the case that is *missed*. The
     under-counting direction, and the conclusion drawn from it, are unaffected.
  2. **Write and version-control forms are excluded** (`_is_write_or_git_form`): a redirect into
     `docs/*.md`, any heredoc, an in-place `sed`, a `tee`, and `git
     commit/add/show/diff/log/mv/rm/checkout` naming a docs file. 64 of the 176 rows were the
     pipeline WRITING docs, counted as if it had read them.
  3. **The scan is scoped to the current project by default** (`project_scope_dirs`), deriving the
     transcript directory name from cwd the way Claude Code encodes it (every non-alphanumeric
     character becomes `-`), with `--all-projects` to widen. A cwd inside `.claude/worktrees/<name>`
     is normalized back to the project root first, so running this from a producer's worktree still
     scopes to the whole project; a session started in a worktree gets its own transcript directory,
     so those are included alongside the root's. Unscoped, an unrelated project on this machine
     (`harness-export`) alone contributed 53 direct and 0 index.

  **Transcript depth — a real under-count, not the cosmetic nit it was filed as.** The earlier
  review flagged that `scan()` globbed `*/*.jsonl` (depth 2) while its docstring promised
  `**/*.jsonl`. Fixing the *code* to match the docstring turns out to matter: subagent transcripts
  live one level deeper, at `<project>/<session-uuid>/subagents/*.jsonl`, so the depth-2 glob saw
  **only main-session transcripts** — and criterion 3's "split by main session vs subagent" was
  therefore splitting a population that contained essentially no subagents (the earlier
  `subagent: index=0 direct=10` came from `cwd`-fallback rows inside *main* transcripts, not from
  subagent transcripts at all). `scan()` now recurses.

  **Measured on this machine after the change** (`./venv/bin/python
  scripts/docs_index_usage_report.py`, default scope): **142 index / 431 direct** (25% index share),
  split `main: index=26 direct=59`, `subagent: index=116 direct=372`. Note the corpus is LIVE — it
  grows while it is being measured, by the very session doing the measuring, so the totals are only
  reproducible to within the traffic since. Over three runs during this review the totals moved
  (130/411 → 142/431) while the `main:` row did not.

  The human's re-measured lode-only figure of **27 / 67** is reproduced by that stable `main:` row —
  and restricting this same code to depth-1 (main transcripts only) gives **26 / 64**, the same
  figure modulo corpus growth. So the classifier tightening lands where the human measured it, and
  the rest of the difference is the subagent half the depth-2 glob had been dropping on the floor.
  The headline share barely moves between the two views (29% vs 25%), so including subagents does
  not flatter the index.

  Also fixed: `_print_split` omitted the `ambiguous` bucket from its per-day and per-role rows, so a
  bucket that exists precisely to keep unconfirmable rows OUT of the headline ratio was invisible in
  every breakdown. It is now a third column (0 across the board on this machine).

  **Update (`lode-4eyp`, 2026-11-17):** this entry is itself a backwards-pointing correction (its
  lead-in reads "CORRECTION to the two entries above"), but its date-first lead-in is not the
  Update lead-in shape, so the preamble's grep missed it. This line makes it findable; the lead-in
  itself stays as committed.

  **Update (lode-rapj, 2026-11-19):** the baseline figure here is stale: "142 index / 431 direct"
  (and the `main: index=26 direct=59` split) was measured with the pre-segment classifier. The
  `lode-wtk2` entry below ("CORRECTION: `_classify` now judges Bash SEGMENTS") re-measures it as
  224 / 438, and that entry's own nested Update re-measures it again as 237 / 451. Narrowings 1 and
  2 are stale too: the same entry replaces `_bash_command_names` with per-segment `shlex` parsing
  and renames `_is_write_or_git_form`, and its nested Update deletes the `tee` clause and the
  version-control exclusion. The `lode-4eyp` marker above says only that this entry is a
  correction, not that it was itself corrected.

  **Update (lode-2e6x, 2026-11-26):** the 142 / 431 figure and its splits, and the 224 / 438 and
  237 / 451 re-measurements the marker above names, are not to be relied on. The reason is in the
  marker of the same id under the `lode-wtk2` entry below, and in the entry "docs-index: usage
  evaluation, verdict, and ranked agent-input alternatives" (`lode-a55l6`).

  **Update (lode-yt7q2, 2026-11-26):** both defects behind the marker above are fixed in
  `docs_index_usage_report.py`; the 2026-09 figures stay unreliable, since they were produced
  before the fix and cannot be re-measured. See the entry "docs-index usage report: count each
  tool call once, and classify an index call by segment" (`lode-yt7q2`).

  **Update (lode-nsq11, 2026-11-28):** the docs index is retired, and both instruments went with
  it: `scripts/docs_index_log.py` and `scripts/docs_index_usage_report.py` are deleted, and nothing
  writes the invocation log any more. The record is the `lode-nsq11` Update on the entry
  "docs-index: usage evaluation, verdict, and ranked agent-input alternatives" (`lode-a55l6`).

