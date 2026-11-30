---
id: s4phr
date: 2026-08-12
status: decided
supersedes: []
related: []
---
- **2026-08-12 — RECONFIRMED (`lode-fhql.1`, maintainer decision): the PyPI `lode` name collision is
  INERT, because lode does not publish to PyPI.** Filed because the `lode-fhql` brand epic was
  scoped on the opposite premise and had built its whole critical path on it. `pyproject.toml`'s
  `[project] name = "lode"` collides with an unrelated project already holding that name on PyPI, so
  `pip install lode` installs something else. The epic recorded that as a *blocking constraint* —
  "lode therefore cannot publish under that name" — and made a P0 human keep-or-rename decision the
  root blocker of all eleven of its children. That premise was already refuted by
  [release.md](../release.md)'s **Non-goals** section, owner-confirmed 2026-07-07: *"No PyPI releases.
  lode publishes a GitHub release with the wheel and sdist attached as downloadable artifacts —
  nothing is pushed to PyPI. Don't assume `pip install lode` works."* Verified independently while
  challenging the epic: there is no `twine`, no `pypa/gh-action-pypi-publish`, and no PyPI reference
  anywhere in `.github/`, `noxfile.py`, or `scripts/`. **What the name actually is today:** the
  wheel-filename identifier for an artifact attached to a GitHub release — a local label, not a
  claim on a namespace. Nothing is blocked by another project owning that namespace on a registry
  lode never pushes to. **Consequence:** no rename, `pyproject.toml` is left alone, `lode-fhql.1`
  demoted from a P0 root blocker to P3 informational (its trademark and search-collision findings
  still feed the brand brief; its packaging verdict is moot), and the brand epic lost the human gate
  at its root entirely. **What remains real** is documentation, not packaging: `README.md` and
  [onboarding.md](../onboarding.md) must show an install path a new user can actually run and must not
  imply `pip install lode` works, since that command installs a different project
  (`lode-fhql.2`). **Recorded here rather than left in bd** because the epic's original framing was
  persuasive enough to survive a filing pass unchallenged, and the next reader who notices the
  collision will reach for the same wrong conclusion without this. Reopen only if a decision puts
  PyPI back in scope — which would also mean amending [release.md](../release.md)'s Non-goals, not
  quietly contradicting it. **Update (`lode-fhql.16`/`lode-w3wt`, 2026-08-14): superseded on the
  packaging axis only** — see the entry immediately below. The no-PyPI-now position, the brand
  staying `lode`, and the collision being inert *for publishing* all still hold exactly as stated
  above; what changed is a decision to hedge the distribution name anyway, in case that no-PyPI
  position is ever revisited.

