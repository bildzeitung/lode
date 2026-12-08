r"""URL detection, explicit edges, and the one-hop web draw-down trigger (lode-w0h.3).

The trigger that turns note capture into connector activity (E12 web draw-down
connector). Two halves, both wired atomically into the note-save path
(:meth:`lode.repository.Repository.save`) so a crash between them never leaves
a saved note with an orphaned URL:

- **Synchronous (this module, called from ``save``):** scan the just-saved
  body for pasted URLs, canonicalize each to a stable ``external_id``, create
  a ``source='user'`` edge ``note_id -> external_id`` (docs/externals.md
  "Edges: explicit vs inferred" — explicit, never a gated suggestion), and
  enqueue exactly one ``refresh`` job per newly-linked external. No network
  I/O happens here — the enqueue is a plain INSERT on the caller's
  transaction, same shape as :func:`lode.jobs.enqueue_derive_jobs`'s own
  embed/enrich enqueue. **Fetching the page is never inline with the save.**
- **Asynchronous (the ``refresh`` job handler, run later by the worker):**
  :func:`refresh_external` does the actual network fetch
  (:func:`lode.webfetch.fetch_and_extract`) and write
  (:func:`lode.externals.ingest_fetch_result`) — this is where the queued
  draw-down actually happens.

## Shared job type (decision, bd lode-w0h.3, debate round 3, 2026-07-08)

The draw-down job **reuses the ``refresh`` enum value already reserved** on
``jobs.type`` (``schema.sql``: ``CHECK (type IN ('embed', 'enrich',
'refresh'))``) — no schema migration. This module is what *introduces the
handler* for it (:func:`refresh_external`, registered in
:mod:`lode.worker` as ``"refresh"``): the paste-triggered initial draw-down is
just the *first* refresh of a source, riding the exact same
attempts/backoff/dead-letter machinery (``failed`` -> ``pending`` retry, ->
``dead`` at ``settings.retry_max_attempts``, PINNED lode-i05.6) that any later
re-fetch would. ``lode-w0h.6`` (refresh policy: TTL / on-access revalidation)
reuses :func:`refresh_external` unchanged and adds only staleness detection +
scheduling — not a second fetch path.

## URL canonicalization (decision, bd lode-w0h.3, debate round 3, 2026-07-08)

A web ``external_id`` **is** its canonical URL string (not a hash — see
docs/externals.md "External identity": "normalized URL" is one of the
`external_id` shapes) — so this canonicalization *is* the dedup correctness
the ticket's acceptance ("same URL in two notes = one external node") depends
on, and the exact same join key ``lode-w0h.6``'s refresh policy will use to
find "the same source" across refetches. :func:`canonicalize_url` applies, in
order:

1. Lowercase the scheme and host (``urlsplit().hostname`` already lowercases;
   the path/query are left as-cased — servers may treat those
   case-sensitively).
2. **Drop userinfo** (``user[:pass]@``) **entirely** (lode-0as, 2026-07-09,
   PRIVACY fix). Credentials in a pasted URL are transport secrets, not
   source identity — the same reasoning that strips ``utm_*`` below, applied
   to the strongest instance of that class. ``external_id`` is a durable
   identifier that propagates into ``edges.to_id``, the retrieval candidate
   set, and any UI that prints a source URL, and it is *not* covered by hard
   delete (docs/externals.md "Hard delete" scrubs ``versions.body``, not an
   identifier already copied into edges/indexes) — so a credential must never
   enter it in the first place. ``https://user:pass@host/p``,
   ``https://user@host/p``, and ``https://host/p`` all canonicalize
   identically.
3. Strip the port when it equals the scheme's default (``:80`` for ``http``,
   ``:443`` for ``https``).
4. Drop the fragment (``#...``) entirely — never part of server-side
   identity.
5. Strip query params matching the tracking blocklist
   (``settings.url_tracking_param_blocklist``, docs/configuration.md;
   default ``utm_*``, ``fbclid``, ``gclid``).
6. Sort the remaining ``(key, value)`` query pairs.
7. Normalize the trailing slash: an empty or bare ``/`` path becomes ``/``;
   any other path loses a trailing ``/`` (so ``/foo`` and ``/foo/`` collapse
   to one canonical form).

Path percent-encoding (``%7E`` vs ``~``) and IDN hosts (unicode vs punycode)
are **deliberately left unnormalized** — a decision, not an oversight; see
docs/externals.md "URL canonicalization" for why these two are out of scope
here (they are a dedup-correctness gap, not a privacy one, and normalizing
them safely needs care this ticket didn't need to take on).

## The redirect wrinkle (decision, bd lode-w0h.3, debate round 3, 2026-07-08)

A note's edge is created against the *pasted* URL's canonical form **before**
any fetch runs (fetching is the async job this same save enqueues). If that
fetch follows a 3xx chain to a different final URL
(:attr:`lode.webfetch.FetchResult.final_url`), the snapshot is ingested under
the *final* URL's canonical ``external_id`` instead of the pasted one, and
:func:`refresh_external` re-points every ``source='user'`` edge that was
asserted against the pasted-canonical id onto the final-canonical id — so the
note's edge always resolves to the external node that actually holds content,
and a persistently-redirecting URL still dedups onto one node rather than
minting a dangling ``externals`` row for the pre-redirect id.

## One-hop enforcement

Only :func:`detect_and_enqueue_drawdown` ever calls :func:`extract_urls` — it
runs once, from the note-save path, over the *note's own* body.
:func:`refresh_external` never calls it over a fetched snapshot's body, so the
fetched page's own outbound links are never scanned or drawn down
(docs/externals.md "Draw-down rules": "recursion = unbounded web crawler, not
a notes app"). This is structural, not a counter to check against a limit.

## Atlassian link detection + source_type routing (lode-gpzn.2)

Before a pasted URL falls through to the generic web path above,
:func:`detect_and_enqueue_drawdown` checks it against the JIRA/Confluence
Cloud shapes below — synchronously, no network I/O (owner decision F,
``/challenge`` 2026-07-17), so this step never blocks the note-save
transaction on an auth round-trip:

- **Host match:** the pasted URL's host is checked against
  ``settings.jira_base_url``/``confluence_base_url`` when configured, else
  inferred from the ``*.atlassian.net`` Cloud shape — but only when the
  product is *active* (:func:`lode.config.jira_active` /
  :func:`~lode.config.confluence_active`: flagged on AND credentials
  resolve). Flag-off or unresolved credentials means no Atlassian match is
  ever attempted, so the URL falls straight through to the unchanged web
  path (locked decision 5, bd lode-gpzn epic).
- **JIRA:** only the canonical ``/browse/{KEY}`` permalink shape carries an
  issue key; anything else on a matched JIRA host (dashboards, boards, ...)
  has no semantic id to route on and falls through to the web path too.
- **Confluence:** only an id-bearing URL (``/wiki/spaces/SPACE/pages/{id}/
  ...``) routes — a tiny-link (``/wiki/x/AbCdE``) or legacy
  (``/display/SPACE/Title``) form carries no page-id in the URL itself, and
  resolving one would need an API round-trip this synchronous step must not
  make (owner decision F). Both fall through to today's generic web path
  (login page => tombstone), exactly like flag-off.

A match yields ``(source_type, external_id, api_base)`` — ``external_id`` is
now the **semantic** key (the issue key / page id), not a URL, so it is no
longer directly fetchable the way a web ``external_id`` is. The inferred-or-
configured ``api_base`` is therefore **persisted synchronously on the
``externals`` row at detection** (owner decision A) — a new ``api_base``
column (``src/lode/schema.sql``) — so the async ``refresh`` job (still the
one shared job type, no new ``jobs.type`` value) can rebuild
``{api_base}+{external_id}`` without ever having seen the original URL. Two
different URL forms of the same issue/page (e.g. reached via a configured
base vs the inferred ``*.atlassian.net`` host) parse to the same semantic
key, so they dedup to one ``externals`` row exactly like two equivalent web
URLs dedup via :func:`canonicalize_url`.

:func:`refresh_external` is the dispatcher this persisted ``source_type``
drives (see its own docstring below) — a real refactor of what used to be a
single web-only handler, not free reuse (owner decision B, bd lode-gpzn.2
notes).

## Bare JIRA issue keys (lode-2o45)

A bare key in prose (``see PROJ-42 for context``, no ``https://``) also
routes to the JIRA connector — but ONLY for an explicit, configured project
prefix (``settings.jira_projects``, default ``[]``), never a generic
``[A-Z]+-\d+`` scan (owner decision, 2026-09-08: false-positives on UTF-8,
SHA-256, COVID-19, ISO-8601, ...). Gated on ALL of: :func:`~lode.config.jira_active`,
``settings.jira_projects`` non-empty, and ``settings.jira_base_url`` set — a
bare key has no host to infer an API base from, so ``jira_base_url`` is
mandatory here even though it's optional for the URL path above. Any gate
false means the key is inert text: no generic-web fallback (no URL to
scrape), so silence is the correct degradation (surfaced instead via ``lode
verify --jira`` / ``lode status``'s "Action needed" line, never a per-save
warning or a crash). See :func:`_bare_jira_scan_active`.

Matched case-SENSITIVELY, whole-key (word-boundary both sides, so
``PROJ-123`` inside ``XPROJ-123`` or ``PROJ-123a`` never matches) — see
:func:`iter_bare_jira_key_spans`. Persisted with the key exactly as matched
(case preserved), the same way ``_JIRA_ISSUE_RE`` does for URLs, so a bare
``PROJ-42`` and a pasted ``/browse/PROJ-42`` dedup onto the same
``externals`` row. Detection stays synchronous and network-free, same as
the URL path. A bare key inside a pasted URL's own span is not
double-detected — a bare-key match whose span overlaps any
:func:`iter_url_spans` span is skipped, since the URL already routes
through :func:`_classify_atlassian`. Gate, allow-listed match and that
exclusion together are :func:`iter_bare_jira_keys`, the single detector the
save path and the JIRA backfill (:mod:`lode.jira_backfill`) both call.
"""

