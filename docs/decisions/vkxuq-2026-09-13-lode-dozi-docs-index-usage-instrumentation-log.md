---
id: vkxuq
date: 2026-09-13
status: decided
supersedes: []
related: []
---
- **2026-09-13 (`lode-dozi`) — docs-index usage instrumentation: log location, fields, and the
  transcript-mining split.** Two instruments, both outside git and independent of each other, added
  because `lode-t6o1` shipped the docs FTS5 index (see this file's `lode-t6o1` entry above) as
  guesswork with nothing measuring whether it helps.

  1. **Invocation log** (`scripts/docs_index_log.py`): every run of `scripts/docs_index_query.py`
     appends one JSON line to `$XDG_CACHE_HOME/lode/docs-index-log.jsonl` (falling back to
     `~/.cache/lode/docs-index-log.jsonl` the same way, and under the same relative-path-ignored
     rule, as `docs_index_build.cache_db_path()` — deliberately duplicated rather than imported, to
     avoid a second independent load path for `docs_index_build`; see that module's own
     `_load_build`/`_load_log` docstrings on why two independent loads of the same module is
     unsafe). Fields per line: `timestamp`, `query`, `hit_count`, `fallback_fired` (always `False` in
     this diff — no AND->OR fallback exists yet; the field is reserved so the sibling ticket adding
     one, `lode-qcp0`, needs no second schema change), `elapsed_ms`, `cwd` (main checkout vs a
     `.claude/worktrees/<hash>` path is a proxy for main session vs producer), plus a fixed
     allowlist of harness env vars when set (`CLAUDECODE`, `CLAUDE_CODE_SESSION_ID`,
     `CLAUDE_CODE_CHILD_SESSION` — never a full `os.environ` dump, which would leak unrelated
     secrets into a cache-dir file with no access controls). `scripts/docs_index_log.py stats`
     summarizes a log: invocation count, miss rate, top zero-hit queries.

     **Update (lode-61w6, 2026-09-14):** the AND->OR fallback (`lode-qcp0`) landed on trunk before
     `lode-dozi` did, and the trunk-merge pickup wired `fallback_fired` to the real per-invocation
     flag, so the field is live, not reserved — the always-`False` statement above describes the
     pre-merge branch only.
  2. **Transcript-mining script** (`scripts/docs_index_usage_report.py`): reads
     `~/.claude/projects/**/*.jsonl` (Claude Code session transcripts) and classifies each
     `tool_use` block as an index invocation (a `Bash` command containing `docs_index_query.py`) or
     a direct, read-style access to `docs/*.md` (`Bash` grep/sed/head/cat/tail/awk mentioning
     `docs/` and `.md`; the `Read` tool on a `docs/*.md` path; the `Grep` tool with no
     path/glob narrowing it away from `docs/`), split by day (`timestamp[:10]`) and main-session vs
     subagent (`isSidechain`). It reads only `tool_use` blocks — never `tool_result`, whose content
     shape is inconsistent (a plain string in some transcripts, a list of content blocks in others)
     — and a JSON-parse failure on any one line is skipped, not fatal, matching the invocation log's
     own degrade-not-crash rule. It writes nothing under `~/.claude/projects`.

  **Why this needs a second instrument at all, not just the log:** the log records the index's OWN
  use; it cannot show the comparison against a hand grep of `docs/*.md`, because a producer that
  greps `docs/*.md` by hand never touches the index or its log. Only mining transcripts can show
  index-vs-grep.

  **Not verified end-to-end against this machine's real transcripts as part of this ticket** — auto
  mode's own PII classifier denies reading `~/.claude/projects/**/*.jsonl` content directly from a
  producer's Bash tool, so `scripts/docs_index_usage_report.py` is tested here only against
  synthetic fixtures under `tmp_path` (`tests/test_docs_index_usage_report.py`) that reproduce the
  transcript shapes actually observed (`isSidechain`, `timestamp`, `message.content[].type ==
  "tool_use"`) without reading real session content. A human (or an agent context this classifier
  doesn't gate) should run `./venv/bin/python scripts/docs_index_usage_report.py` against this
  machine's real transcripts to confirm it reproduces the 2026-09-13 retrospective baseline (56
  index invocations / 118 direct greps / ~50% miss) within tolerance, per this ticket's acceptance
  criteria — recorded here rather than silently claimed as done.

  **Technical-review addendum (2026-09-13, `lode-dozi`) — the baseline did NOT reproduce; the
  main-vs-subagent split needed a different signal, which this ticket's own log design already
  names.** The paragraph above asked for a real-transcript run; the technical review was able to make
  it (the producer's PII-classifier block did not apply there) and reports three things.

  1. **The numbers do not match, and lean the other way.** Against 153 transcripts the script
     produces **25 index invocations / 158 direct `docs/*.md` accesses** (a 14% index share), not the
     retrospective **56 / 118**. So the index looks *less* used, and direct grepping *more* common,
     than the hand count suggested. Whether 25 / 158 is the true baseline and the hand-mined 56 / 118
     was differently scoped — or the classifier is still mis-scoped — is left to a human; this entry
     records the measured figure rather than quietly claiming the criterion met.
  2. **The `~50% miss` figure is not produced at all, by design.** The script reads only `tool_use`
     blocks, never `tool_result`, precisely because `tool_result` content shape is inconsistent (see
     the caveats in that module's docstring). Hit/miss therefore has to come from the invocation log's
     own `hit_count`, which is what `docs_index_log.py stats` reports — the two instruments split this
     dimension between them rather than both parsing it.
  3. **`isSidechain` alone cannot carry the main-vs-subagent split on this Claude Code version.** It
     is present on all 16,751 message entries in these transcripts and **`false` on every one**, so
     the `per_role` section could only ever print a single `main:` row — dead output that reads as
     data. Fixed at review by falling back to the `cwd` of the transcript entry: a
     `.claude/worktrees/<hash>` cwd is the *same* main-checkout-vs-producer proxy this ticket's
     invocation log already uses for its own `cwd` field, so this is the ticket's own design applied
     consistently, not a new signal invented at review. With the fallback the split is real
     (`main: index=25 direct=148`, `subagent: index=0 direct=10`).

  Also at review: an **unnarrowed `Grep`** (no `path` and no `glob`, so it defaults to the whole repo
  and *might* have read `docs/`) was being counted as a `direct` access, which would inflate the
  headline ratio with cases that cannot be confirmed. It is now its own `ambiguous` bucket, reported
  on its own line and excluded from the index-vs-direct ratio. On this machine that bucket is **0**,
  so the 158 above does not depend on the change — but the headline number is no longer able to
  silently absorb unconfirmable hits.

  **Update (lode-rapj, 2026-11-19):** the measured figures in this entry are stale: the pinned
  baseline of 56 index invocations / 118 direct greps (and its "~50% miss"), the review addendum's
  25 / 158 re-measure, and its per-role split (`main: index=25 direct=148`,
  `subagent: index=0 direct=10`). The 2026-09-14 `lode-dozi` entry below ("CORRECTION to the two
  entries above") drops the 56 / 118 pin, reassigns the miss rate to `docs_index_log.py stats`, and
  supersedes 25 / 158. Its "Transcript depth" paragraph shows the split was not real: the scan saw
  only main-session transcripts, so the `subagent:` row came from rows inside main transcripts. Its
  "two entries above" are this entry's body and its own "Technical-review addendum", which share
  this one bullet. The `lode-61w6` marker above covers a different claim.

