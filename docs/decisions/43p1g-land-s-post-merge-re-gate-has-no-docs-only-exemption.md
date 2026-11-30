---
id: 43p1g
date: 2026-11-28
status: decided
supersedes: []
related: []
---
## /land's post-merge re-gate has no docs-only exemption (decided, lode-brbhf)

Maintainer ruling on `lode-6lw71`, 2026-11-28, option A. `/land` Section 3 used to skip nox for a
merge set that touched only docs, running `scripts/validate-mermaid.sh` alone. That was the
file-type reasoning `lode-31kju` ruled out for merges made directly to `trunk` (`CLAUDE.md`: the
gates run on the merged result, whatever file types the merge touches). `linkcheck` reads every
tracked markdown file, and tests under `tests/` read files under `docs/`
(`tests/test_decisions_supersession_markers.py` reads this one), so a docs-only merge set can turn
the gates red.

The ruling: every merge set that merged anything gets the full re-gate command (`nox -t fix`,
`nox -s tests`, `nox -t everything-else`, `nox -s lock_currency`), whatever file types it touches.
`scripts/validate-mermaid.sh` still runs when a merged diff touches a `docs/` diagram. The
empty-merge-set skip (`lode-0jan`) stays: with nothing merged there is nothing new to certify.

`code-reviewer.md` step 3 said a docs-only branch has no Python gate, which contradicted its
step 5 (all three buckets); it now says a docs-only branch runs step 5 in full.

`.claude/skills`, `.claude/agents`, `docs/`, `CLAUDE.md` and `AGENTS.md` were searched for another
gate exemption argued from file type. Two were found and left as they are; `coding.md` step 7 is
not one, since it already runs the builder gates for a docs-only or shell-only change. The first:
`/land` commits a `MISTAKES.md` entry directly on `trunk` and pushes it with no gate run after the
commit, on the stated ground that the file holds nothing `nox` would catch; `linkcheck` reads that
file (probed at review: a missing doc path appended to it fails the session). Whether to gate that
commit is the open decision `lode-3qi40`. The second: the `bd`-generated Session Completion block
in `CLAUDE.md` and `AGENTS.md` says "Run quality gates (if code changed)"; `bd init` regenerates
that block, and its own text puts it below repository instructions.

**Update (lode-rzcvv, 2026-11-28) -- DECIDED (maintainer):** the first exemption is closed, option
A of `lode-3qi40`. Both places in `.claude/skills/land/SKILL.md` that commit a `MISTAKES.md` entry
on `trunk` (Section 4's block and the copy under Stop and report) run `nox -t everything-else`
after the commit and before the push; nothing is pushed red. The "nothing `nox` would catch"
justification is removed from Section 4. Two details were added at technical review, not by the
ruling (which allowed amend or re-commit): a red that names `MISTAKES.md` is fixed by amending the
entry's commit only, because the Stop and report push accepts exactly one unpushed commit; a red
that names nothing in `MISTAKES.md` stops the pass unpushed, since editing the entry cannot fix it.

