---
id: yc5us
date: 2026-11-21
status: decided
supersedes: []
related: []
---
## A release-age cooldown for lock refreshes (decided, lode-3s4d)

Raised at `lode-1pnt`'s review: `scripts/update-deps.sh` took whatever was newest on PyPI, and the
2026-11-20 refresh pinned releases only hours old (backrefs 8.3.1, platformdirs 4.14.8). Nothing
was wrong with that lock, but a release pulled or found malicious days after publication would
already be hash-pinned.

Maintainer ruling 2026-11-21: a 7-day release-age cutoff, applied to the two upgrade modes
(whole-set and `--package`) only, never to `--reconcile` (`lode-trw1`), with an explicit override
for a security fix that must be taken at once. Built here: the script passes
`--exclude-newer "7 days"`; the override is `--no-cooldown`; the value lives in
[`configuration.md`](../configuration.md#lock-refresh-release-age-cooldown-cooldown-in-scriptsupdate-depssh-lode-3s4d).

Probes (uv 0.11.7, real PyPI). The first two are the probe the ruling required, run at build on a
throwaway project and repeated at technical review on a copy of this repo's `pyproject.toml` and
`uv.lock` (trunk `6d0205df`, 2026-11-21). The rest were run at review only, on that copy.

- `uv lock --exclude-newer <date>` **is recorded** in `uv.lock` (`[options] exclude-newer = ...`;
  a relative `"7 days"` also records `exclude-newer-span = "P7D"`). A later plain
  `uv lock --check` then **exits 1** ("Resolving despite existing lockfile due to removal of global
  exclude newer"), so `nox -s lock_currency` and CI's lock-currency job would go red on every
  upgrade written this way.
- A later plain `uv lock` (which is exactly what `--reconcile` runs) **drops** the recorded option
  and **keeps every pin**: on the repo copy the lock before and after it differed only by the
  `[options]` table, for both upgrade modes. After it, `uv lock --check` exits 0.
- **The cutoff binds the whole resolution, so an existing pin younger than it moves back.**
  `uv lock --upgrade-package typer --exclude-newer "7 days"` moved 16 pins to an older release
  (typer itself 0.29.2 -> 0.29.1, pydantic 2.14.4 -> 2.14.3, backrefs 8.3.1 -> 8.3, platformdirs
  4.14.8 -> 4.14.5 and twelve more) and added `tld`, which courlan 1.4.0 (back from 1.5.0)
  depends on. `--upgrade` gave the identical lock. Every one was a pin taken with no cutoff inside
  the last 7 days.
- With `typer>=0.29.2` in `pyproject.toml` the cooled-down run fails: uv reports that the release
  "was published after the exclude newer time" and the requirements are unsatisfiable.
- `UV_EXCLUDE_NEWER="7 days"` reaches a plain `uv lock`, which is what `--reconcile` runs: it
  moved the same pins back and recorded the cutoff, which the ruling forbids. An `exclude-newer`
  in a `uv.toml` beside `pyproject.toml` does the same and also makes `uv lock --check` exit 1.
  `[tool.uv] exclude-newer` in `pyproject.toml` was not probed.

Mechanism chosen, keeping `lock_currency` green: the cutoff is a CLI flag the script appends to
its `uv lock` command after the mode chain, for every mode except `--reconcile`, followed by one
plain `uv lock -q` that strips the recorded option; `UV_EXCLUDE_NEWER` is unset at script start. Rejected: `[tool.uv] exclude-newer` in `pyproject.toml` (reaches `--reconcile` and
every `uv lock --check`, and its fixed date goes stale), and leaving the recorded cutoff in the
lock (red `lock_currency`). Caveats: the cutoff is not recorded, so a later reader of `uv.lock`
cannot tell it was taken under a cooldown; and a cutoff set in a `uv.toml` is not guarded against,
since the script unsets only the environment variable.

Not covered by the ruling, open in `lode-hdob`: a pin taken with `--no-cooldown` is younger than
the cutoff, so the next cooled-down run inside 7 days moves it back to the release it replaced.
The version diff lists the line; nothing else flags it. Traced with the pins above, which were
taken with no cutoff; not run with an actual `--no-cooldown` pin.
  - **Update (lode-hdob, 2026-11-23, maintainer):** decided, so the "open in `lode-hdob`" above no
    longer holds. Ruling 2026-11-21, as recorded on the ticket: "option (c). A cooled-down
    update-deps.sh run never moves an existing pin back. Every package already in uv.lock gets
    --exclude-newer-package NAME=&lt;upload-time of its currently locked version, read from
    uv.lock&gt;, so the cutoff binds only releases newer than the pin. NOT 'NAME=now': that would let
    an upgrade of an existing package take a release inside the window and defeat the cooldown."

    Built: for every registry package whose locked release is younger than the cutoff,
    `scripts/update-deps.sh` also passes `--exclude-newer-package NAME=<upload time of the locked
    release>`, read from `uv.lock`'s own `upload-time` values (the newest across that package's
    files; `dep_cooldown_exemptions` in `scripts/dep-churn-lib.sh`). The pin is kept, releases
    uploaded after it are still excluded, and a `--no-cooldown` security fix is held by later
    cooled-down runs. The script needs GNU `date -d`. The header of `scripts/update-deps.sh`,
    `configuration.md` and `onboarding.md` state the same.

    **The build is narrower than the ruling's wording, and this is the builder's and the
    reviewer's reading, not a second maintainer statement.** The ruling names every package in
    `uv.lock`; the build exempts only pins younger than the cutoff. uv's per-package date replaces
    the global cutoff in both directions, so a pin older than the cutoff that is given its own
    upload time cannot upgrade at all, and the literal form would make both upgrade modes change
    nothing. Probed at review (below). What each package gets is the later of the global cutoff
    and its pin's upload time, which keeps both things the ruling states: no pin moves back, and
    every release uploaded after the pin is still bound.

    Probes (uv 0.11.7, real PyPI, a copy of this repo's `pyproject.toml` and `uv.lock` on
    2026-11-23; 17 packages exempted, `anthropic`, `zensical` and `zensical-ui` among them).
    - At build: `uv lock --upgrade` and `uv lock --upgrade-package typer`, each with
      `--exclude-newer "7 days"` plus the exemptions and followed by a plain `uv lock`, changed no
      pin, and `uv lock --check` then exited 0. Repeated at review for `--upgrade`: the lock came
      back byte-identical. So the fourth probe of this entry (a release `pyproject.toml` requires
      inside the window) no longer fails when that release is already locked, which is what the
      `zensical==0.1.3` refusal was.
    - At review, an old pin upgrading under the exemptions, which the build had not probed. With
      certifi, idna, httpcore2 and httpx2 first moved to older releases on the copy, the script's
      own `--dry-run` took certifi 2026.5.20 -> 2026.10.23, idna 3.11 -> 3.20 and httpcore2 and
      httpx2 2.3.0 -> 2.16.0 (not 2.16.2, which was inside the window), re-added httpx2-jsfetch,
      which the staging had dropped, and moved none of the 15 pins still younger than the cutoff.
      `--package certifi` moved certifi only; `--package typer`, a young pin, changed nothing.
    - At review, the literal form: on the same staged lock, `uv lock --upgrade --exclude-newer
      "7 days"` with the exemptions plus `certifi=<upload time of 2026.5.20>` left certifi at
      2026.5.20 while idna and httpx2 upgraded.
    - At review, why the newest file's time: `typer` exempted at its wheel's upload time, 1.2 s
      before its sdist's, moved 0.29.2 -> 0.29.1. `uv.lock` drops trailing zeros from the
      fraction (`...:20.49Z`), so the script compares the times on a fixed-width key; a plain
      string comparison picks the wrong file when two times differ only past such a fraction.
    - Not checked against a real run: a dependency `--reconcile` newly adds is exempted from the
      next cooled-down run by the same rule.

    Limit of the mechanism, not ruled on, open in `lode-amyi`: the per-package date admits every
    release of that package uploaded up to it, so a cooled-down run can take a release inside the
    window for an exempted package when a higher version was uploaded before the pin. Traced on a
    throwaway project: urllib3 pinned at 1.26.20 (uploaded 2024-08-29) under a global cutoff of
    2024-06-01 plus the exemption the script would pass went to 2.2.2 (uploaded 2024-06-17);
    without the exemption it went to 2.2.1 (2024-02-18). The other shapes (a package locked at
    two versions of which one is young, an old release that gained a file inside the window)
    follow from the same rule and were not run.
  - **Update (lode-amyi, 2026-11-23, maintainer):** decided, so the "open in `lode-amyi`" above no
    longer holds. Ruling, option (b), the refuse form: after the cooled-down pass,
    `scripts/update-deps.sh` compares each package it exempted (pin younger than the cutoff, given
    `--exclude-newer-package`) against its pre-run locked version. If any exempted package's
    version changed, the script exits non-zero naming each such package with old -> new, unless an
    explicit `--allow-exempt-move` flag is passed. Rationale: after the `lode-hdob` ruling an
    exempted pin should never move in a cooled-down run, so any move means the cooldown was
    bypassed for that package; a warning that scrolls by is too weak for a supply-chain rule.
    Built: `dep_exempt_moves` in `scripts/dep-churn-lib.sh`, called from `update-deps.sh` right
    after the version diff is printed and before anything is installed or gated; the refusal
    restores the lock itself. Stated in `configuration.md`.

    **What the ruling does not state is the builder's and the reviewer's reading, not a second
    maintainer statement.** `--dry-run` is refused too (exit 1), so a dry run does not exit 0 on
    a run the real mode refuses. An exempted package that leaves the lock is not a move. With
    `--allow-exempt-move` the script names the moved pins on stderr and carries on. The check
    compares versions only, so it refuses more than the rationale's "the cooldown was bypassed"
    covers: a move to a release older than the global cutoff (for example a pin moved down by a
    new cap in `pyproject.toml`) is refused as well, and the message says the release taken can
    be one inside the window, not that it is.

    Probes at review (uv 0.11.7, real PyPI, 2026-11-23; the tests use a stub `uv`).
    - The traced case above: a throwaway project with urllib3 locked at 1.26.20 and the script's
      `COOLDOWN` set to `900 days` (a cutoff of 2024-06-06). `--dry-run` printed
      `urllib3 1.26.20 -> 2.2.2`, refused with exit 1 and left the lock as it was;
      `--dry-run --allow-exempt-move` named the pin and exited 0.
    - A copy of this repo's `pyproject.toml` and `uv.lock`, 14 pins exempted: `--dry-run` and
      `--dry-run --package typer` changed no pin and were not refused.
    - Not run against a real `uv`: a refusal outside `--dry-run`, a move to a release older than
      the cutoff, and the two-version and late-file shapes named above.

