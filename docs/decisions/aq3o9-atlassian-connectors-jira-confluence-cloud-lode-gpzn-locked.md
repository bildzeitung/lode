---
id: aq3o9
date: 2026-07-17
status: decided
supersedes: []
related: []
---
- **Atlassian connectors (JIRA + Confluence Cloud, `lode-gpzn`) — locked scope + `/challenge`
  refinements, resolved (owner, 2026-07-17).** Extends the web draw-down connector so it recognizes
  Atlassian **Cloud** links and ingests them via authenticated REST APIs instead of
  trafilatura-scraping a login page. Full write-up: [externals.md](../externals.md#atlassian-connectors-jira--confluence-cloud-lode-gpzn);
  knobs: [configuration.md](../configuration.md#atlassian-connectors-jira--confluence-cloud-lode-gpzn).
  **Locked scope decisions:**
  1. **Cloud only** — Basic auth (account email + API token), JIRA REST v3, Confluence Cloud REST.
     Data Center / Server is explicitly out of scope. (Deferred, not rejected — see the entry below.)
  2. **Credential resolution: env var primary, `config.toml` fallback.** `LODE_JIRA_TOKEN` /
     `LODE_JIRA_EMAIL` / `LODE_CONFLUENCE_TOKEN` / `LODE_CONFLUENCE_EMAIL` checked first; a matching
     `config.toml` key is an optional fallback. No secret is *required* to live in `config.toml`, but
     may. Feature-flagged per product, default **off**.
  3. **`external_id` is the semantic key** (`JIRA-1234` / a Confluence page id) parsed from the pasted
     URL, not the canonical URL — so a browser permalink, an API URL, and any other id-bearing URL
     form of the same issue/page collapse to one `externals` node.
  4. **Raw `httpx`, no Atlassian SDK** — reuses the existing injectable `Fetcher` seam
     (`lode.webfetch.Fetcher`) for offline tests, exactly as the web connector does.
  5. **Flag off / no credentials ⇒ fall through to the generic web connector** (login page ⇒
     tombstone). A connector activates only when flagged on **and** a token resolves
     (`lode.config.jira_active` / `confluence_active`).
  **Refinements resolved via `/challenge` (owner, 2026-07-17):**
  - **(A) Persisted API-base seam.** Because a semantic `external_id` is no longer itself a
    fetchable URL, the inferred-or-configured API base is persisted on a new `externals.api_base`
    column at link-detection time (one schema migration); the async fetch units rebuild
    `{base}+{key}` from it. A general seam for any future non-URL-keyed connector, not
    Atlassian-specific plumbing.
  - **(C) Shared, connector-neutral fetch-outcome classifier.** The HTTP-status half of the
    fetch-outcome taxonomy is factored into one function, `lode.fetch_outcome.classify_http_status`
    (prerequisite child `lode-gpzn.13`, extracted behavior-preservingly out of `lode.webfetch`) —
    reused by the web, JIRA, and Confluence legs rather than copied per connector. The dead-letter
    hook (`lode.worker._refresh_dead_letter_hook`) is generalized off `SOURCE_TYPE_WEB` the same way.
  - **(D) Backfill mints a fresh semantic external.** A per-connector backfill pass mints a
    **fresh, never-tombstoned** semantic external on first migration and enqueues a **plain**
    refresh; the tombstone-exclusion override (`lode backfill --retry-tombstoned`) is re-run
    idempotency only — it matters solely when the *new* identity's own head snapshot already
    tombstoned on a prior backfill pass, never on the first migration itself. Full detail:
    [externals.md](../externals.md#backfill-per-connector-re-draw-down-lode-gpzn9).
  - **(E) Body representation: rendered HTML, the existing extractor.** Both connectors request
    the product's own server-rendered HTML (JIRA `expand=renderedFields`/`renderedBody`;
    Confluence `expand=body.view`) and reuse the existing `lode.webfetch._extract` (trafilatura)
    extractor, rather than writing a bespoke ADF walker or storage-format XHTML parser. Raw JSON is
    kept verbatim as `raw_payload` for anyone who later wants it.
  - **(F) Confluence routes only id-bearing URLs.** Only `/wiki/spaces/{SPACE}/pages/{id}/...`
    routes to the connector; a tiny-link (`/wiki/x/...`) or legacy `/display/{SPACE}/{Title}` form
    carries no page id and falls through to the generic web path, keeping link-detection
    synchronous and network-free. See the deferred-gap entry below for the tracked consequence.