from __future__ import annotations

import logging
import re
import sqlite3
from collections.abc import Callable, Iterator, Sequence
from urllib.parse import SplitResult, parse_qsl, urlencode, urlsplit, urlunsplit

from lode import jobs
from lode.config import (
    Settings,
    confluence_active,
    default_settings_for_missing_arg,
    jira_active,
)
from lode.confluence import fetch_confluence_page
from lode.externals import _external_head, _insert_external, ingest_fetch_result
from lode.jira_fetch import fetch_jira_issue
from lode.webfetch import Fetcher, FetchResult, fetch_and_extract

log = logging.getLogger(__name__)

#: ``externals.source_type`` for every web-draw-down node (matches the value
#: already used in lode-w0h.2's own tests).
SOURCE_TYPE_WEB = "web"

#: ``externals.source_type`` for a JIRA Cloud issue. The fetch unit that
#: calls the JIRA REST API is :func:`~lode.jira_fetch.fetch_jira_issue`.
SOURCE_TYPE_JIRA = "jira"

#: ``externals.source_type`` for a Confluence Cloud page. The fetch unit
#: that calls the Confluence REST API is
#: :func:`~lode.confluence.fetch_confluence_page`.
SOURCE_TYPE_CONFLUENCE = "confluence"

#: JIRA Cloud's canonical issue permalink shape ("copy link" on an issue):
#: ``/browse/{PROJECT}-{NUMBER}``. Any other path on a matched JIRA host (a
#: board, a dashboard, a search) carries no semantic id and is left to the
#: web path.
_JIRA_ISSUE_RE = re.compile(r"^/browse/([A-Za-z][A-Za-z0-9]*-\d+)/?$")

