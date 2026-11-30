---
id: e0aj8
date: 2026-08-12
status: decided
supersedes: []
related: []
---
- **2026-08-12 — DECIDED (`lode-fhql.8`, maintainer decision): the docs site publishes a curated
  subset, and renders Mermaid at BUILD TIME.** Two constraints settled before the generator was
  chosen, because each disqualifies otherwise-reasonable generators.
  1. **Build-time pre-render, not client-side.** `docs/` Mermaid is validated by
     `scripts/validate-mermaid.sh` against `minlag/mermaid-cli` in Docker — deliberately the parser
     GitHub renders with ([CLAUDE.md](../../CLAUDE.md)). A generator that renders Mermaid *client-side
     in the visitor's browser* (the default for MkDocs-Material with `pymdownx.superfences`) has no
     build step that can fail, so a broken diagram ships as a silently-empty box and no CI gate can
     catch it. Pre-rendering to SVG through the same pinned image instead gives GitHub/site parity
     by construction and gives the publish workflow something that can go red. Note
     `validate-mermaid.sh` **validates only** — it parses each block and reports pass/fail, it emits
     no SVG — so the pre-render step is new work, not a reuse of that script.
  2. **Scope: the site is about lode, not about how lode is made.** Published — `design.md`,
     `retrieval.md`, `storage.md`, `externals.md`, `brand.md`, and `docs/how-to/`. Excluded —
     `decisions.md`, `agents-workflow.md`, `stack.md`, `conventions.md`, `release.md`,
     `test-suite-audit.md`, `onboarding.md`, `keybindings.md`, `tui.md`, `editing.md`,
     `configuration.md`. The last four are the non-obvious ones: they are *about* lode by title but
     *addressed to whoever builds it next* ("Consult this doc before adding or rebinding a key";
     layout rules for the next screen; build-time knobs). Their genuinely user-facing content —
     the keymap, the runtime settings — is delivered as **derived** pages written for a reader
     using lode (`lode-fhql.15`), never by publishing the maintainer originals. Excluding
     `decisions.md` also disposes of a problem this file creates for itself: its append-only
     correction rule (see the preamble) means a rendered site would show superseded and current
     entries as visually equal peers, with no reader affordance for which won.
  **Link consequence, measured rather than assumed (2026-08-12):** 64 outbound relative links from
  the published set point at excluded pages, against 38 that stay internal. They are not one kind —
  ~23 target `decisions.md` and ~17 target `stack.md`, and those read as maintainer citations
  ("Per-connector judgment; see `decisions.md`") that a site reader loses nothing by not resolving;
  18 target `configuration.md` and *are* substantive, and are absorbed by the derived settings page;
  the remaining 6 are one apiece. So the fix is **one rewrite rule** — links to unpublished pages
  resolve to their GitHub URLs — **not a link-rewriting architecture.** The initial estimate here
  was that this would be a serious structural problem; measuring it is what showed it was not, and
  the count is recorded so the next reader does not re-derive it. The chosen generator and its
  rationale land in [stack.md](../stack.md) when `lode-fhql.8` is built; this entry records the
  constraints that choice must satisfy.
