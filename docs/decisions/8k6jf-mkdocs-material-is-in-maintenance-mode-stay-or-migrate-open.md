---
id: 8k6jf
date: 2026-11-20
status: decided
supersedes: []
related: []
---
## mkdocs-material is in maintenance mode: stay or migrate (open, lode-3vet)

Raised 2026-11-20 while bumping the pin to 9.8.1 (`lode-1pnt`). Upstream mkdocs-material is in
maintenance mode and reaches end of life on 2027-05-05; its stated successor is Zensical. The 9.8.1
bump buys security fixes until then. **Open** (`lode-3vet`): stay on 9.8.x past the EOL date
(accepting no further fixes), or migrate the docs site to Zensical (or another generator) before
it. Whoever picks it up should first check what a successor has to carry. In `mkdocs.yml`: the
`docs/overrides` theme `custom_dir`, the `toc` slugify callable (`lode.docs_slug.github_slugify`),
the `validation:` block and the `search` plugin. Outside it: the strict build (`nox -s docs`,
`docs.yml`) and the Mermaid pre-render in `scripts/build_docs_site.py`.
  - **Update (lode-3vet, 2026-11-21, maintainer):** decided, so the "open" in this entry's heading
    and body no longer holds: migrate the docs site to Zensical before mkdocs-material's
    2027-05-05 end of life. Decision only; the migration is `lode-0lb8`'s. The inventory above is
    incomplete; `lode-0lb8` carries the full one.
  - **Update (lode-0lb8, 2026-11-21):** the migration is built. `zensical` 0.1.3 replaces
    mkdocs-material in the `dev` group and `uv.lock`; `mkdocs.yml` keeps its name (Zensical reads
    it); `nox -s docs` and `docs.yml` run `zensical build --strict`. Checked against Zensical's own
    docs and a real build: link and link-anchor validation exist and `--strict` fails on a broken
    link to a page or a broken anchor, so strict anchor validation has an equivalent and no
    maintainer decision was needed. The `toc.slugify` callable and the `docs/overrides`
    `extrahead` override work unchanged, and every heading id matches the old build. Two things
    the old strict build did that Zensical 0.1.3 does not, both measured at review and both given
    a replacement on this branch: it failed on an image whose file is missing (now checked when
    `scripts/build_docs_site.py` stages the site), and it rejected a misspelled `validation:` key
    (now a test runs a strict build against planted breakage). What was dropped: the old `nav.*`
    validation checks (all `ignore`). Still open: Zensical is `0.1.x`, so a version bump is a
    behavior change; `docs/stack.md` records the details.