#: Confluence Cloud's id-bearing page URL shape:
#: ``/wiki/spaces/{SPACE}/pages/{id}/{title-slug}``. Deliberately does NOT
#: match a tiny-link (``/wiki/x/AbCdE``) or a legacy display URL
#: (``/display/{SPACE}/{Title}``) — neither carries a page-id in the URL
#: itself (owner decision F); both fall through to the web path.
_CONFLUENCE_PAGE_RE = re.compile(r"^/wiki/spaces/[^/]+/pages/(\d+)(?:/.*)?$")


def _host_matches(hostname: str, configured_base: str) -> bool:
    """True if ``hostname`` (already lowercased) is this product's Cloud host.

    Matches the configured base URL's host when one is set
    (``settings.jira_base_url`` / ``confluence_base_url``); otherwise infers
    the Cloud shape (``*.atlassian.net``) — the same "configured override,
    else infer" rule :func:`lode.config.Settings.jira_base_url` documents.
    """
    if configured_base:
        return hostname == (urlsplit(configured_base).hostname or "").lower()
    return hostname.endswith(".atlassian.net")


def _resolve_api_base(parts: SplitResult, configured_base: str) -> str:
    """The API base to persist on the ``externals`` row for a matched URL.

    The configured override (trailing slash stripped, for clean
    ``{api_base}+{external_id}`` concatenation by the gpzn.3/gpzn.4 fetch
    units) when one is set; otherwise the pasted URL's own scheme+host —
    the inferred Cloud base.
    """
    if configured_base:
        return configured_base.rstrip("/")
    return f"{parts.scheme.lower()}://{(parts.hostname or '').lower()}"


def _classify_atlassian(url: str, settings: Settings) -> tuple[str, str, str] | None:
    """Classify ``url`` as a routable JIRA/Confluence Cloud link, or ``None``.

    Returns ``(source_type, external_id, api_base)`` on a match — see the
    module docstring's "Atlassian link detection" section for the exact
    rules. ``None`` means: not a matched, active, id-bearing Atlassian link,
    so the caller falls through to the unchanged web path (flag-off,
    unresolved credentials, a non-Atlassian host, or an Atlassian host with
    no parseable semantic id all land here).
    """
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https"):
        return None
    hostname = (parts.hostname or "").lower()
    if not hostname:
        return None

    if jira_active(settings) and _host_matches(hostname, settings.jira_base_url):
        match = _JIRA_ISSUE_RE.match(parts.path)
        if match:
            return (
                SOURCE_TYPE_JIRA,
                match.group(1),
                _resolve_api_base(parts, settings.jira_base_url),
            )

    if confluence_active(settings) and _host_matches(
        hostname, settings.confluence_base_url
    ):
        match = _CONFLUENCE_PAGE_RE.match(parts.path)
        if match:
            return (
                SOURCE_TYPE_CONFLUENCE,
                match.group(1),
                _resolve_api_base(parts, settings.confluence_base_url),
            )

    return None


def _bare_jira_scan_active(settings: Settings) -> bool:
    """True iff a bare-JIRA-key scan should run at all (lode-2o45).

    ALL of: :func:`~lode.config.jira_active` (flag on + credentials
    resolve), ``settings.jira_projects`` non-empty, and
    ``settings.jira_base_url`` set — see the module docstring's "Bare JIRA
    issue keys" section. ``jira_base_url`` is mandatory here (unlike the URL
    path, where it's an optional override) — a bare key carries no host of
    its own to infer an API base from.
    """
    return bool(
        jira_active(settings) and settings.jira_projects and settings.jira_base_url
    )


def bare_jira_misconfigured(settings: Settings) -> bool:
    """True iff the bare-key scan is *configured* but inert for want of a base URL.

    The negative reading of :func:`_bare_jira_scan_active`'s third conjunct,
    expressed here rather than retyped at its call site, so both readings of
    the gate move together. This is the one bare-key state worth telling the
    user about (``lode verify --jira`` / ``lode status``'s "Action needed"
    line) — connector active and ``jira_projects`` set, but no
    ``jira_base_url`` to rebuild an API base from, so every bare key is
    silently inert. Not an error: see the module docstring's "Bare JIRA
    issue keys" section for why this degrades quietly rather than crashing.
    """
    return bool(
        jira_active(settings) and settings.jira_projects and not settings.jira_base_url
    )


def _bare_jira_key_pattern(projects: Sequence[str]) -> re.Pattern[str]:
    """Compile the case-sensitive, whole-key bare-JIRA-key pattern for *projects*.

    Word-boundary anchored on both sides with an explicit character class
    (not ``\\b``, which treats ``-`` as a non-word char and so would match
    the ``PROJ-123`` tail of ``FOO-PROJ-123``) — no
    ``re.IGNORECASE`` flag, matching the owner's case-sensitive decision
    (module docstring).
    """
    alternation = "|".join(re.escape(project) for project in projects)
    return re.compile(rf"(?<![A-Za-z0-9-])(?:{alternation})-\d+(?![A-Za-z0-9-])")


