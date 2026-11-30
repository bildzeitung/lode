---
id: whx0k
date: 2026-11-27
status: decided
supersedes: []
related: []
---
## docs-index usage report: count each tool call once, and classify an index call by segment (lode-yt7q2)

Fixes the two defects `lode-2e6x` found in `scripts/docs_index_usage_report.py`, independent of the
`lode-a55l6` ruling. The mechanism is the ticket's, traced there in the code and measured on the
2026-11 transcripts; this entry records the fix.

- **Each tool call is counted once.** `scan()` now counts a `tool_use` id once. Claude Code
  writes most assistant turns twice, an `assistant` line (timestamp, cwd)
  and a timestamp-less, cwd-less `api-request-blob` line, so the timestamped copy is kept and with
  it the correct day and main-versus-subagent role. A block with no id is never merged. Dedupe on
  the id rather than on the line `type` so a further format change cannot bring the repeats back.
  The dedupe spans every transcript the report scans rather than one file (changed at review):
  one subagent transcript sits under three session directories on this machine, two of the
  copies carry its calls only on `api-request-blob` lines, and a per-file dedupe left their 10
  rows in the `unknown` day and the `main` role.
- **`index` is judged per Bash segment.** A segment counts only when its command is the script
  itself, or is `python*` or `uv` and the script is the word a `python*` word runs, with only
  options between the two. `sed`, `grep`, `bd` and `cat` naming the script, and
  `test_docs_index_query.py`, no longer count. Nor does the script handed as a file to what `uv
  run` or `python` really runs (changed at review): the ticket's rule, "an interpreter or `uv`
  with the script as an argument", still counted forms such as `uv run --frozen ruff format
  scripts/docs_index_query.py` and `uv run --frozen python edit.py scripts/docs_index_query.py`,
  5 of the 285 calls it matched, none of which runs the index. The narrower rule misses `python
  -X importtime <script>` and `uv run <script>`; neither form is in the transcripts.
- **Measured after the fix** (2026-11-27, transcripts 2026-11-14 to 2026-11-27, default scope):
  280 index / 2,975 direct (9% index share), `main: index=19 direct=87`, `subagent: index=261
  direct=2888`, and no `unknown` day row. The days up to 2026-11-26 sum to 276 / 2,914. The
  `lode-a55l6` entry gives 273 / 2,838 by distinct id, measured during 2026-11-26 with the
  ticket's wider index rule.
- **Still missed (`lode-k813a`):** an index run on the same physical line as the closing quote of
  a multi-line quoted argument (`python3 -c "<several lines>"; uv run --frozen python
  scripts/docs_index_query.py "x"`). `_split_segments` splits on newlines before it honours
  quotes, so that line starts with an unmatched quote and yields no command name. 3 index runs
  in the same transcripts are lost this way, about 1%. A direct read behind such a quote is
  lost the same way; a probe for that one shape found none.
- Figures the report printed before this change are not comparable with ones printed after it.
  The `lode-dozi` and `lode-wtk2` entries each carry an Update marker saying so. The `lode-a55l6`
  entry needs none: its own text calls the report's figures wrong and gives its counts by
  distinct id.

  **Update (lode-k813a, 2026-11-26):** the "Still missed" bullet is fixed in part.
  `_split_segments` now splits at a newline only outside quotes. Measured by running the script
  from before and after the fix over the same transcripts (2026-11-14 to 2026-11-27, default
  scope) and comparing by `tool_use` id: 6 calls change class. 2 index runs behind the closing
  quote of a multi-line argument are now counted. So are 2 direct reads on a line that ended
  inside an open quote (a multi-line commit message): such a line was judged whole, as its first
  command, an in-place `sed`. 1 index row and 1 direct row that were never real are gone: a line
  of quoted `bd create` text that began with the script's path, and a `grep` of a non-docs file
  whose line ended inside an open quote and so took the docs path of the `git add` after it. The
  report printed 283 / 2,995 before and 284 / 2,996 after. The third of the 3 lost index runs is
  still missed, as is any command whose quoted text holds an escaped quote or whose quote opens
  mid-word: the newline scan follows the shell there and the `shlex` separator split does not
  (`lode-d3snk`).
  **Update (lode-d3snk, 2026-11-27):** the escaped-quote and mid-word-quote misses above are fixed.
  The `shlex` separator split is gone; one scan decides what is quoted, and it also keeps a
  `<<` inside a quoted argument from opening a heredoc. One `<<` inside a quote still opens
  one: in a double quote after a `$(` on the same line, as in `git commit -m "$(cat <<'EOF'`,
  whose body is dropped as before. Measured by running the script from before and after the fix
  over the same transcripts (2026-11-14 to 2026-11-27, default scope) and comparing Bash calls
  by `tool_use` id: 13 calls change class, and each command was read in full. 1 index run is
  now counted (the third lost run). 9 direct rows are now counted: 8 are a `grep`, `sed`, `awk`
  or `tail` of a docs file in a command that held an escaped or nested quote, and 1 is a
  `grep -v` whose pattern names a docs path, which the classifier does not tell from a path it
  reads. 3 direct rows are gone: 2 are `bd create --description="..."` text whose quote opened
  mid-word, and 1 is a `python -c "..."` probe from this ticket's own review that held `grep`
  commands as strings. The report printed 299 / 3,124 before and 300 / 3,130 after. Not fixed:
  ANSI-C quoting is read as a single quote, so the `\'` in `$'it\'s'` closes it and a command
  after it on the same line is missed. A scan that reads it changed no call on these
  transcripts.

