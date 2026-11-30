---
id: a7dwv
date: 2026-11-25
status: decided
supersedes: []
related: []
---
## Bash `git commit`/`merge`/`push` and `nox` on `trunk` ask, except under a live `/land` lock (decided, lode-21sxk)

Ruling source: `lode-8uh71` (maintainer, 2026-11-25), plus the maintainer ruling recorded on
`lode-21sxk` the same day after the first build escalated, plus a second ruling the same day
(RULING 2 on the ticket) that sent the reviewed branch back for the two amendments below.

- **Decision.** `scripts/trunk-bash-guard.sh` is a `PreToolUse(Bash)` hook that returns
  `permissionDecision: "ask"` (never `"deny"`) when a command runs `git commit`, `git merge`,
  `git push` or `nox` and the cwd's branch is `trunk`. It extends `lode-p8zl`'s `Edit|Write` guard to
  the commit and `nox -t fix` reformat that the `lode-6wgc` step-6 window leaves open. Every other
  Bash call on `trunk` stays silent, and file writes through Bash (python, sed, heredoc) stay
  uncovered by ruling. The checkpoints in `coding.md` and `code-reviewer.md` are unchanged.
- **jq.** The guard reads `tool_input.command`, so `lode-p8zl` ruling 3 (no jq) cannot hold for it;
  it follows the three older Bash guards' deny-everything-when-jq-is-missing wrapper (`lode-oii9`).