def iter_bare_jira_key_spans(
    text: str, projects: Sequence[str]
) -> Iterator[tuple[int, int, str]]:
    """Yield ``(start, end, key)`` for every bare, allow-listed JIRA key in *text*.

    Pure pattern match, no settings/activation gating of its own — the
    caller (:func:`detect_and_enqueue_drawdown`, the bare-key backfill scan,
    :func:`_classify_bare_jira_key`) is responsible for calling
    :func:`_bare_jira_scan_active` first. Yields nothing at all when
    *projects* is empty, so a caller may call this unconditionally once it
    already knows the scan is active.
    """
    if not projects:
        return
    for match in _bare_jira_key_pattern(projects).finditer(text):
        yield match.start(), match.end(), match.group(0)


def _classify_bare_jira_key(
    key: str, settings: Settings
) -> tuple[str, str, str] | None:
    """Classify *key* as a bare, allow-listed JIRA key, or ``None``.

    The bare-key counterpart to :func:`_classify_atlassian` (which only ever
    parses a URL): given a candidate string that is *not* a URL, decide
    whether it is itself a routable bare JIRA key. Returns
    ``(SOURCE_TYPE_JIRA, key, api_base)`` — the same triple shape
    :func:`_classify_atlassian` returns — iff :func:`_bare_jira_scan_active`
    and *key* is, in its entirety, one allow-listed bare-key match (not just
    a substring of it). Used by the JIRA backfill (lode-2o45) to reclassify
    an already-linked edge whose ``quoted_text`` is a bare key rather than a
    URL.
    """
    if not _bare_jira_scan_active(settings):
        return None
    if not _bare_jira_key_pattern(settings.jira_projects).fullmatch(key):
        return None
    return (SOURCE_TYPE_JIRA, key, settings.jira_base_url.rstrip("/"))


#: One http(s) URL run: no whitespace, angle brackets, or quotes (the
#: characters most likely to be prose delimiters around a pasted URL, not
#: legal in an unencoded URL anyway).
_URL_RE = re.compile(r"https?://[^\s<>\"']+")

#: Trailing characters commonly adjacent to a pasted URL in prose (sentence-
#: ending punctuation, closing brackets/quotes) that are not part of the URL
#: itself. A trailing ``)`` gets special handling (see :func:`extract_urls`)
#: since a legitimate URL path segment can itself contain balanced parens
#: (e.g. a Wikipedia "Foo_(bar)" page).
_TRAILING_STRIP = ".,;:!?)]}”’»"

#: The scheme's implicit port — stripped by :func:`canonicalize_url` when the
#: URL spells it out explicitly (``http://host:80/`` == ``http://host/``).
_DEFAULT_PORTS = {"http": 80, "https": 443}


# ---------------------------------------------------------------------------
# URL extraction
# ---------------------------------------------------------------------------


def iter_url_spans(text: str) -> Iterator[tuple[int, int, str]]:
    """Yield ``(start, end, url)`` for every http(s) URL run in *text*, in order.

    The span-yielding half of :func:`extract_urls`, split out (lode-ev5j.3) so
    the trailing-punctuation rule below has exactly one home. Two callers need
    it in two different shapes: :func:`extract_urls` wants a deduped list of
    URLs to open external edges from, while
    :func:`lode.tui.screens._link_open.extract_link_at_cursor` needs the
    *spans* too, to test whether the TUI cursor's column falls inside one.
    Both must agree on where a URL ends — otherwise Ctrl+N opens a different
    URL than the one lode recorded as an external edge for the same note body.

    Matches ``https?://`` runs of non-whitespace/angle-bracket/quote
    characters, then trims trailing prose punctuation that is not part of the
    URL (the period in "see https://example.com." or the wrapping parens in
    "(https://example.com)"). A deliberately narrow heuristic for a
    personal-notes paste, not a general-purpose URL extractor.

    A trailing ``)`` is kept when the matched URL's own open-paren count is
    ``>=`` its close-paren count — i.e. the parens are balanced or the URL
    legitimately contains more opens than closes within its own text (e.g.
    ``.../wiki/Foo_(bar)``) — and stripped otherwise (an extra, unmatched
    closing paren wrapping the URL from surrounding prose).

    The yielded *end* is the end of the **trimmed** URL, not of the raw
    match, so a cursor sitting on the stripped sentence period is correctly
    outside the span.
    """
    for match in _URL_RE.finditer(text):
        url = match.group(0)
        while url and url[-1] in _TRAILING_STRIP:
            if url[-1] == ")" and url.count("(") >= url.count(")"):
                break
            url = url[:-1]
        if url:
            yield match.start(), match.start() + len(url), url


#: ``edges.reason`` for a link opened from a bare JIRA key rather than a
#: pasted URL. One literal, shared by the save path and the backfill, so the
#: two can never write different reasons for the same logical link.
BARE_JIRA_KEY_REASON = "bare JIRA key"


def iter_bare_jira_keys(text: str, settings: Settings) -> Iterator[str]:
    """Yield every bare, allow-listed JIRA key in *text* not already inside a URL.

    The whole bare-key detection rule in one place — activation gate
    (:func:`_bare_jira_scan_active`), allow-listed whole-key match
    (:func:`iter_bare_jira_key_spans`), and the URL-span exclusion that keeps
    a key inside a pasted ``/browse/`` link from being detected twice (the
    URL already routes through :func:`_classify_atlassian`). Yields nothing
    at all when the scan is inactive.

    Both the save path (:func:`detect_and_enqueue_drawdown`) and the backfill
    (:func:`lode.jira_backfill._bare_jira_key_backfill`) drive off this one
    generator: the "same detector on both sides" property the docs promise is
    a shared call, not two copies kept in step by hand.
    """
    if not _bare_jira_scan_active(settings):
        return
    url_spans = [(start, end) for start, end, _ in iter_url_spans(text)]
    for key_start, key_end, key in iter_bare_jira_key_spans(
        text, settings.jira_projects
    ):
        if any(
            key_start < url_end and key_end > url_start
            for url_start, url_end in url_spans
        ):
            continue
        yield key


