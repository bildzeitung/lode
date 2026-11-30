---
id: ki47p
date: 2026-07-18
status: open
supersedes: []
related: []
---
- **Atlassian connectors — deferred, not built (three separate gaps, tracked here).**
  - **Data Center / Server support.** Locked decision 1 above scopes the connector to Atlassian
    **Cloud** only (`*.atlassian.net`-shaped hosts, Cloud REST APIs, Basic auth with an API token).
    JIRA/Confluence **Data Center or Server** (self-hosted, a different auth model — PATs or OAuth,
    not the same Basic-auth-with-API-token flow — and a different REST base path) is out of scope
    entirely; a Data Center link falls through to the generic web connector today, same as any other
    non-Cloud host. Revisit if self-hosted Atlassian becomes a real target.
  - **OS-keyring secret storage.** Credentials resolve env-var-primary with an optional
    `config.toml` fallback ([externals.md](../externals.md#atlassian-connectors-jira--confluence-cloud-lode-gpzn),
    `src/lode/config.py::_resolve_atlassian_credentials`) — a `config.toml`-stored token sits in
    **plaintext** on disk, the same as every other runtime knob. There is no integration with an
    OS-level credential store (macOS Keychain, the Secret Service API / GNOME Keyring, Windows
    Credential Manager, …). This is a deliberate simplest-thing-that-works choice, not an oversight:
    it mirrors every other secret-shaped knob this codebase already has (e.g. `jira_token`/
    `confluence_token`'s `secret=True` only controls display, not storage) and a cross-platform
    keyring dependency is real added surface for a single-user, single-machine tool. Revisit if
    multi-user/shared-machine use, or a real credential-leak concern, makes plaintext-on-disk
    storage genuinely insufficient.
  - **The id-less-Confluence gap is a known, tracked scope boundary, not a bug.** Refinement F above
    means a Confluence tiny-link (`/wiki/x/AbCdE`) or legacy display URL
    (`/display/{SPACE}/{Title}`) never routes to the structured connector — resolving either to a
    page id would need a synchronous API round-trip that link-detection must not make. Both forms
    silently fall through to the generic web path (login page ⇒ tombstone) on an otherwise-active,
    correctly-flagged-and-credentialed Confluence connector — the *same* outcome as if Confluence
    were flagged off entirely, which is exactly what makes this worth tracking explicitly rather
    than leaving implicit: a user pasting a tiny-link gets no signal that a structured connector
    exists and simply isn't reachable from that URL shape. No resolution mechanism is planned (an
    async two-step "detect as unresolved, defer id resolution to the refresh job" redesign would
    close it, at real complexity cost) unless this proves to matter in practice — revisit if
    tiny-links/legacy URLs turn out to be a common paste shape for real Confluence usage.

