---
id: 3t154
date: 2026-11-21
status: decided
supersedes: []
related: []
---
## A stale `uv.lock` is fixed by `scripts/update-deps.sh --reconcile`, a no-upgrade mode (decided, lode-trw1)

Maintainer ruling 2026-11-21, option (a). `lode-z5ip` made `scripts/update-deps.sh` the only named
way to regenerate `uv.lock`, but the script only upgraded, so the `nox -s lock_currency` exit-1
message ("run the script") sent someone who had edited one dependency into a whole-lock upgrade.
Decided: `--reconcile` runs plain `uv lock` through the same version-diff, promote, gate and
rollback path, so only what the `pyproject.toml` edit made stale is re-resolved and every other pin
stays. The release-age cutoff ruled for the upgrade modes (`lode-3s4d`, not built when this was
written) does not apply to it, since a reconcile must not downgrade an existing pin, and it excludes
`--package`. The `lock_currency` message, `docs/stack.md`, `docs/onboarding.md` and the script
header all name it. Rejected: documenting `--package NAME` as the reconcile path (no natural NAME
for a removed dependency or a `requires-python` change), and ruling that a whole-set upgrade on
every edit is intended. Not ruled: a green reconcile files the churn-evaluation stub (`lode-i642`)
like any other green run, which for a branch that only added a dependency is a ticket with nothing
to evaluate. Open in `lode-7qo1`.
  - **Update (lode-7qo1, 2026-11-21, maintainer):** option (c). On a green `--reconcile`, the
    churn-evaluation stub files only when an existing pin moved across a minor or major (a range or
    `requires-python` edit); pure additions and removals never file in that mode, so the "Not
    ruled" sentence above no longer holds. `--reconcile` is to be run straight after the
    `pyproject.toml` edit, since a mid-branch unrelated red test rolls the lock back. The
    empty-diff no-op cost (a reconcile with nothing to change still rebuilds `./.venv` and runs
    both gates) is not ruled and is left as is. As built (not part of the ruling's text): the test
    reads the lock diff, not the edit that caused it, so an added dependency that forces an
    existing pin across a minor or major files too, as does a package that gains or loses one of
    several resolved versions; and a ticket that does file still carries the whole version diff,
    additions and removals included.