def extract_urls(body: str) -> list[str]:
    """Extract distinct http(s) URLs from ``body``, in first-seen order.

    Trimming and match rules live in :func:`iter_url_spans`; this is the
    dedupe-and-drop-spans wrapper over it.

    Deduped on the *literal* matched string; two different-looking URLs that
    canonicalize to the same ``external_id`` are deduped later, by
    :func:`detect_and_enqueue_drawdown`'s edge-existence check, not here.
    """
    seen: set[str] = set()
    urls: list[str] = []
    for _start, _end, url in iter_url_spans(body):
        if url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


# ---------------------------------------------------------------------------
# Canonicalization
# ---------------------------------------------------------------------------


def _is_tracking_param(name: str, settings: Settings) -> bool:
    """Match ``name`` against ``settings.url_tracking_param_blocklist``.

    A blocklist entry ending in ``*`` is a case-insensitive prefix match
    (``"utm_*"`` matches ``utm_source``, ``utm_medium``, ...); any other
    entry must match ``name`` exactly (case-insensitive).
    """
    lname = name.lower()
    for pattern in settings.url_tracking_param_blocklist:
        if pattern.endswith("*"):
            if lname.startswith(pattern[:-1].lower()):
                return True
        elif lname == pattern.lower():
            return True
    return False


def canonicalize_url(url: str, settings: Settings | None = None) -> str:
    """Canonicalize ``url`` into its stable ``external_id`` form.

    See the module docstring's "URL canonicalization" section for the exact,
    pinned rule set (lowercase scheme+host, strip default port, drop
    fragment, strip tracking params, sort remaining query params, normalize
    trailing slash). Raises ``ValueError`` if ``url`` cannot be parsed (e.g.
    an unparseable port) — callers on the note-save path
    (:func:`detect_and_enqueue_drawdown`) catch this per-URL so one malformed
    pasted URL cannot fail the whole save.
    """
    settings = settings or Settings()
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    # Userinfo (``user[:pass]@``) is dropped entirely, never carried into
    # netloc — see the module docstring's "URL canonicalization" §2
    # (lode-0as): credentials are transport secrets, not source identity,
    # and must never enter external_id.
    netloc = (parts.hostname or "").lower()
    # ``urlsplit().hostname`` strips the brackets from an IPv6 literal host
    # (``[::1]`` -> ``::1``) -- re-add them before appending a port, or the
    # rebuilt netloc (``::1:8080``) is ambiguous/unparseable (the host's own
    # colons get read as the port delimiter). A bracketed host is the only
    # one containing ``:`` at this point (userinfo and port are already
    # stripped out of ``hostname``), so this check is unambiguous (lode-lt1).
    if ":" in netloc:
        netloc = f"[{netloc}]"
    if parts.port is not None and parts.port != _DEFAULT_PORTS.get(scheme):
        netloc = f"{netloc}:{parts.port}"

    path = parts.path
    if path in ("", "/"):
        path = "/"
    elif path.endswith("/"):
        path = path.rstrip("/") or "/"

    query_pairs = sorted(
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not _is_tracking_param(key, settings)
    )
    query = urlencode(query_pairs)

    return urlunsplit((scheme, netloc, path, query, ""))


# ---------------------------------------------------------------------------
# Note-save trigger: explicit edge + refresh enqueue (synchronous, no network)
# ---------------------------------------------------------------------------


def _link_and_enqueue(
    conn: sqlite3.Connection,
    note_id: str,
    version_id: str,
    settings: Settings,
    external_ids: list[str],
    *,
    source_type: str | None,
    external_id: str,
    api_base: str | None,
    quoted_text: str,
    reason: str,
) -> None:
    """Create the explicit edge + enqueue refresh for one detected link, if new.

    Shared by :func:`detect_and_enqueue_drawdown`'s URL loop and its
    bare-JIRA-key loop (lode-2o45) — identical dedup-by-external_id-within-
    this-call, dedup-by-existing-edge, externals-insert, and edge-insert +
    enqueue shape; only *quoted_text* and *reason* differ per caller.
    """
    if external_id in external_ids:
        return
    external_ids.append(external_id)

    exists = conn.execute(
        "SELECT 1 FROM edges WHERE from_id = ? AND to_id = ? AND source = 'user' LIMIT 1",
        (note_id, external_id),
    ).fetchone()
    if exists:
        return

    if source_type is not None:
        # Owner decision A: persist source_type + api_base on the
        # externals row NOW, synchronously — the async refresh handler
        # can no longer derive them from external_id alone once
        # external_id is a semantic key rather than a URL. The shared
        # first-write-wins insert (idempotent for a second note linking
        # the same already-known external, and the one place no_egress is
        # seeded) lives in lode.externals._insert_external — see there.
        _insert_external(conn, external_id, source_type, settings, api_base=api_base)

    conn.execute(
        "INSERT INTO edges "
        "(from_id, to_id, source, reason, confidence, source_version, "
        "quoted_text, status) "
        "VALUES (?, ?, 'user', ?, 1.0, ?, ?, 'fresh')",
        (note_id, external_id, reason, version_id, quoted_text),
    )
    jobs.enqueue_derive_jobs(conn, external_id, types=("refresh",))
    log.debug("drawdown: linked %s -> %s, enqueued refresh", note_id, external_id)


