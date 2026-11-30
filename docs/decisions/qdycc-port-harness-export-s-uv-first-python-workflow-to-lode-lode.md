---
id: qdycc
date: 2026-11-16
status: decided
supersedes: []
related: []
---
- **Port harness-export's uv-first Python workflow to lode (`lode-s09w`, 2026-11-16, maintainer
  decision).** lode adopts `uv.lock` + `uv run --frozen` gates in four steps; this entry records the
  decisions the whole epic rests on. Step 1 (`lode-s09w.1`) is purely additive: `uv.lock` is committed
  alongside `requirements.lock`, seeded so every runtime pin is identical in both (a transitional
  parity test, `tests/test_uv_lock_parity.py`, is the drift backstop), and `nox -s lock_currency` plus
  CI's `lock-currency` job additionally run `uv lock --check`. **Dependency freeze:** from that step
  landing until the retire child lands, `scripts/update-deps.sh` must not run and neither lock may move.
  - **The `dev` group is locked.** This **reverses `lode-g274`'s open question #1** (dev tools left
    unlocked); `ruff==0.16.3` stops being a single-tool carve-out and becomes an ordinary lock pin.
  - **The venv moves to `./.venv`** (uv's default), and the `dev` extra moves to
    `[dependency-groups]`.
  - **`scripts/python-init.sh`, `venv-install` and `compile-lock.sh` are deleted outright, with no
    compatibility wrappers.**
  - **`lode-sys4`'s derive-the-target-interpreter-from-`.python-version` machinery is superseded:** uv
    reads `.python-version` natively, so nothing needs to pass `--python-version` by hand.
  **Update (`lode-5x01`, 2026-11-16):** the "`venv-install`" in this entry's `python-init.sh` bullet is
  `scripts/venv-install.sh`. Wording only; see the `lode-5x01` entry below.
  **Update (`lode-s09w.5`, 2026-11-19):** the "`dev` group is locked" bullet above names only
  `ruff==0.16.3` as a carve-out, but the `dev` extra carried a second exact pin from the same
  unlocked-dev policy, `mkdocs-material==9.5.44` (`lode-fhql.9`). Locking the group makes it an
  ordinary lock pin too; since `lode-s09w.3` it lives in `pyproject.toml`'s `[dependency-groups]`
  `dev` group. Since `lode-s09w.2`, `docs.yml` installs from `uv.lock` (`uv sync --locked`) and must
  carry no `mkdocs-material==` pin of its own, so `tests/test_build_docs_site.py` no longer keeps a
  hand-copied pin in sync: it checks that `uv.lock` locks the version `pyproject.toml` pins.

