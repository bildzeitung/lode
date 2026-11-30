---
id: amiro
date: 2026-08-20
status: decided
supersedes: []
related: []
---
- **`lode backfill` with no CONNECTOR is a usage error, uniformly (`lode-pk54`, decided
  2026-08-20).** Every connector-less invocation of `lode backfill` -- bare, or with flags like
  `--dry-run`/`--db` -- now prints the full command help and exits **2** (usage error). A missing
  `CONNECTOR` means the command cannot run at all, regardless of which other flags accompany it, so
  there is no longer a separate exit-0 help branch.
  **Update (lode-pk54):** this supersedes `lode-6hi3`'s bare-invocation behavior, which printed the
  full help but exited **0**. That exit-0 shape let a scripted invocation with an unset `CONNECTOR`
  shell variable (e.g. `lode backfill --dry-run --db "$DB"` with `$CONNECTOR` empty and no
  positional argument reaching the command at all) succeed silently -- discovered while technically
  reviewing `lode-6hi3` itself. `--list` is unaffected either way: it still short-circuits to the
  bare connector-name list (exit 0) whether or not a `CONNECTOR` is also given, per `lode-6hi3`'s
  original decision.
  The echo is `typer.echo(ctx.get_help(), err=True)`, which sends the help to **stderr on the
  non-rich path only** -- matching click's own usage-error convention (a `UsageError`'s own help
  dump also goes to stderr) and keeping stdout reserved for a successful run's actual output.
  Under the rich build this repo actually ships, `ctx.get_help()` renders to **stdout** as a side
  effect and returns `""`, so the help lands on stdout and only a bare newline reaches stderr; the
  stream is therefore NOT something a caller can rely on, and the tests deliberately assert against
  the combined output. The **exit code** is the contract here, not the stream. Implemented in
  `src/lode/cli/backfill.py`; covered
  by `tests/test_cli_backfill.py`'s `test_no_argument_prints_full_help` (bare invocation) and
  `test_flags_without_connector_also_prints_full_help_and_exits_2` (flags-but-no-connector).