def detect_and_enqueue_drawdown(
    conn: sqlite3.Connection,
    note_id: str,
    version_id: str,
    body: str,
    *,
    settings: Settings | None = None,
) -> list[str]:
    """Create explicit edges + enqueue draw-down for every URL pasted in ``body``.

    Called from :meth:`lode.repository.Repository.save`, inside the same
    ``with conn:`` transaction as the version write (no network I/O here —
    just the edge INSERT and the job enqueue, both plain rows on the
    caller's connection). For each URL :func:`extract_urls` finds:

    1. Classify it (:func:`_classify_atlassian`). A matched, active
       JIRA/Confluence Cloud link yields its semantic ``external_id`` (an
       issue key / page id) and persists its ``source_type`` + ``api_base``
       on the ``externals`` row synchronously (owner decision A, lode-
       gpzn.2 — see the module docstring's "Atlassian link detection"
       section). Anything else — including a matched host with no
       parseable id, or Atlassian routing flagged off/unresolved — falls
       through to the unchanged web path: canonicalize it to an
       ``external_id`` (:func:`canonicalize_url`); a URL that fails to
       canonicalize is logged and skipped rather than failing the whole
       save.
    2. If a ``source='user'`` edge ``note_id -> external_id`` already exists
       (this note previously linked the same canonical URL/semantic key —
       including via a *different*-looking but equivalent raw URL string),
       skip both the edge insert and the enqueue: this note is already
       linked to that external, and the "same URL in two notes = one node,
       two edges" acceptance is about distinct *notes*, not repeated saves
       of the same note. A different note linking the same canonical
       URL/semantic key still gets its own edge (and, if the prior
       draw-down already finished, its own fresh ``refresh`` job — a plain
       refetch, free if unchanged per docs/externals.md "Snapshot churn").
    3. Otherwise, insert the edge (``source='user'``, high confidence,
       ``quoted_text`` = the literal pasted URL for provenance — never
       re-anchored, since ``source='user'`` edges are irreplaceable per
       :mod:`lode.staleness`) and enqueue exactly one ``refresh`` job keyed
       on ``external_id`` (idempotent-by-key via ``idx_jobs_live``: a second
       paste of the same still-live URL, before the first refresh drains,
       enqueues nothing new).

    After the URL loop, a **second** pass (lode-2o45) scans ``body`` for a
    bare JIRA issue key (e.g. ``PROJ-42``, no URL) — gated on
    :func:`_bare_jira_scan_active` — skipping any match whose span overlaps
    a URL span already handled above (so a key inside a pasted URL is never
    double-detected). Each new match links + enqueues exactly like a URL
    match, with ``quoted_text`` = the literal bare key. See the module
    docstring's "Bare JIRA issue keys" section for the full gating rule.

    Returns the ``external_id`` for every URL or bare key detected in
    ``body`` (deduped within this call), whether or not it was newly linked
    — mostly useful for tests/logging, not required by any caller today.
    """
    settings = settings or default_settings_for_missing_arg(
        "drawdown.detect_and_enqueue_drawdown"
    )
    external_ids: list[str] = []
    for url in extract_urls(body):
        atlassian = _classify_atlassian(url, settings)
        if atlassian is not None:
            source_type, external_id, api_base = atlassian
        else:
            try:
                external_id = canonicalize_url(url, settings)
            except ValueError:
                log.warning(
                    "drawdown: could not canonicalize pasted URL %r — skipped", url
                )
                continue
            source_type = None
            api_base = None

        _link_and_enqueue(
            conn,
            note_id,
            version_id,
            settings,
            external_ids,
            source_type=source_type,
            external_id=external_id,
            api_base=api_base,
            quoted_text=url,
            reason="pasted URL",
        )

    for key in iter_bare_jira_keys(body, settings):
        _link_and_enqueue(
            conn,
            note_id,
            version_id,
            settings,
            external_ids,
            source_type=SOURCE_TYPE_JIRA,
            external_id=key,
            api_base=settings.jira_base_url.rstrip("/"),
            quoted_text=key,
            reason=BARE_JIRA_KEY_REASON,
        )

    return external_ids


# ---------------------------------------------------------------------------
# Refresh job handler: fetch + ingest (async, the actual network I/O)
# ---------------------------------------------------------------------------


def _repoint_edges(
    conn: sqlite3.Connection, old_external_id: str, new_external_id: str
) -> int:
    """Re-point every ``source='user'`` edge from ``old_external_id`` to ``new_external_id``.

    The redirect-wrinkle fix (see module docstring): only ``source='user'``
    edges are touched — the only edges this module itself creates — never
    ``source='ai'`` rows. Returns the count re-pointed (0 in the common,
    no-redirect case). Idempotent: re-running after the first successful
    re-point finds no rows left at ``old_external_id`` and is a no-op.
    """
    with conn:
        cur = conn.execute(
            "UPDATE edges SET to_id = ? WHERE to_id = ? AND source = 'user'",
            (new_external_id, old_external_id),
        )
    return cur.rowcount


def _move_ask_provenance(
    conn: sqlite3.Connection,
    old_external_id: str,
    new_external_id: str,
    *,
    new_row_is_first_snapshot: bool,
) -> None:
    """Move ``discovered_via='ask'`` from a redirected-away row to the final row.

    An Ask-time external has no edges, so :func:`_repoint_edges` leaves it
    behind; its ``'ask'`` stamp is what keeps it in
    ``lode.curation.LINKED_EXTERNAL_SQL``, so left on the stale pre-redirect
    row the refresh sweep would re-fetch that URL on every poll tick. The old
    row always loses the stamp. The final row gains it only when this refresh
    produced its first-ever snapshot -- the same first-write guard as
    ``lode.tools._ingest_or_raise`` -- because ``NULL`` on a row that already
    had a head is its true draw-down origin, and stamping it ``'ask'`` would
    also keep it linked after the user deletes its note link. Not
    retry-idempotent: a retry after the ingest committed sees the final row's
    new head and drops the stamp instead of moving it -- the re-fetch loop
    still ends, the row just counts as unlinked.
    """
    with conn:
        cur = conn.execute(
            "UPDATE externals SET discovered_via = NULL "
            "WHERE external_id = ? AND discovered_via = 'ask'",
            (old_external_id,),
        )
        if cur.rowcount and new_row_is_first_snapshot:
            conn.execute(
                "UPDATE externals SET discovered_via = 'ask' "
                "WHERE external_id = ? AND discovered_via IS NULL",
                (new_external_id,),
            )


