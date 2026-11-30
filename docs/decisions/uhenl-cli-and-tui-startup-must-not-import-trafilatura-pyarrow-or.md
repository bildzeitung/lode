---
id: uhenl
date: 2026-11-18
status: decided
supersedes: []
related: []
---
- **CLI and TUI startup must not import trafilatura, pyarrow or networkx (`lode-g2ko`,
  2026-11-18, maintainer ruling).**
  - **Context.** `lode.cli` imports `lode.repository` at module scope, which imports
    `lode.drawdown`; that chain loaded trafilatura (via `lode.webfetch`) and pyarrow (via
    `lode.externals` -> `lode.vectorstore`) before any command ran, `lode add` and
    `lode --help` included. The ticket's 2026-11-17 measurement put them at about 275 ms and
    about 51 ms. `lode.tui.app` reaches the same chain through `lode.tui.services.capture`.
    This contradicted `docs/design.md`'s "capture stays instant".
  - **Decision.** Bound it. `trafilatura` is imported inside `lode.webfetch._extract`, and
    `pyarrow` inside `VectorStore._schema` (the only user; the annotation is
    `TYPE_CHECKING`-guarded). `tests/test_import_boundary.py` pins, in a fresh subprocess, that
    importing `lode.cli` or `lode.tui.app` loads none of trafilatura, pyarrow or networkx
    (networkx is what keeps the deferred `lode.retrieval` import in the ask path worthwhile).
    `lode add` enqueues drawdown and embed jobs unchanged; only when the work runs is the
    import paid. No test runs `lode add` in a fresh interpreter; the enqueue path calls neither
    `_extract` nor `_schema`, and one manual run confirmed it (after `import lode.cli`,
    `Repository.save` on a body with a URL queued `embed`, `enrich` and `refresh` jobs with
    none of the three loaded).
  - **Measured** with `python -X importtime -c "import lode.cli"` (cumulative), on one WSL2
    machine with a warm bytecode cache. In one session, with trunk's `webfetch.py` and
    `vectorstore.py` swapped in and out for two rounds of six runs each: 522-691 ms before,
    187-228 ms after. The ticket's own figure for trunk, from a different session, was about
    520 ms. Absolute figures moved by 100 ms or more with machine load, so compare within a
    session, not across.
  - **Update (lode-9voy, 2026-11-19):** networkx no longer keeps the deferred `lode.retrieval`
    import worthwhile. `lode.retrieval` now imports networkx inside `graph_expand`, so the
    parenthetical in the Decision bullet above is stale. The callers' deferral stays for a smaller
    cost (about 10 ms); see the `lode-9voy` entry at the end of this file.