- **Lander exemption (option 1 of the escalation).** `/land` runs unattended on `trunk` in the main
  checkout and itself merges, commits `--no-verify`, pushes and re-gates there. An `ask` forces a
  prompt that the classifier does not decide, so the unattended loop would stall. Sources
  (RULING 2): the hooks doc (https://code.claude.com/docs/en/hooks) says "In auto mode, a
  PreToolUse hook's "ask" normally sends the tool call to the permission prompt, and the classifier
  doesn't decide it.", and the permission-modes doc
  (https://code.claude.com/docs/en/permission-modes) says auto mode "still shows you those prompts"
  when an ask rule or a hook forces them. Both quotes were re-read on the live pages at review.
  Neither page states in one sentence how a hook `ask` ranks against a `permissions.allow` rule in
  default mode, so the ticket's "even over `permissions.allow`" is read from those two sentences,
  not quoted. Replay of 757 past `/land` Bash calls from the main checkout: 130 matched the
  as-built guard. RULING 2 says all 130 ran between a land-lock acquire and its release; the
  review's own check by session order found 121, the other 9 being `bd` calls made after the
  release whose quoted prose mentions a command. The final guard matches 119 of the 757 and all
  119 ran between an acquire and its release, so the lock exemption covers every one. The guard is
  therefore silent when the branch is `trunk` AND
  `scripts/land-lock.sh held` reports a live lock. `held` is a new read-only subcommand; it and
  `acquire` call the same `lock_staleness` function, so the two cannot disagree about which lock is
  live. A stale lock does not exempt.
- **What the exemption covers, read off `.claude/skills/land/SKILL.md` at review.** Every
  `git commit`, `git merge`, `git push` and `nox` call the skill makes on `trunk` sits between
  Section 0's `acquire` and the pass-end release, the branch deletes and the `MISTAKES.md` commit on
  a pass that never reaches Section 4 included. The exemption lapses if such a call starts more than
  `LAND_LOCK_STALE_SECONDS` (default 1800) after the pass's last heartbeat: the pass then gets the
  `ask` and waits for a human. The most exposed calls are Section 4's reformat commit and
  `git push origin trunk`: they follow Section 3's combined re-gate with no heartbeat in between,
  so that re-gate has to finish inside the window.
- **Accepted limit.** While a land pass holds the lock, any other agent whose cwd falls back to
  `trunk` is exempt too. This bends `lode-8uh71`'s "never tell a subagent from the main session"
  point on purpose. "Holds" means the record is live, not that a pass is running: a pass that dies
  without releasing leaves the guard silent on `trunk` until the record ages out, up to
  `LAND_LOCK_STALE_SECONDS` after its last heartbeat. A record with no readable age (an empty or
  cut-off `land.lock`) never ages out: `acquire` skips every tick and `held` reports it live, so
  the guard stays silent until someone deletes the file. Not ruled on; `held` reads such a record
  as live because `acquire` does, and `acquire` does because a heartbeat's rewrite can be caught
  half-written (follow-up `lode-409kw`).
- **Quote-aware matching (RULING 2).** The first build matched quoted text and heredoc bodies like
  commands, on the reasoning that a false ask is cheap. RULING 2's replay of 2,014 past
  main-checkout Bash calls showed 40 non-`/land` asks, only 12 of them a real trunk merge, push or
  `nox`: 28 were false (14 of them in `/sweep`, which pastes ticket prose into `bd` calls). The
  matcher now ignores heredoc bodies, the contents of quoted strings and comments, except (i) a
  quoted string that is the argument of `-c` or `eval` and (ii) a heredoc body whose command line
  names bash, sh, dash or zsh. A double-quoted string holding `$(` is also kept.
  - **Changed at the second review, because blanking a string must not hide a real command.** As
    built, a blanked string vanished from the word list, so `git -C "$ROOT" commit` and
    `"$ROOT/.venv/bin/nox" -t fix` stopped asking; and a quote the scan paired wrongly (an
    apostrophe in a heredoc whose delimiter it did not recognise, a `$'it\'s'` string, a quote
    inside `"$(...)"`) blanked the command that followed. Now a string that is text is kept as
    one word, each space and separator in it replaced, so it holds its place and a quoted path or
    subcommand still reads; any heredoc delimiter is recognised; and when the scan cannot pair
    something the WHOLE command is matched unstripped rather than only the text after that point.
  - **Replay of the final guard** over the same 2,014 calls, run from a trunk checkout with no lock
    held: 15 non-`/land` asks (12 real trunk merge/push/`nox`, 2 real commits in a scratch repo
    reached by `cd $D`, 1 `python3 -c` string quoting a `nox` command) and 119 `/land` asks, the
    same calls before and after the second review's changes. The 11 `/land` calls that no longer
    ask are all `bd`, `cat`, `grep` or `bd-docs-nit.sh` calls whose quoted prose or heredoc
    mentions a command, none a real trunk write (each read at review).
  - The script header's KNOWN LIMITS lists the false asks, the misses that remain (an unknown word
    before the command, a command in backticks inside double quotes, wrong pairs that come out
    even) and which leading `cd` is followed.

  - **Update (lode-u4ea7, maintainer ruling 2026-11-25, from the second review's finding 8):**
    `git rebase` and `git cherry-pick` also ask on `trunk`, under the same contract and the same
    matcher. `git pull` stays silent on purpose: the main session pulls on `trunk` routinely and
    would be prompted constantly. The lock exemption has nothing new to cover: read at build and
    grepped at review (`.claude/`, `scripts/`), no `/land` or `/sweep` flow and no script runs
    either command (`land/SKILL.md` names `pull --rebase` only to forbid it). Limit found at
    review, run in a scratch repo: a rebase of `trunk` stopped on a conflict detaches `HEAD`, so
    the branch gate reads `HEAD` and every guarded command is silent until the rebase ends. The
    gate behaved this way before this ticket. The header's KNOWN LIMITS has the detail; whether to
    close it is `lode-3cxzs`.

  - **Update (lode-v62sn, 2026-11-25):** the "Accepted limit" bullet's reason for `acquire`'s
    reading, "a heartbeat's rewrite can be caught half-written", no longer holds. Since
    `lode-409kw` landed, `heartbeat` stages the record in a temp file and renames it over
    `land.lock`: a reader sees the old record or the new one, and a heartbeat that fails or is
    killed leaves the previous record in place. The known remaining sources of a record with no
    readable age are a hand edit and an `acquire` cut off mid-create: when this was written,
    `write_lock` made the file before filling it, and a killed `acquire` left a 0-byte `land.lock`
    (run at review). `lode-7ruca` covers that; it was open, its fix built but not landed. How
    `acquire` and `held` read such a record is unchanged and still not ruled on: the maintainer
    note on `lode-409kw` (2026-11-25) says only "No change to held/acquire's reading of an
    unreadable record is ruled".

  - **Update (2026-11-25, maintainer edit):** `lode-7ruca` landed (merge `dbbfe07f`): `acquire` now writes
    its record to a temporary file and only then creates `land.lock`, so it can no longer leave a
    partial one. A hand edit is the only known remaining source of a record with no readable age.
    The reading is still not ruled on.

  - **Update (lode-3cxzs, maintainer ruling 2026-11-25):** the MID-REBASE limit above is closed,
    option (b). When `git rev-parse --abbrev-ref HEAD` prints `HEAD`, both `trunk-bash-guard.sh`
    and `trunk-write-guard.sh` also read `rebase-merge/head-name` and `rebase-apply/head-name`
    under the checkout's own git dir (`--absolute-git-dir`: rebase state is per worktree) and treat
    `refs/heads/trunk` as trunk, so `git rebase --continue`, `git commit`, `git push`, `nox` and
    Edit/Write ask while a rebase of trunk is stopped. The cost is that they also ask during the
    maintainer's own approved rebase of trunk; the guards are Claude Code hooks, so that cost lands
    only on Claude's tool calls, which is the case to stop. Any other detached HEAD stays silent.
    Two consequences the ruling does not name, both run at review in a scratch repo. After a
    `git pull --rebase` on `trunk` that stops on a conflict (the pull itself is still silent),
    `git rebase --continue`, `git rebase --abort` and Edit/Write ask. A rebase of another branch
    that also moves `trunk` (`--update-refs` from a branch stacked on it) is silent when it starts
    and while it is stopped: the checkout was never on `trunk`.