def _refresh_web(
    conn: sqlite3.Connection,
    target_external_id: str,
    settings: Settings,
    *,
    fetcher: Fetcher | None = None,
) -> str | None:
    """Fetch + ingest a web ``target_external_id`` — the ``SOURCE_TYPE_WEB`` leg.

    ``target_external_id`` is itself a canonical, directly-fetchable URL (an
    ``external_id`` for a web source *is* its canonical form — see module
    docstring). This is the one fetch->ingest path both the paste-triggered
    initial draw-down and ``lode-w0h.6``'s later refresh policy ride:

    1. :func:`lode.webfetch.fetch_and_extract` the URL. A
       :class:`~lode.webfetch.TransientFetchError` is **not** caught here —
       it propagates to the caller (:mod:`lode.worker`'s ``run_one``, which
       already treats any raised exception with the same
       attempts/backoff/dead-letter accounting), so a transient failure
       rides the existing retry machinery with no special-casing needed.
    2. Canonicalize :attr:`~lode.webfetch.FetchResult.final_url` — usually
       identical to ``target_external_id``, but different after a followed
       3xx redirect (the "redirect wrinkle", module docstring).
    3. :func:`lode.externals.ingest_fetch_result` under the *final*
       canonical id (never the pre-redirect one), then re-point any
       ``source='user'`` edges still pointing at the pre-redirect id
       (:func:`_repoint_edges`) and move an Ask-time ``discovered_via='ask'``
       stamp to the final row (:func:`_move_ask_provenance`) — both no-ops
       when there was no redirect.

    ``fetcher`` is the same injectable seam :mod:`lode.webfetch` already
    defines (production omits it; :func:`fetch_and_extract` then builds the
    real :class:`~lode.webfetch.HttpxFetcher`) — this module adds no new
    network seam of its own.

    Returns a one-line human-readable outcome (mirrors the ``embed``/ ``enrich`` handler
    convention, ``lode-1gr.4``) for ``lode work``'s echo. When the fetch permanently
    failed, :attr:`~lode.webfetch.FetchResult.tombstone_reason` (a short machine tag
    such as ``"http_404"``, never an interpolated body) is appended in parens -- e.g.
    ``"refreshed <url>: tombstone (http_404)"`` -- mirroring the Atlassian legs'
    reason-surfacing (``lode-gpzn.5``, ``lode-pmx0``). It precedes the redirect/repoint
    suffix. The two are independent -- the redirect suffix fires on any final-URL
    change, not only a 200 success -- so a redirect that lands on a permanent failure (a
    3xx to a URL that then 404s) sets both; they are appended by separate ``if``\\s, not
    an ``if``/``elif``, and compose unambiguously as ``"tombstone (http_404) -> <final>
    (repointed N edge(s))"``.
    """
    result = fetch_and_extract(target_external_id, fetcher=fetcher, settings=settings)
    final_external_id = canonicalize_url(result.final_url, settings)
    redirected = final_external_id != target_external_id
    final_is_new = redirected and _external_head(conn, final_external_id)[1] is None

    ingest = ingest_fetch_result(
        conn, final_external_id, SOURCE_TYPE_WEB, result, settings=settings
    )

    repointed = 0
    if redirected:
        repointed = _repoint_edges(conn, target_external_id, final_external_id)
        _move_ask_provenance(
            conn,
            target_external_id,
            final_external_id,
            new_row_is_first_snapshot=final_is_new,
        )

    outcome = f"refreshed {target_external_id}: {ingest.status}"
    if result.tombstone_reason:
        outcome += f" ({result.tombstone_reason})"
    if redirected:
        outcome += f" -> {final_external_id} (repointed {repointed} edge(s))"
    return outcome


