---
id: 6mpwv
date: 2026-08-08
status: decided
supersedes: []
related: []
---
- **Docstring `:func:`/`:class:`/`:data:`/`:meth:` ref gate — scope, wrapped-ref disposition, and
  wiring (`lode-8oeu`).** `lode-2hfd`'s sweep found four dangling Sphinx-role refs (one of which had
  never named a real symbol) surviving a rename across two branches that landed in the same `/land`
  pass, plus a second, independent defect class: 31 `:func:` refs in `src/`/`tests/` LINE-WRAPPED mid-role
  (Sphinx cannot resolve a role containing a newline, and the wrap also hides the ref from the
  `grep -rn <name>` a rename normally relies on — exactly how one of the four dangling refs was
  missed). `scripts/check_docstring_refs.py` / `nox -s docstringcheck` closes this:
  1. **Scope: every symbol-naming role, but only `lode.*`-prefixed refs are resolved.** The roles
     covered are `:func:`, `:class:`, `:data:`, `:meth:`, `:attr:`, `:mod:`, `:exc:`, `:obj:` —
     deliberately wider than the four this ticket enumerated. `:mod:` alone is the largest body of
     refs in the repo and is exactly what a module *move* breaks (the same class of event that
     motivated the gate), and `:attr:` is semantically identical to the covered `:data:`; gating
     four of the eight would have left ~209 of ~1124 `lode.*` refs unchecked while reading as
     "docstring refs are checked" — a false negative, which is worse than a false positive because
     it manufactures confidence. Widening cost nothing: the resolver already handled bare-module
     paths and the repo reports zero unresolved refs under the wider set. A role naming a third-party or stdlib
     symbol (`:func:`httpx.get``) is skipped outright rather than attempted-resolve-if-importable —
     simpler, and there is no value in this gate reasoning about symbols it doesn't own. A leading
     `~` (Sphinx's "show only the last component" prefix) is stripped before the scope check, so
     `` :func:`~lode.cli._tabular_table` `` is treated identically to the unprefixed form.
  2. **Resolution walks module-attribute paths, not just literal def sites.** It imports the longest
     importable prefix as a module, then walks remaining dotted segments as attribute access — the
     repo convention that e.g. `lode.cli._short_date` names a re-exported attribute, not necessarily
     a `def` inside `cli/__init__.py` itself. A dataclass field or a pydantic model field declared
     (but with no class-level default, so `hasattr` misses it) — `Passage.char_range`,
     `Settings.jira_base_url` — is special-cased as a valid terminal match; without that, both read
     as false-positive dangling refs, which is exactly the kind of noise that gets a gate disabled
     within a week.
  3. **Wrapped refs are reported, not hard-failed, and the pre-existing wrapped sites are NOT
     mechanically unwrapped as part of this ticket.** A wrapped-but-otherwise-correct ref is not a
     correctness bug this gate needs to block a merge over — the whitespace-normalize-before-resolve
     step already makes it resolve identically to its unwrapped form, so the *reference* is not
     broken from this gate's point of view even though it will not render as a Sphinx cross-link.
     Reporting it (as a `WARNING:` line, non-fatal) keeps future renames grep-safe going forward
     without taking on a mechanical reformatting pass that touches no behavior (31 sites by
     lode-2hfd's `:func:`-only count; more under the wider role set above — the gate prints the live
     count on every run rather than pinning a number here that goes stale). If wrapped
     refs keep recurring, hard-failing on them (or unwrapping the backlog) is a small follow-up, not
     a redesign. **Known cost, filed as a follow-up:** those warnings print on every green
     `nox` run, so a genuinely new wrapped ref is indistinguishable from the backlog in that
     output — a warning that always fires trains readers to ignore the channel.

     **Update (lode-hg49, 2026-08-08)** — the "known cost" above was filed as `lode-hg49` and is now
     resolved by taking the third option that entry called a small follow-up: the **81** pre-existing
     wrapped sites (30 files) were mechanically unwrapped in one pass, and with the backlog at zero
     the gate now **hard-fails on any wrapped role**, the same as an unresolved one. Two claims above
     are therefore stale: wrapped refs are no longer merely reported, and the gate no longer prints a
     live wrapped count (there is nothing left to count, so the `OK:` line states the invariant
     instead). Chosen over the two alternatives `lode-hg49` also listed — summary-only output, and a
     hard-fail above a pinned baseline count — because unwrapping a small, one-time backlog buys a
     clean binary rule with no baseline number to maintain, whereas both alternatives keep the
     backlog *and* add ongoing bookkeeping. The unwrap was prose-only: verified by re-parsing all 30
     files and confirming the AST is unchanged once docstrings are blanked, and that the whole file
     content is byte-identical modulo whitespace, so no code, comment text, or non-docstring string
     literal moved.
  4. **Wired as a nox session (`docstringcheck`) in the DEFAULT set, hard-fail on any unresolved
     `lode.*` ref** — mirrors `linkcheck`'s placement (pure Python, no Docker/network) rather than a
     pytest test or a pre-commit hook, so it runs on every bare `nox` the same as the markdown-link
     gate it complements. It reports zero unresolved refs against trunk as of this ticket (four
     genuine dangling refs found and fixed while building it: `lode.versions.version_ids` — never a
     function, a local variable inside `purge()` — repointed at `lode.versions.purge`;
     `lode.tui.dates._parse` — a name from before the shared `lode.timestamps.parse_stamp` helper
     existed, no longer defined anywhere — repointed at `lode.tui.dates.format_adaptive_date`, the
     current call site; `lode.cli._config_knob_table` — actually lives at `lode.cli.config`, never
     re-exported to the `lode.cli` package root; and a genuine typo dropping the leading underscore
     off `lode.tui.screens._markdown_area._markdown_text_area`).
  This gate only ever reads `src/`/`tests/` Python source, so `docs/decisions.md`'s own append-only
  exemption from pointer sweeps (this file's own preamble) never interacts with it.