def _refresh_atlassian(
    conn: sqlite3.Connection,
    external_id: str,
    settings: Settings,
    *,
    fetch_fn: Callable[..., FetchResult],
    source_type: str,
    fetcher: Fetcher | None = None,
) -> str | None:
    """Fetch + ingest a JIRA/Confluence Cloud item -- the shared Atlassian leg (lode-40zj).

    ``_refresh_jira`` (lode-gpzn.3) and ``_refresh_confluence``
    (lode-gpzn.4/lode-mfts) had byte-identical bodies once both landed —
    the ``api_base`` SELECT, the missing-``api_base`` ``RuntimeError`` guard,
    the fetch call, :func:`~lode.externals.ingest_fetch_result`, and the
    ``"refreshed {id}: {status}"`` return — differing only in the fetch
    callable (:func:`~lode.jira_fetch.fetch_jira_issue` vs
    :func:`~lode.confluence.fetch_confluence_page`, both sharing the
    ``(external_id, api_base, *, fetcher, settings) -> FetchResult``
    signature) and the ``SOURCE_TYPE_*`` constant. This is that one body,
    parameterized on both — ``refresh_external`` still keeps its own
    explicit ``if``/``elif`` dispatch (not a registry — speculative
    flexibility this ticket doesn't need).

    Unlike the web leg, ``external_id`` here is a semantic key (an issue key / page id),
    not itself a fetchable URL — the request URL is rebuilt inside ``fetch_fn`` from the
    ``api_base`` persisted on the ``externals`` row at link-detection time
    (lode-gpzn.2). No redirect/repoint step is needed here (unlike
    :func:`_refresh_web`): a semantic key has no redirect concept, and
    :attr:`~lode.webfetch.FetchResult.final_url` is purely informational for this leg —
    :func:`~lode.externals.ingest_fetch_result` never reads it.

    **Work-pass error visibility (lode-gpzn.5):** on a tombstone (e.g. a 401/
    403/404 the fetch unit classified as permanent — see
    :mod:`lode.jira_fetch`'s / :mod:`lode.confluence`'s module docstrings),
    the returned outcome line names *why*, not just that it happened:
    :class:`~lode.externals.IngestResult` only carries ``status`` ("ok"/
    "tombstone"), losing :attr:`~lode.webfetch.FetchResult.tombstone_reason`
    (e.g. ``"http_401"``) — so that reason is appended here, from ``result``
    (still in scope), rather than lost. A reason tag is always a short
    machine tag the fetch unit itself constructed (``f"http_{status_code}"``,
    ``"too_many_redirects"``, ``"empty_extract"``), never an interpolated
    exception or response body, so this can never leak the JIRA/Confluence
    API token (bd lode-gpzn.5's acceptance criterion: "the token value is
    never printed").
    """
    row = conn.execute(
        "SELECT api_base FROM externals WHERE external_id = ?",
        (external_id,),
    ).fetchone()
    api_base = row[0] if row is not None else None
    if not api_base:
        raise RuntimeError(
            f"_refresh_atlassian: no api_base persisted for external_id={external_id!r}"
        )

    result = fetch_fn(external_id, api_base, fetcher=fetcher, settings=settings)
    ingest = ingest_fetch_result(
        conn, external_id, source_type, result, settings=settings
    )
    outcome = f"refreshed {external_id}: {ingest.status}"
    if result.tombstone_reason:
        outcome += f" ({result.tombstone_reason})"
    return outcome


def refresh_external(
    conn: sqlite3.Connection,
    target_external_id: str,
    settings: Settings,
    *,
    fetcher: Fetcher | None = None,
) -> str | None:
    """The shared ``refresh`` job handler — dispatches by ``externals.source_type``.

    **A real refactor, not free reuse (owner decision B, bd lode-gpzn.2):**
    before lode-gpzn.2, this function *was* the web fetch leg, hardcoded —
    ``source_type`` was a data column written but never branched on, since
    ``"web"`` was the only value anything ever wrote. lode-gpzn.2's detection
    step (:func:`_classify_atlassian`, called from
    :func:`detect_and_enqueue_drawdown`) is the first thing that writes
    ``"jira"``/``"confluence"``, so this now looks the row up and routes:

    - **No ``externals`` row yet, or ``source_type == SOURCE_TYPE_WEB``:**
      the unchanged web fetch leg (:func:`_refresh_web`) —
      ``target_external_id`` is itself the fetchable URL. "No row yet" is
      the common case for a *first* web refresh: :func:`detect_and_enqueue_drawdown`
      never pre-creates a web external's row (only
      :func:`lode.externals.ingest_snapshot`, on the first successful
      fetch, does) — see :func:`lode.worker._refresh_dead_letter_hook`'s
      matching fallback for the same reasoning.
    - **``source_type == SOURCE_TYPE_JIRA``:** the JIRA Cloud REST fetch
      unit (:func:`_refresh_atlassian` with
      :func:`~lode.jira_fetch.fetch_jira_issue`, lode-gpzn.3).
    - **``source_type == SOURCE_TYPE_CONFLUENCE``:** the Confluence Cloud
      REST fetch unit (:func:`_refresh_atlassian` with
      :func:`~lode.confluence.fetch_confluence_page`, lode-gpzn.4).
    - **Anything else:** an unrecognized ``source_type`` raises
      ``RuntimeError`` naming both the value and the ``external_id`` —
      reachable only via direct DB tampering or a future connector adding
      a value here before its dispatch leg exists.

    ``fetcher`` is passed straight through to :func:`_refresh_web` /
    :func:`_refresh_atlassian`.
    """
    row = conn.execute(
        "SELECT source_type FROM externals WHERE external_id = ?",
        (target_external_id,),
    ).fetchone()
    source_type = row[0] if row is not None else SOURCE_TYPE_WEB

    if source_type == SOURCE_TYPE_WEB:
        return _refresh_web(conn, target_external_id, settings, fetcher=fetcher)
    if source_type == SOURCE_TYPE_JIRA:
        return _refresh_atlassian(
            conn,
            target_external_id,
            settings,
            fetch_fn=fetch_jira_issue,
            source_type=SOURCE_TYPE_JIRA,
            fetcher=fetcher,
        )
    if source_type == SOURCE_TYPE_CONFLUENCE:
        return _refresh_atlassian(
            conn,
            target_external_id,
            settings,
            fetch_fn=fetch_confluence_page,
            source_type=SOURCE_TYPE_CONFLUENCE,
            fetcher=fetcher,
        )
    raise RuntimeError(
        f"refresh_external: unknown source_type={source_type!r} "
        f"external_id={target_external_id!r}"
    )


__all__ = [
    "SOURCE_TYPE_CONFLUENCE",
    "SOURCE_TYPE_JIRA",
    "SOURCE_TYPE_WEB",
    "canonicalize_url",
    "detect_and_enqueue_drawdown",
    "extract_urls",
    "iter_bare_jira_key_spans",
    "iter_bare_jira_keys",
    "refresh_external",
]
