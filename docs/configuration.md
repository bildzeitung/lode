# lode — Configuration & tunable knobs

Every parameter the design exposes, in one place. Three kinds, flagged in the **Kind** column:

- **runtime** — a setting the user/operator can change while running; takes effect on next use.
- **tune** — ships with a conservative default but is **meant to be tuned against the eval harness**
  ([design.md](design.md) §7) once there's a real corpus; do not hand-set pre-data.
- **build** — fixed at build time; changing it implies a rebuild/migration, so it's chosen once.

Defaults below are starting points, not measured optima.

**Scope note:** this page is the lode *application's* knobs — what `lode` itself reads at runtime.
The `/code` skill's agent-orchestration concurrency cap (how many builder/reviewer agents Claude Code
runs at once) is dev-tooling, not application config, so it's documented instead in
[agents-workflow.md](agents-workflow.md#concurrency-cap-lode-2cf) alongside the rest of the coding
loop's mechanics.

## Paths & locations

Everything lode persists lives under **one user-controllable root**, `$LODE_HOME` (default `~/.lode`). One inspectable directory — trivial to surface, back up (`cp -r`), or relocate — rather than scattering data/state/config across separate trees. (This is deliberately *not* the [XDG Base Directory](https://specifications.freedesktop.org/basedir-spec/latest/) split of `$XDG_DATA_HOME` / `$XDG_STATE_HOME` / `$XDG_CONFIG_HOME`; a single root is simpler to reason about and matches the design's "co-locate the lock beside the DB" and "partition by rows, not by file" stance, [stack.md](stack.md#the-partition-is-by-rows-not-by-file).)

| Knob | Kind | Default | Notes |
|---|---|---|---|
| `LODE_HOME` | runtime | `~/.lode` | Root for all on-disk state. Env-var override; one directory holds the DB, vector store, logs, lock, and config. |
| Database path | build | `$LODE_HOME/lode.db` | The SQLite file (irreplaceable rows + rebuildable cache + `jobs`). The single-instance advisory lock lives beside it as `lode.db.lock` ([storage.md](storage.md#single-user-single-instance-linear-chains-no-merge)). |
| Vector store path | build | `$LODE_HOME/lancedb/` | LanceDB passage-vector store (rebuildable cache). A subdir keeps the root readable. |
| Model cache directory | build | `$LODE_HOME/models/` | Local ONNX weights cache for every `fastembed`-loaded model (embedder, reranker, NLI/entailment cross-encoder — see [Models](#models)), passed as `cache_dir` to each loader. Without it, `fastembed` defaults to `tempfile.gettempdir()/fastembed_cache`, which WSL wipes on reboot (and `systemd-tmpfiles` clears on many distros) — silently re-downloading ~500MB from HuggingFace on a semi-regular basis instead of paying that cost once (`lode-gmo`). `fastembed` creates the directory itself on first load. |
| Log directory | runtime | `$LODE_HOME/logs/` | Application logs. |
| `LODE_LOG_LEVEL` | runtime | `INFO` | lode's own root-logger level. Accepts a case-insensitive level name (`debug`, `info`, `warning`, ...); an unrecognized value raises rather than silently defaulting. Read when no level is passed explicitly (`src/lode/logconfig.py::resolve_level`). |
| `ANTHROPIC_LOG` | runtime | unset | Not a lode-specific knob — the Anthropic SDK's own wire-level debug switch. Set to `debug` or `info` and the SDK logs on the `anthropic` logger, which propagates to the root logger and is formatted/routed alongside lode's own logs (`src/lode/logconfig.py`). |
| `lode --debug` | runtime | off | Top-level CLI flag (`lode --debug <subcommand>`, e.g. `lode --debug tui`): forces the root-logger level to `DEBUG` for that invocation, which also flips on every DEBUG-gated diagnostic (e.g. the TUI's event-loop-lag `latency_probe`). Takes precedence over `LODE_LOG_LEVEL` when passed; omit it and `LODE_LOG_LEVEL` (default `INFO`) still applies unchanged. In the TUI this only raises verbosity in the log file — the console stays suppressed either way (`lode-1i8.2`); for plain CLI commands it raises both stderr and file verbosity (`src/lode/cli/__init__.py::main`). |
| Config file path | runtime | `$LODE_HOME/config.toml` | User-editable runtime knobs. **Optional** — if absent, every knob uses its default below; no config file is a valid, fully-working state. |

```text
$LODE_HOME/                 # default ~/.lode, overridable by env var
├── lode.db                 # SQLite (irreplaceable rows + rebuildable cache + jobs)
├── lode.db.lock            # single-instance advisory lock (PID) — beside the DB
├── lancedb/                # LanceDB vector store (rebuildable cache)
├── models/                 # fastembed ONNX weights cache (embedder/reranker/NLI)
├── logs/                   # application logs
└── config.toml             # user-editable runtime knobs (optional; absent = defaults)
```

These resolved paths are what the CLI/TUI surfaces to the user (E10/E11).

**`config.toml` format and load order (lode-40g).** A flat TOML table whose keys
are `Settings` field names from `src/lode/config.py` — one per tunable knob in
the tables below (e.g. `refresh_ttl_s = 1800`) — with no `[section]` headers,
since `Settings` itself is flat. `lode.config.load_settings()` is the one
function that resolves this layering: field defaults, then `config.toml` if
present, then any explicit override the caller passes (a test fixture; there
is no per-knob CLI flag or env var today — only `LODE_HOME`/`LODE_LOG_LEVEL`
above are env-var knobs).

An override whose value is `None` is treated as **not supplied** and dropped
before the merge, so it cannot clobber a `config.toml` value (lode-n8n). This
is the contract the first per-knob CLI flag will rely on — a Typer option
defaulting to `None` can be passed straight through, and leaving the flag off
will not silently revert the user's configured value to the default. It holds
only because no knob's meaningful value is `None` today (no `Settings` field is
optional); a knob that legitimately needs `None` must revisit it. See
`load_settings()`'s docstring for the full rationale.

The file is **validated on load**, so a bad one fails immediately rather than
silently running at defaults: a TOML syntax error raises `TOMLDecodeError`, and
an unrecognized key or an out-of-range value raises `pydantic`'s
`ValidationError` (`extra="forbid"` plus each field's validators) — exactly as
an invalid keyword override would. Because the file is hand-edited, the CLI
catches both at its boundary (`src/lode/cli/__init__.py::_resolve_settings`) and reports
a typo as a one-line `invalid config file <path>: …` on stderr with exit 1,
rather than a Python traceback; library callers of `load_settings()` still get
the raised exception.

Each CLI/TUI entry point that needs settings resolves them **once** through that
helper and threads the result down, rather than re-resolving per call site:
`ask`, `work`, `recover`, `tui` (which hands the resolved `Settings` to
`LodeApp`, where every screen reads it back off `self.app.settings`), and `add`
(into *both* `Repository.save` and `_enrich_immediately`). Threading into the
`Repository` legs is load-bearing, not cosmetic: `save`/`recover` run
`redact_before_index()` off the settings they are handed, so an entry point that
passes none would silently index a secret matched only by the user's *own*
`redact_before_index_patterns` (lode-40g).

A bare `Settings()` elsewhere in the codebase is a library-internal default for
an *optional* caller-supplied override (`settings = settings or Settings()`),
not a second config-loading path.

## Retrieval and ranking

| Knob | Kind | Default | Notes |
|---|---|---|---|
| Retrieval `top-k` (passages fused/fed) | tune | ~20 → trim | How many passages survive fusion into rerank, and how many reach the Q&A context. ([retrieval.md](retrieval.md)) |
| RRF constant `k` | tune | 60 | Reciprocal-Rank-Fusion smoothing constant; standard default rarely needs moving. |
| Rerank stage | runtime | on | Toggle the cross-encoder stage on/off (the *seam* is permanent; the stage is switchable). |
| Rerank model | tune | `BAAI/bge-reranker-base` | Local cross-encoder via `fastembed` (`TextCrossEncoder`), ONNX. Swappable; A/B once there's a corpus. `fastembed` does **not** ship `bge-reranker-v2-m3`, so `bge-reranker-base` is the loadable bge-family pick (verified — see [Models](#models)). |
| Rerank keep-N / score cutoff | tune | top-N | How many reranked hits proceed to graph expansion. |

## Chunking (passages)

| Knob | Kind | Default | Notes |
|---|---|---|---|
| Chunk fallback threshold `N` (tokens) | tune | ~256–512 | Structure-aware split sub-splits any block over `N`. Too small fragments context/citations; too large re-introduces recall dilution. ([retrieval.md](retrieval.md#chunking-passages-are-the-retrieval-unit)) |
| Chunk overlap | tune | small | Overlap between fallback sub-chunks at block boundaries. |

Passages are regenerable, so re-chunking with new values is a cheap local rebuild.

## Faithfulness gate

| Knob | Kind | Default | Notes |
|---|---|---|---|
| Entailment model | tune | `BAAI/bge-reranker-base` | Cross-encoder reranker **repurposed** as the entailment scorer — `fastembed` ships no dedicated NLI model, so the gate sigmoid's the cross-encoder logit. Same ONNX runtime as rerank. ([retrieval.md](retrieval.md#faithfulness-verify-citations-dont-just-require-them)) |
| Entailment loader | build | `fastembed-cross-encoder` | How the NLI model is loaded: `fastembed`'s `TextCrossEncoder` on the bundled ONNX runtime, in-process — **no** separate `optimum`/`onnxruntime` loader needed (verified — see [Models](#models)). |
| Entailment acceptance threshold | tune | **conservative** | The one residual-risk knob for synthesis: too loose readmits unsupported synthesis, too tight collapses to extractive-only. Ships fail-closed, untuned. |
| LLM-judge second pass | runtime | off | Optional "high-assurance" verification; costs a round-trip + $ + off-box egress. |

## TUI — passive connection surfacing (E11)

| Knob | Kind | Default | Notes |
|---|---|---|---|
| Related-notes enabled | runtime | on | Master on/off switch for the passive related-notes pass. Off skips the pass entirely — no FTS5/embedder/LanceDB work runs on the input path. **This is a user preference, not a lag fix**: a lag-diagnosis spike confirmed the pass already runs off the UI thread (fastembed/ONNX releases the GIL), so turning it off does not change keystroke latency. |
| Related-notes debounce | runtime | `500ms` | Idle-typing delay in the capture screen before a passive "you wrote about this" pass runs ([design.md](design.md) §2 "Surfacing connections"); restarted on every keystroke so a burst of typing triggers at most one pass per pause. |
| Related-notes result count | runtime | `5` | Max related past notes shown per pass. |
| Related-notes minimum draft length | runtime | `20` chars | Below this (stripped) length, no pass runs at all — no DB connection opened. |

Runs the same read pipeline as `lode ask` ([retrieval.md](retrieval.md)) minus the cross-encoder rerank stage (skipped for latency; the seam stays wired for Q&A), off the UI thread so it never blocks capture.

## TUI — ask screen citation rendering (lode-35nu.3)

| Knob | Kind | Default | Notes |
|---|---|---|---|
| Ask context chars (`ask_context_chars`) | runtime | `80` | Characters of a cited note/external's body shown before and after a citation's `quoted_span` when the ask screen groups citations by their cited note/external. Applies only to a citation whose identity resolved to a note/external (`lode-35nu.1`) — a citation whose target the store had nothing to resolve falls back to the flat, ungrouped rendering with no context. |

## TUI — theme (`[tui.theme]`, lode-cwyk)

| Knob | Kind | Default | Notes |
|---|---|---|---|
| TUI theme (`[tui.theme]`) | runtime | absent | Optional, `extra="forbid"` section. Absent leaves every current default byte-identical (Textual's own `textual-dark` chrome, lode's `NOTE_BODY_SYNTAX_STYLES` note-body palette). `name` is any theme Textual registers by default; `[tui.theme.colors]` overrides that theme's colour variables (fixed key set: `primary`, `secondary`, `warning`, `error`, `success`, `accent`, `foreground`, `background`, `surface`, `panel`, `boost`); `[tui.theme.syntax]` overrides the note-body markdown palette (closed key set: `text_literal`, `punctuation_delimiter`, `heading_marker`, `heading`, `list_marker` — `_` stands in for tree-sitter's `.`, so its vocabulary never becomes config surface). Precedence: `name` → `colors` → `syntax`. Every value is a colour-only string, parsed at config load (`textual.color.Color.parse`); a bad value or unknown key is a load error naming the offending key. Run `lode theme export` to print the fully-resolved effective theme as ready-to-paste TOML rather than typing keys from memory. Design record: [decisions.md](decisions/README.md)'s `lode-dmbc` entry (2026-08-17 update). |

## CLI — theme (`[cli.theme]`, lode-mk9j)

| Knob | Kind | Default | Notes |
|---|---|---|---|
| CLI theme (`[cli.theme]`) | runtime | absent | Optional, `extra="forbid"` section. Absent leaves every current default byte-identical (`lode.cli.CLI_STYLES`). `[cli.theme.styles]` overrides the CLI's semantic rich style names (fixed key set: `note_id`, `date`, `warn`, `danger`, `ok`, `table_header` — `_` stands in for the literal `.` in `table.header`, which TOML cannot key). Values are rich **style** strings, not colour-only ones (`"bold red"`, `"dim"` — `CLI_STYLES`'s own defaults are style strings), parsed at config load with `rich.style.Style.parse`; a bad value or unknown key is a load error naming the offending key. Resolved and applied once per invocation in `lode.cli.main()`, so it covers every subcommand — with `lode status` and `lode theme` exempted (the `_CONFIG_OPTIONAL_COMMANDS` set), each keeping its own broken-`config.toml` survival contract (unstyled rather than failing) instead of erroring. Run `lode theme export` to print the fully-resolved effective theme (TUI and CLI sections alike) as ready-to-paste TOML — it is itself best-effort against a broken config, falling back to built-in defaults with a stderr warning rather than failing, since it is the recovery tool for exactly that config. Design record: [decisions.md](decisions/README.md)'s `lode-mk9j` entry (2026-08-18) and its `lode-jjol` entry (2026-08-19, the two-command exemption set). |

## Async work queue

| Knob | Kind | Default | Notes |
|---|---|---|---|
| Reconciliation scan interval | runtime | periodic | How often the self-healing scan re-enqueues missing derived work. ([storage.md](storage.md#the-async-work-queue)) |
| Retry backoff + max attempts | runtime | exp backoff, capped | Transient-failure retry before dead-lettering a job. |
| Stale-running reclaim timeout | runtime | `900s` (15 min) | A job stuck in `status='running'` this long (no claim update, e.g. a worker crash) is reclaimed — same retry/dead-letter accounting as a handler failure. Excludes batch-backed enrich jobs. ([storage.md](storage.md#crash-reclaim-a-job-stuck-in-running--pinned-lode-aor)) |
| Enrichment batch flush policy | runtime | size/time | When accumulated `enrich` jobs are submitted through the active provider's batch path (Anthropic's Batches API by default, or serialized sequential calls under a provider with no batch API — see stack.md's [LLM provider seam](stack.md#llm-provider-seam-decided-lode-568v1) section). |
| Batch collect failure budget (`batch_collect_failure_budget`) | runtime | `5` | Consecutive `collect_enrich_batch()` failures (the poll call itself raising, not an individual result's errored/expired/canceled outcome) at which one `batch_handle`'s still-`running` jobs are dead-lettered — so N-1 are tolerated and the Nth is fatal. Resets to 0 on any poll that doesn't raise, so it counts *consecutive* failures, not a lifetime total. Closes the last of the three poison-pill axes `_batch_collect_enrich`'s per-handle isolation left open (`lode-u6he`; [storage.md](storage.md#transient-vs-permanent-job-failures--pinned-lode-9yy)). |
| `work --wait` timeout | runtime | `1800s` (30 min) | Max time `lode work --wait` blocks polling for the queue to fully drain (incl. collected Batches API enrich results) before exiting non-zero and naming the still-pending/running jobs. The Batches API SLA is up to 24h, so `--wait` can legitimately time out on a large enrich load -- that's expected, not a bug; it suits embed-heavy or small-batch cases, and a big async enrich backlog may need a plain re-run of `lode work` instead. |
| Progress heartbeat interval (`progress_heartbeat_interval_s`) | runtime | `15s` | How often `lode work` logs a "still running" heartbeat line (`lode.progress.op_progress`) for a named long-running op -- a `reconcile()` step, a `drain()` batch pre-step, or the main claim/run loop -- that hasn't finished yet (`lode-olmi.15`). Makes a stuck op visible instead of silent, even where it can't be safely aborted outright (e.g. a local ONNX model load or a SQL scan). |
| Enrich call timeout (`enrich_call_timeout_s`) | runtime | `120s` | Per-call client-side timeout passed to every **enrichment** cloud-LLM call through the `LLMProvider` seam (`lode-568v.2`/`.3`), immediate and batch alike, under whichever provider is active: the calls reachable from `lode work` (`enrich.py` -- the batch-path pre-steps and the immediate structured-output call a residual enrich job can take in `drain()`'s main loop) -- bounds a hung network call rather than letting it block forever (`lode-olmi.15`). Renamed vendor-neutral from `anthropic_call_timeout_s` (`lode-568v.1`/`.2`), then renamed again from `llm_call_timeout_s` to `enrich_call_timeout_s` (`lode-7y6s`) once the `qa_call_timeout_s` split left the general name covering only this enrichment subset; a `config.toml` still carrying either old key is remapped by `load_settings()`. Distinct from Fetch timeout below, which governs web draw-down HTTP fetches, not LLM provider calls. Does not reach the Q&A synthesis call (`qa.py`) -- see [`qa_call_timeout_s`](#models) (`lode-wfyx`). |
| VectorStore optimize interval (`vectorstore_optimize_interval`) | runtime | `200` | How often a `VectorStore` holding its opened LanceDB Table across many `replace_vectors()` calls (a caller sharing one instance across a drain, e.g. `lode.worker.drain`'s `store=` seam, `lode-2brb`) runs `table.optimize()` to prune old versions on disk, then drops the held Table and its connection so the next call opens a new one. The prune does not limit memory. What grows is the connection's lancedb metadata cache (about 90 KB per call as measured), and only dropping the connection releases it, so the interval is also the number of calls between reconnects and a larger value raises peak memory in proportion -- see [`docs/decisions.md`](decisions/README.md) (`lode-2brb`, Update `lode-ju9d`). |

## Externals (with connectors)

| Knob | Kind | Default | Notes |
|---|---|---|---|
| Refresh TTL (`refresh_ttl_s`) | runtime | `3600` (1h) | How long a web external's head snapshot may go un-revalidated before `lode.reconcile`'s `refresh_stale` step re-enqueues a `refresh` job for it (`lode-w0h.6`). Decided **scheduled TTL sweep**, not true on-access revalidation — see [externals.md](externals.md#refresh-policy-ttl-based-revalidation-decided-for-web-lode-w0h6). A single default today (no per-source override); a closed ticket rarely changing vs. an active PR changing hourly is exactly the kind of per-source judgment a future connector may want its own TTL for. |
| Re-enrichment materiality threshold | tune | embedding-similarity delta (1 - cosine) | Gates the paid re-enrichment of a changed external snapshot; below it, carry prior enrichment forward. Caps cloud spend on chatty sources. ([externals.md](externals.md#snapshot-churn-decouple-new-snapshot-from-re-enrich)) |
| Draw-down hop limit | build | 1 | Follow explicit links one hop, then stop. ([externals.md](externals.md#draw-down-rules)) |
| Fetch timeout | runtime | `10s` | Per-fetch HTTP timeout (`lode-w0h.1`); a timeout is a TRANSIENT failure (retried by the async queue), not a tombstone — as is a server-reported `408 Request Timeout`. |
| Fetch max redirects | runtime | 5 | 3xx redirects a single web-fetch follows before tombstoning as unresolvable (`lode-w0h.1`). **Distinct from the draw-down hop limit** — this caps redirects *within one fetch*; the hop limit caps crawling a fetched page's *own outbound links*. |
| Fetch min-extract-chars floor | tune | 200 | Readability-extracted text shorter than this is treated as a JS-scaffold/paywall/empty page and tombstoned, even when the extractor returned non-`None` text — the length-floor half of the fetch-outcome signal ([externals.md](externals.md#draw-down-rules)). |
| URL tracking-param blocklist | runtime | `utm_*`, `fbclid`, `gclid` | Query params stripped during URL canonicalization (`lode-w0h.3`) before the `external_id` dedup key is computed. A trailing `*` matches a prefix (case-insensitive); everything else matches exactly. This same canonical form is the `lode-w0h.6` refresh policy's join key for "the same source" across refetches — and, since `lode-0as`, also strips userinfo (`user[:pass]@`) so credentials in a pasted URL never enter it. ([externals.md](externals.md#url-canonicalization-decided-lode-w0h3-userinfo-stripped-lode-0as)) |

### Atlassian connectors (JIRA + Confluence Cloud, `lode-gpzn`)

Cloud-only, Basic auth (account email + API token); JIRA REST v3 and Confluence Cloud REST. Data Center / Server is out of scope (deferred). Each product is feature-flagged independently and **defaults off** — a JIRA/Confluence link falls through to the generic web connector until its flag is on **and** credentials resolve (`src/lode/config.py::jira_active` / `confluence_active`).

| Knob | Kind | Default | Notes |
|---|---|---|---|
| `jira_enabled` | runtime | `false` | Feature flag for the JIRA Cloud API connector. |
| `confluence_enabled` | runtime | `false` | Feature flag for the Confluence Cloud API connector. |
| `jira_base_url` | runtime | `""` (empty) | API base override, e.g. `https://acme.atlassian.net`. Empty means infer from the pasted link at detection time. A non-empty value must be a well-formed `http(s)` URL — a malformed one fails validation at `Settings()` construction. **Mandatory** (not just an override) for bare-issue-key detection (the `jira_projects` row below, and the "Bare JIRA issue keys" section of [externals.md](externals.md#bare-jira-issue-keys-lode-2o45)) — a bare key has no host of its own to infer a base from. |
| `confluence_base_url` | runtime | `""` (empty) | Same shape as `jira_base_url`, for Confluence. |
| `jira_projects` | runtime | `[]` (empty) | JIRA project-key allowlist gating BARE issue-key detection (`lode-2o45`) — a plain `PROJ-123` in note prose, not just a pasted `/browse/` permalink. Empty (default) means bare-key detection is off, byte-for-byte today's behavior. See the "Bare JIRA issue keys" section of [externals.md](externals.md#bare-jira-issue-keys-lode-2o45) for the full detection rules and rationale. |
| `LODE_JIRA_TOKEN` env var / `jira_token` (config.toml fallback) | runtime | unset / `""` | JIRA Cloud API token. Resolved **env-var PRIMARY**: `LODE_JIRA_TOKEN` is checked first, then the `jira_token` key in `config.toml` as fallback. No secret is required to live in `config.toml`. **The raw value is never logged, echoed, or shown by `lode config`** — `secret=True` (`src/lode/config.py::_knob`) shows only a presence indicator in the knob table, never the value: a bracketed `REDACTED` marker when either source resolves, a bracketed `unset` marker when neither does. |
| `LODE_JIRA_EMAIL` env var / `jira_email` (config.toml fallback) | runtime | unset / `""` | JIRA Cloud Basic-auth account email — same env-first, config.toml-fallback resolution as the token, and the same `secret=True` presence-only treatment (lode-dx4r). |
| `LODE_CONFLUENCE_TOKEN` env var / `confluence_token` (config.toml fallback) | runtime | unset / `""` | Confluence Cloud API token — same resolution and secrecy guarantee as `jira_token`. |
| `LODE_CONFLUENCE_EMAIL` env var / `confluence_email` (config.toml fallback) | runtime | unset / `""` | Confluence Cloud Basic-auth account email — same resolution and secrecy guarantee as `jira_email`. |
| `atlassian_connect_retries` | build | `1` | Connection-**establishment** retries (`httpx2.HTTPTransport(retries=N)`, `lode-lq9u`) for the JIRA and Confluence connector HTTP clients only — never a sent request, so retrying is idempotency-safe. Absorbs a one-off connect blip in-process instead of costing a full `TransientFetchError` -> work-queue retry round-trip. Deliberately **not** applied to `webfetch.py`'s ask-path `GuardedHttpxFetcher`, whose one-hop verify-the-peer-before-reading design (`lode-xwah`) must not get a silent transport-level reconnect to a different peer than the one verified. |

A missing token or email — from either source — resolves to a clean **"connector inactive"** state (`resolve_jira_credentials`/`resolve_confluence_credentials` return `None`), never an exception; the link falls through to the generic web fetcher. This is a deliberately different shape from the LLM provider credential chain ([below](#models), `src/lode/auth.py`/`src/lode/llm_provider.py`, [decisions.md](decisions/README.md)): that chain never reads `config.toml` at all and raises `AuthError` (Anthropic) or `LLMAuthError` (OpenAI/Azure) on "nothing resolved" (there is no "connector inactive" fallback path for the LLM calls lode's own core loop depends on), whereas an Atlassian connector is opt-in per product and must degrade quietly when unconfigured.

`lode verify --jira` / `lode verify --confluence` (`lode-04lz`) is a read-only preflight that confirms these knobs resolved the way you intended — which flag/credential/base-URL source is in effect, and whether the resolved credentials actually reach the tenant — without writing anything; see [externals.md](externals.md#atlassian-connectors-jira--confluence-cloud-lode-gpzn) for the full manual smoke-test procedure it's the fast first step of. No new knob is introduced by it.

### Bare JIRA issue keys (allowlist, not a pattern) (`lode-2o45`)

`jira_projects` gates a **second, additional** detector — a bare key
(`PROJ-123`) in note prose, not just a pasted `/browse/PROJ-123` permalink —
that only ever routes an **explicitly allow-listed** project prefix, never a
generic `[A-Z]+-\d+` scan (owner decision: that pattern false-positives on
`UTF-8`, `SHA-256`, `COVID-19`, `ISO-8601`, ...). The bare-key scan runs only
when **all** of: the JIRA connector is active (`jira_active(settings)`),
`jira_projects` is non-empty, and `jira_base_url` is set — `jira_base_url`
is mandatory here (unlike the URL path, where it's an optional override),
since a bare key carries no host of its own to infer an API base from. Any
gate false means the key is inert prose — no generic-web fallback (there's
no URL to scrape), so silence is the correct degradation; a `jira_projects`
set with `jira_base_url` empty is a misconfiguration surfaced via `lode
verify --jira` and `lode status`'s "Action needed" line, never a per-save
warning or a crash.

The match is **case-SENSITIVE** and whole-key (`PROJ` matches `PROJ-123` but
not `PROD-123`, `PROJECT-1`, or `proj-123`) — see
[externals.md](externals.md#bare-jira-issue-keys-lode-2o45) for the full
rationale and `src/lode/drawdown.py`'s module docstring for the exact regex.

### Atlassian credentials show a presence indicator in `lode config` / the TUI knob table (lode-dx4r)

All four credential fields — `jira_email`, `jira_token`, `confluence_email`, `confluence_token` — are `secret=True` (`src/lode/config.py::_knob`). A `secret=True` field is **not** excluded from `knob_rows()`'s output; it still gets a row, but the row's value is always one of two fixed placeholders, never the raw setting:

- **`[REDACTED]`** — the credential resolves from *either* source, the env var or the `config.toml` fallback.
- **`[unset]`** — neither source resolves.

Presence is computed from the env var / the resolver's inputs, not read back off the raw `Settings` field value — the field value alone can't tell the difference between "resolved via `config.toml`" and "resolved via env var, so this field is empty" (env vars never flow into `Settings`). This is enforced structurally in `knob_rows()`, not by each renderer (`lode config` CLI, the TUI's Ctrl+O diagnostics screen) remembering to redact two field names — both call the one shared builder, so the fix lands once. Before lode-dx4r, `jira_token`/`confluence_token` were excluded from the table outright (no row at all, even when set), while `jira_email`/`confluence_email` were plain knobs that echoed a `config.toml` value verbatim — both gaps are closed by the presence-indicator contract above.

## Privacy & egress

| Knob | Kind | Default | Notes |
|---|---|---|---|
| `no_egress` (per note / source) | runtime | off | Indexed locally, never sent to the configured cloud LLM (no enrichment, excluded from cloud Q&A; cited as "withheld"). Set/cleared per note via `lode no-egress --note <note_id>` (`--clear` to unset) or the TUI browse screen's `n` toggle, and per external source via `lode no-egress <external_id>` (lode-82wt) — both write through the same `no_egress` column, just via a note-side vs. externals-side setter. ([externals.md](externals.md#privacy-consequence-of-aggregation)) |
| `no_egress_scopes` | runtime | `[]` | Declarative no_egress SCOPE rules (lode-35nu.11.8): a list of `{source_type, match}` rules evaluated live against a candidate `(external_id, source_type)` pair, covering externals no row exists for yet — unlike the per-row `no_egress` flag, which can only mark a resource already captured. |
| Redact-before-egress pattern set | runtime | high-precision seed | Secret patterns stripped before content is sent to the configured cloud LLM; iterate from real misses. ([decisions.md](decisions/README.md)) |
| Redact-before-index pattern set | runtime | high-precision seed | Secret patterns kept out of the local vector/FTS index. |

### `no_egress_scopes`: scope-level no_egress rules (decided, lode-35nu.11.8)

The per-row `externals.no_egress` flag (`lode no-egress <external_id>`) can only mark a resource that
already has an `externals` row — it structurally cannot cover an external a tool has not fetched yet.
`no_egress_scopes` closes that gap: a list of declarative rules, each `{source_type, match}`,
evaluated **live** against a candidate `(external_id, source_type)` pair — no row required, and
**never materialized onto a row**. Adding a rule covers every matching external immediately
(already-captured or not); removing one un-withholds immediately. Neither direction backfills or
migrates any `externals` row.

```toml
[[no_egress_scopes]]
source_type = "jira"
match = "PROJ"        # JIRA project key -- matches issue keys "PROJ-<number>"

[[no_egress_scopes]]
source_type = "web"
match = "internal.example.com"   # exact URL host, not a host+path prefix
```

- `source_type = "jira"` — `match` is a JIRA project key, matched against the project-key prefix of
  a candidate JIRA issue key (`externals.external_id` for `source_type='jira'` is the issue key
  itself, e.g. `"PROJ-123"`). The **whole** key boundary must line up: rule `PROJ` covers `PROJ-123`
  but not `PROJECT-1`. Matched **case-insensitively** — `drawdown.py`'s `_JIRA_ISSUE_RE` preserves
  whatever case the pasted URL used, so `/browse/proj-123` persists `"proj-123"`.
- `source_type = "web"` — `match` is a URL **host**, matched **exactly** (host-only, not a host+path
  prefix, and not a suffix — `example.com` covers `example.com` but neither `evil-example.com` nor
  `sub.example.com`; a path-prefix variant is a documented future option if ever needed, not built
  speculatively). The comparison is against the parsed host, so userinfo, a non-default port, host
  case, and a trailing root dot cannot slip content past a rule
  (`https://user@Internal.Example.com:8443/x` is covered by `internal.example.com`). Rule and
  candidate are both lowercased and stripped of a trailing dot, so a rule written
  `Internal.Example.com.` still works.
- `source_type = "confluence"` is **rejected at config-load time** with a clear
  `ValidationError` naming the reason. Confluence space-key scoping is structurally impossible under
  the current data model: `drawdown.py`'s `_CONFLUENCE_PAGE_RE` persists only the numeric page id
  into `externals.external_id`; the space key is discarded at detection time and stored nowhere, so a
  space-scoped rule would have no space information to ever match against — not merely unimplemented.
  Accepting such a rule as a silent no-op was explicitly rejected (human decision, `lode-35nu.11.8`):
  a rule that can never match must fail loudly at load, not match nothing with no signal. See
  [externals.md](externals.md#no-egress-scope-rules-decided-lode-35nu118) for the full write-up.

**Composition with the per-row flag:** both are evaluated, and either denying is a denial — a scope
rule never overrides an explicit per-row `--clear`, and a per-row flag never overrides a scope rule.

**Fail-closed, in both places.** A rule that could never match anything is refused at load with a
`ValidationError` — an empty `match`, an unsupported `source_type`, or `confluence` — because a
privacy rule that silently matches nothing is worse than no rule at all: the user believes they are
covered. At evaluation time, if matching a rule raises (an unparseable candidate `external_id`, say),
the candidate is treated as **scoped and withheld** rather than allowed. That never withholds the
world, because a candidate is only ever parsed once a rule of its own `source_type` exists — with the
default empty rule set there is nothing to fail.

**Not a generic seam.** `no_egress` is read by SQL `JOIN` at two call sites —
`cited_answer._resolve_targets` and `enrich._resolve_enrich_target` — so a config predicate cannot
live inside the join. `lode.no_egress_scope.is_no_egress_scoped` is the one shared predicate; each
site composes it with its own per-row flag itself, rather than reimplementing the match.

## Tool-augmented Ask (lode-8hsk / lode-35nu.11.2 / lode-8vvp)

**Status: wired into the production path.** `cited_answer.ask` — what `lode ask` and the TUI ask
service both call — passes `tools_enabled=True` unconditionally to `qa.answer_question`; whether the
tools are actually offered is gated solely by `ask_tools_enabled` below (`lode.tool_dispatch.build_ask_tools`
returns `()` while the flag is `False`, so the notes-only path stays byte-for-byte unchanged with it
off). A snapshot a `fetch` tool call persists mid-run is resolved into the faithfulness gate's bodies
map after synthesis returns (`cited_answer._resolve_tool_snapshots`) — unconditionally gate-eligible,
since `lode.tools.fetch_for_ask` already refuses to persist a `no_egress` destination at all.

| Knob | Kind | Default | Notes |
|---|---|---|---|
| `ask_tools_enabled` | runtime | `false` | Feature flag: offer the read-only `search_jira`/`search_confluence`/`fetch` tools to the Q&A synthesis call. Off by default — `lode.tool_dispatch.build_ask_tools` returns `()` regardless of what a caller passes as `answer_question`'s own `tools_enabled` argument, so notes-only behaviour is unchanged either way. **Reachable from a real `lode ask`** (`lode-8vvp`) — `cited_answer.ask` (the single path both the CLI and the TUI take) always passes `tools_enabled=True`, so this flag alone decides whether a real ask can call the tools. |
| `ask_tool_budget` | runtime | `6` | Per-ask tool-call budget — search and fetch share **one** counter (`lode.tool_dispatch.ToolBudget`), enforced before each dispatch; a call past the budget is refused (the model is told so, via the tool result text) rather than dispatched. Distinct from `_DEFAULT_MAX_TOOL_TURNS`, the provider-level cap on free tool turns (one turn is not assumed to be one tool call). |

**Tool set.** `search_jira`/`search_confluence` return **identifiers and titles only** —
`lode.jira_fetch.JiraSearchHit`/`lode.confluence.ConfluenceSearchHit` each carry exactly
`external_id` + `title`; no body/snippet field exists on either dataclass, so the schema makes a leak
impossible rather than merely absent. `fetch` delegates wholly to `lode.tools.fetch_for_ask`
(`lode-35nu.11.1`) — the one path that ever persists a citable snapshot. No write verb is defined
anywhere in `build_ask_tools`: there is nothing to disable, because nothing writes to JIRA, Confluence,
or the web.

`search_jira` targets `GET /rest/api/3/search/jql` — the CHANGE-2046 replacement for the retired
`GET/POST /rest/api/3/search` (verified finding, `lode-6nwu`; see [decisions.md](decisions/README.md)) — with
`fields=summary` passed **explicitly** (the replacement endpoint defaults to returning `id` only) and
`jql` always a bounded `text ~ "..."` clause (the endpoint rejects an unbounded query). `search_jira`
is only offered when `jira_active(settings)` **and** `jira_base_url` is configured — a search call, unlike
a fetch of an already-drawn-down issue, has no pasted link to infer an `api_base` from.
`search_confluence` is the CQL equivalent (`type=page AND text ~ "..."`), gated the same way on
`confluence_active(settings)` + `confluence_base_url`. Both single-page (no cursor/CQL pagination) — a
tool-search call is not a full corpus traversal.

**Egress.** Each search or fetch call writes one `purpose='tool'` `egress_log` row (`lode.tools.log_tool_egress`,
shared by both legs) **before** the request goes out, with the query/arguments redacted through the
same `redact_before_egress_counting` path the fetch legs already used. A search call's row carries
`sent_targets=()` (a query has no resolved citation target yet — [externals.md](externals.md) "A query
result has no identity"). Search results are then filtered through the exact same `no_egress_denied`
predicate (`lode.tools.no_egress_denied` — per-row flag OR `no_egress_scopes` rule, above) a fetch
call already enforces pre-fetch: a denied hit is dropped **whole**, id and title together, before it
ever reaches the model.

**Q&A synthesis prompt.** `lode.qa`'s system prompt is chosen from whether the `tools` tuple
`run_tool_turns` receives is non-empty — never from a second flag — so `ask_tools_enabled=false`
(the tuple collapsing to `()`) reproduces the pre-lode-8hsk notes-only prompt byte-for-byte. The
tool-aware prompt keeps the verbatim-span rule and the never-from-model-knowledge rule intact (the
faithfulness gate downstream is unmodified) while permitting the one path the notes-only prompt
forbade: calling a tool, and citing a `snapshot_id` it returns, exactly like any other external
citation target.

## Models

| Knob | Kind | Default | Notes |
|---|---|---|---|
| Embedding model | build | `nomic-ai/nomic-embed-text-v1.5` | Local ONNX via `fastembed`. A change re-keys the vector space → full re-embed + re-index. ([stack.md](stack.md)) |
| Embedding vector dimension | build | `768` | Output dimension of the embedding model. **LanceDB table creation needs this fixed**; it must match the model (`nomic-embed-text-v1.5` → 768). Re-keying it = full re-embed. |
| LLM provider (`llm_provider`) | runtime | `anthropic` | Which `LLMProvider` implementation every cloud-LLM call site resolves against (`lode-568v.2`/`.3`) — whole-app, not per-surface: setting this sets it for enrichment AND Q&A together. `"anthropic"` \| `"openai"` — `"openai"` routes to direct OpenAI or Azure OpenAI depending on `azure_openai_endpoint`; Azure-vs-direct-OpenAI is a routing detail under this one value, not a second provider value. ([stack.md](stack.md#llm-provider-seam-decided-lode-568v1)) |
| Azure OpenAI endpoint (`azure_openai_endpoint`) | runtime | `""` | The resource **root**, e.g. `https://{resource}.openai.azure.com` (`lode-568v.3`) — do **not** append `/openai`; the openai SDK's `AzureOpenAI` client adds that segment itself, so `.../openai` doubles the path and every request 404s. Empty means direct OpenAI (or a non-`"openai"` `llm_provider`). Requires `azure_openai_api_version` to also be set (validated at `Settings` construction). |
| Azure OpenAI api-version (`azure_openai_api_version`) | runtime | `""` | e.g. `2025-04-01-preview` — sent as a query param on every request, not a header (`lode-568v.3`). Required when `azure_openai_endpoint` is set. |
| LLM provider credentials | runtime | env/SDK-only | **No key ever lives in `config.toml`** — unlike the Jira/Confluence credentials above, there is no config-file fallback for these. `ANTHROPIC_API_KEY`/`ANTHROPIC_AUTH_TOKEN` (unchanged) resolve via the Anthropic SDK's own credential chain under the default `llm_provider`; `OPENAI_API_KEY` (direct OpenAI) or `AZURE_OPENAI_API_KEY` (when `azure_openai_endpoint` is set) resolve under `llm_provider = "openai"`. A missing credential raises `AuthError` (Anthropic) or `LLMAuthError` (OpenAI/Azure) with a provider-appropriate message naming the exact env var to set — never a traceback ([stack.md](stack.md#llm-provider-seam-decided-lode-568v1)). |
| Enrichment LLM (`enrichment_llm`) | runtime | Claude Haiku 5.5 (default provider) | High-volume background extraction. A `(model, reasoning_effort, max_tokens)` `ModelTier` (`lode-568v.2`; `max_tokens` `lode-d70n`) — the default is `reasoning_effort="low"` (`lode-9xsp`, `lode-ychx` ruling); a bare TOML string, or any tier you set, replaces it wholesale and so sends no effort unless you name one, and `max_tokens` stays `None`. `model` is interpreted **against the active `llm_provider`**: an Anthropic model id under the default provider, or an Azure/OpenAI deployment name under `llm_provider = "openai"`. `max_tokens`, when set, overrides [`enrich.MAX_TOKENS`](#per-tier-max_tokens-override-decided-lode-d70n) (6144) for both the immediate and batch enrichment calls. A model **refusal** of an enrichment job is terminal for that note version and is re-opened by changing this knob's `model` or the `llm_provider` (or `ENRICH_PROMPT_VER`, or editing the note); changing `reasoning_effort` or `max_tokens` alone re-opens nothing: the refusal-dead job records the model and provider it was refused under, and reconcile re-enqueues it once either differs (`lode-g9q3`, `lode-7jcp`, [storage.md](storage.md#transient-vs-permanent-job-failures--pinned-lode-9yy)). Direct OpenAI and Azure are both `llm_provider = "openai"`, so moving between them does not re-open it (the same limit as `lode reenrich` staleness). Persists into the DB (`annotations`/`edges`) — DB-affecting; the model (and, once non-Anthropic, the provider) is recorded per-row on `annotations.model`/`annotations.provider` and drift is detected from it, never pinned. ([below](#model-provenance-the-enrichment-llm-decided-lode-g2745)) |
| Q&A LLM (`qa_llm`) | runtime | Claude Sonnet 5.5 (default provider) | Default interactive synthesis model. A `ModelTier`, same shape as Enrichment LLM — `model` is likewise interpreted against the active `llm_provider` (an Azure/OpenAI deployment name under `llm_provider = "openai"`). `max_tokens`, when set, overrides [`qa.MAX_TOKENS`](#per-tier-max_tokens-override-decided-lode-d70n) (10752). Answer-time only, persists nothing — recorded default, no provenance machinery. |
| Q&A "think harder" (`qa_think_harder_llm`) | runtime | Opus 5.5, `reasoning_effort = high` (toggle, default provider) | Higher-quality, higher-cost synthesis on demand. A `ModelTier`, same provider-relative interpretation as the two knobs above — "think harder" can be a deployment swap, a `reasoning_effort` bump or `max_tokens` override on the same deployment, or any combination (today's Anthropic default is a combination: Sonnet→Opus plus `reasoning_effort = high`). Answer-time only, persists nothing — recorded default, no provenance machinery. |
| Q&A call timeout (`qa_call_timeout_s`) | runtime | `300s` | Budget for the Q&A synthesis call (`qa.py`, routed through `LLMProvider.run_tool_turns` — `lode-35nu.11.6`), split off `enrich_call_timeout_s` (`lode-wfyx`). **Per-RUN, not per-call** (`lode-35nu.11.6`, [stack.md](stack.md#7-multi-turn-tool-use--llmproviderrun_tool_turns-decided-lode-35nu116)): with `tools_enabled=False` (or `ask_tools_enabled=false`, above) a "run" is exactly one call; with the [Ask tools](#tool-augmented-ask-lode-8hsk--lode-35nu112--lode-8vvp) enabled, this same value is one budget for the whole free-tool-turns-then-final-answer run, not each turn individually. **Derived from the SDK estimate at decision time; 300s is now backed by a live measurement instead.** Does not reach `enrich.py`'s three call sites — those stay on `enrich_call_timeout_s` (120s), still calling `structured_call` directly. The derivation, the measurement, the retained SDK retry-on-timeout it was chosen alongside, and the `ModelTier.max_tokens` override this knob is coupled to are all in [configuration.md's "Q&A call timeout split" write-up](#qa-call-timeout-split-from-llm_call_timeout_s-decided-lode-wfyx), deliberately not restated here. |
| Max free tool turns (`_DEFAULT_MAX_TOOL_TURNS`) | build | `8` | Not a `Settings` knob — an internal constant (`src/lode/llm_provider.py`) bounding `LLMProvider.run_tool_turns`'s free-tool-choice phase. This is the mechanism that bounds a run's **total** output-token spend: `max_tokens` is per-**turn**, not per-run — a deliberate asymmetry with `qa_call_timeout_s` above, decided rather than left open (`lode-3dh1`, [stack.md](stack.md#7-multi-turn-tool-use--llmproviderrun_tool_turns-decided-lode-35nu116)) — so the worst case for one `run_tool_turns` call is `(max_tool_turns + 1) × max_tokens` output tokens — **9×** today's per-tier `max_tokens` default, not 8×, because this constant bounds only the *free* tool turns and the final structured-output turn is spent on top. Lower this (or override the `max_tool_turns` parameter at a call site) to tighten that bound; a separate per-run token ceiling was considered and deferred, not built (`lode-csl2`). Why per-turn was chosen over decrementing, and the rejected alternative, are in the write-up linked above — deliberately not restated here. |
| HF probe timeout (`hf_probe_timeout_s`) | runtime | `5s` | Per-call timeout passed to `huggingface_hub.model_info()` by the indexing-side revision probe (`resolve_model_revision`). Bounds a black-holed network to this instead of the OS TCP connect timeout, which the probe used to block for before falling back to `model_revision = NULL` anyway (`lode-w5nr`). Matches `httpx`'s own default rather than the Fetch timeout (`10s`, web content fetches) — this is a small metadata GET, not a page fetch. Bounds the probe only, **not** `fastembed`'s weights download — see the "Air-gapped run against an already-warm cache" paragraph of configuration.md. What a float timeout actually bounds in `httpx`, with the measurement: `docs/decisions.md`, the `lode-w5nr` entry. |

The **local** models — embedder, [reranker](#retrieval-and-ranking), [faithfulness NLI](#faithfulness-gate) — all run **in-process on the ONNX runtime via `fastembed`** (no model server/daemon, **not Ollama**). The **only** remote models are the enrichment + Q&A LLMs — Anthropic by default, or an OpenAI/Azure deployment under `llm_provider = "openai"` ([LLM provider seam](stack.md#llm-provider-seam-decided-lode-568v1)). See [stack.md](stack.md).

All three load through `fastembed`'s model-management path and cache their weights at the [model cache directory](#paths--locations), `$LODE_HOME/models/` — never `fastembed`'s own `tempfile.gettempdir()` default (`lode-gmo`).

These local ids/dim were pinned and **verified to load** on the `fastembed` ONNX runtime in `lode-txh.6` (`fastembed 0.8.0`); the spike's standing proof is `tests/test_models_smoke.py` (opt-in, `LODE_SMOKE_MODELS=1`, since loading downloads the models). Two spike findings shaped the pins: (1) `fastembed` does **not** ship the originally-assumed `bge-reranker-v2-m3`, so the reranker is `BAAI/bge-reranker-base` (the loadable bge-family cross-encoder); (2) `fastembed` ships **no dedicated NLI model**, so the NLI/entailment leg repurposes that same cross-encoder via `TextCrossEncoder` — confirming the docs' "bge-reranker repurposed" option and removing the need for a separate `optimum`/`onnxruntime` loader. The model + threshold remain [open tuning knobs](decisions/README.md), revisited against the eval harness.

**First run needs the network — make it explicit with `lode models pull` (`lode-og3`, rebuilding the bounced `lode-6qh`).** Inference itself is fully local (ONNX/CPU, no text leaves the box) — but on a cold cache, the *first* call to the embedder or the reranker/NLI cross-encoder downloads ~500MB of ONNX weights from HuggingFace, right in the middle of whatever you were doing (a `lode work` or `lode ask` run). `lode models pull` forces that download deliberately, up front, warming the models named by your **resolved** settings (`$LODE_HOME/config.toml` honored — the pinned defaults above only if you haven't overridden them):

```bash
lode models pull
```

It warms all three local models (the embedder, and the reranker/NLI cross-encoder — one download when, as by default, `rerank_model` and `entailment_model` are the same pinned id) into the same durable [model cache directory](#paths--locations) production reads from, and prints where the weights landed. Run it once after install (or after wiping `$LODE_HOME/models/`). After that, **retrieval** (`lode ask`, related-notes) is fully offline: a query-only embed never resolves an HF revision. **Indexing** (`lode work`) is not — it still makes one read-only HuggingFace metadata call **per process** to stamp the vector provenance it records (`model_revision`, below), even against a fully warm cache. A warm cannot prepay it: the resolved value is per-embedder, in-memory state nothing persists to disk, so a later `lode work` process's own embedder re-probes regardless (`lode-r4r2`). *Within* a process it is paid once and no more — `lode work` holds one embedder for its whole run, across every queued job and every poll pass ([storage.md](storage.md#the-async-work-queue), `lode-j5r2`). Set `HF_HUB_OFFLINE=1` (next paragraph) to skip that call outright instead of paying it every run.

**Air-gapped run against an already-warm cache:** set `HF_HUB_OFFLINE=1` to force `fastembed`'s own `local_files_only` path (`fastembed/common/model_management.py`), so a load never attempts a network call even to check for updates — a cold cache under this flag fails loudly instead of silently trying to phone home. The same flag also skips the indexing-side revision probe above (`lode.embedding.resolve_model_revision`), which records `model_revision = NULL` for those vectors instead — so an air-gapped indexing run makes no metadata call at all. Why lode short-circuits in its own code when `huggingface_hub` already refuses the call under this flag, with the measurement: `docs/decisions.md`, the `lode-r4r2` entry. This is `fastembed`'s env var, not a lode-specific knob; a first-class offline/air-gapped *mode* is out of scope here (`lode-6qh`) — this is just the escape hatch once the cache is already warm. **With `HF_HUB_OFFLINE` *unset* and the network black-holed, the *probe* no longer needs this flag to stay bounded:** it is timed via the [HF probe timeout](#models) knob above (default `5s`, `lode-w5nr`). **That bound covers the probe only, so it does not make this flag optional for air-gapped use.** The weights *load* is still untimed: `fastembed`'s `download_model` tries the cache with `local_files_only=True` first, but swallows any failure of that attempt (`except Exception: pass`) and falls through to an untimed `model_info` + `list_repo_tree` + `snapshot_download`, retried with backoff (`fastembed/common/model_management.py`). A cold, partial, or unverifiable cache therefore still blocks for minutes on a black-holed network, and `HF_HUB_OFFLINE=1` — which flips `local_files_only` on for the load itself — remains the only thing that bounds it.

**Failure surfaces as a clear message, not a traceback (`lode-96t`).** `lode models pull`'s whole job is to make the first-run network dependency explicit, so its own most likely failure paths — no network reachable, `HF_HUB_OFFLINE=1` set against a cold cache, or HuggingFace rate-limiting/erroring — each exit non-zero with a distinct, actionable message instead of a raw `fastembed`/`huggingface_hub` stack trace. This is deliberately **not** a blanket `except Exception`, which would just as readily mask a real defect as a network hiccup; it catches only the specific exception types those two libraries are verified to raise for these cases (`src/lode/cli/models.py`'s `_warm`), and lets anything else propagate. A bad `config.toml` gives the same clean stderr message + exit 1 every other command gives, not a traceback.

### Model provenance: download-control and mismatch-behavior (decided, lode-crh8.1)

`lode-crh8` (model provenance: pin, verify, and regenerate what lode embeds and answers with) named two orthogonal open axes for the **embedder** — the only local model whose output persists into the DB, per the epic's own DB-invalidation scoping — and both are now decided; the full write-up, with the schema shape and the reasoning, lives in [storage.md](storage.md#model-provenance-the-embedder-revision-manifest-decided-lode-crh81):

- **Download-control: DETECT, not PIN.** lode does not pre-materialize the embedder's weights at a pinned HuggingFace revision (achievable via `huggingface_hub.snapshot_download(revision=...)` + `fastembed`'s `specific_model_path`, but at the cost of lode owning the whole download path — bootstrap, offline fallback, partial-download recovery). Instead it takes the cheaper **read-only probe** — the same `huggingface_hub.model_info(repo).sha` lookup `fastembed`'s own loader already performs — and records what it resolves to. **Deferred, not rejected:** see the open-decision entry in [decisions.md](decisions/README.md) for the PIN revisit trigger.
- **Mismatch-behavior: WARN, never REFUSE, recorded PER-VECTOR.** A live-cache/manifest disagreement surfaces as a `lode status` warning (never a hard block on embed/enrich — REFUSE was rejected because it can brick normal operation on an innocent cache eviction) and is corrected by a deliberate regeneration run (`lode-g274.7`), never automatically. "Per-vector" turned out to be a one-field addition (`model_revision` alongside the `model` field the `embeddings` LanceDB table already carries per passage), not a new schema.
- **No separate manifest artifact.** "The manifest" is the aggregate of that per-vector data (`DISTINCT (model, model_revision)` across live `embeddings` rows), not a new committed file or table — see storage.md for why that's correct under a DETECT (not PIN) design, where the resolved revision is a per-installation fact, not something the source tree can assert once for every user. The **friendly model id** stays the only git-tracked build constant here (the `Embedding model` row above), unchanged by this decision.

This unblocks `lode-g274.4` (embedder manifest + `lode status` check) and `lode-g274.7` (re-embed/regenerate capability) to be scoped without further design questions, per `lode-crh8.1`'s acceptance criteria.

### Model provenance: the enrichment LLM (decided, lode-g274.5)

> **Update (lode-tmyq):** `enrichment_llm`'s default is now `claude-haiku-5-5`
> (`lode-ugj5`), a fixed ID with no dated-snapshot form, so the "a pin target
> *does* exist" observation below, and the `claude-haiku-4-5` default named in
> the "No attempt to pin" bullet, describe the *former* default. No pin target
> exists for the current default, so the open PIN-vs-DETECT question in
> [decisions.md](decisions/README.md) is moot for it (it still applies to a user who
> sets `enrichment_llm` back to the old model). The write-up below is left as
> written at decision time.

`lode-crh8`'s DB-invalidation scoping also covers the **enrichment LLM** (`enrichment_llm`, [Models](#models) above) — its output (tags, entities, summaries, inferred edges) persists into `annotations`/`edges` the same way the embedder's output persists into `embeddings`, so a silent model change is the same class of problem for enrichment as for embedding. Whether a given Anthropic model ID has a **dated-snapshot form** to pin against varies per model and shifts as the lineup changes — check the authoritative catalog (Anthropic's `GET /v1/models/{id}`, or the `claude-api` skill's model table) rather than inferring it from a sibling model or an earlier generation. `enrichment_llm`'s own default has one: `claude-haiku-4-5-20251001`, a distinct pinnable identifier alongside the bare `claude-haiku-4-5`. So a pin target *does* exist for the one model whose output persists into the DB, and whether to use it is an open question, deliberately not settled here — see [decisions.md](decisions/README.md) (`grep -rn "lode-sdjb" docs/`) for the tracking entry. lode pins nothing today regardless — the mechanism is record + detect:

- **Recorded per-row, already.** `annotations.model` (alongside `prompt_ver`) is populated from `settings.enrichment_llm.model` (the `ModelTier`'s bare model/deployment string, `lode-568v.2`) at every enrichment write (`src/lode/enrich.py::_write_enrichment`) — this predates this decision; it is the same per-row provenance shape [storage.md](storage.md#model-provenance-the-embedder-revision-manifest-decided-lode-crh81) records on `annotations` rows. The inferred **edges** a run also writes carry no `model` column of their own (`src/lode/schema.sql`), but a run writes its annotations and its edges from one `EnrichmentResult` under one model, so the `annotations` scan below captures which model produced a given run's edges too. No schema change and no new write path were needed here.
- **No separate manifest.** As with the embedder, "the manifest" is an aggregate read over existing rows, not a new artifact: a `DISTINCT model` scan over `annotations WHERE source = 'ai'` answers "what did the enrichment store actually get built with," and detects a mix (e.g. after a mid-corpus `enrichment_llm` config change) with no additional bookkeeping. That mix is exactly what makes drift **detectable** — the acceptance bar this ticket is scoped to — and correcting it (a targeted re-enrich) is tracked separately, `lode-14jr` (not `lode-g274.7`, which built strictly to its own embedder-only scope — see [storage.md](storage.md#re-embedding-the-corpus-deliberately-lode-g2747)).
- **No attempt to pin beyond the bare ID.** `enrichment_llm`'s default (`claude-haiku-4-5`, [Models](#models) above) stays a plain build/runtime knob, recorded as-is.
- **The Q&A models are explicitly out of scope.** `qa_llm` / `qa_think_harder_llm` run at answer time and persist nothing — a change alters synthesis going forward, never the stored DB — so they keep a recorded default only ([Models](#models) above) with no provenance or pinning machinery attached, mirroring the embedder-vs-reranker/NLI split above.

**`lode status`'s hint upgraded from "mixed" to "stale-vs-current-config" (decided, lode-o9k3) — replaces, not supplements.** `lode-14jr`'s first cut of the `lode status` hint fired only on the bullet above's literal `COUNT(DISTINCT model) > 1` read — "the store has 2+ distinct recorded models." That check missed the primary intended workflow: deliberately bumping `enrichment_llm` on a corpus that was uniformly enriched under the OLD model leaves exactly **one** distinct stored model, so the 2+-distinct read stayed `False` while `lode reenrich` (`storage.md`'s [Re-enriching the corpus deliberately](storage.md#re-enriching-the-corpus-deliberately-targeted-lode-14jr) section) would in fact re-enqueue the entire corpus — `lode status` said "No action needed" while there was a corpus-wide backlog of it. The fix is to fire the hint on the same **live-head-scoped, stale-vs-current-config** condition `lode reenrich` itself already acts on (any live, non-`no_egress` head with an `'ai'` annotation whose `model` differs from `enrichment_llm` *right now*), not on the raw distinct-count. Once scoped identically, "stale" is a strict superset of the old "mixed" condition — any corpus with 2+ distinct recorded models still has at least one that disagrees with whatever `enrichment_llm` is currently configured to, so the new check fires everywhere the old one did, plus the uniform-disagreement case it missed. That makes this a straight **replacement**, not an additional hint alongside it: `src/lode/cli/status.py`'s `_enrichment_model_stale` now reads the identical query `lode reenrich` force-enqueues from (`_stale_enrichment_heads`), so "status says clean" and "reenrich has work" cannot disagree by construction — a separately-maintained approximation was exactly how they drifted apart the first time.

### Thinking on the Q&A synthesis call (decided, lode-3dlt)

`lode-d1sr` pinned `thinking={"type": "disabled"}` unconditionally on the Q&A
`messages.parse` call (`AnthropicProvider.structured_call`, no `tool_name`) so
that Opus-5-and-later's thinking-on-by-default couldn't share
[`qa.MAX_TOKENS`](#models) with the claims response and truncate it. That value
turned out to be **not universally accepted**: it 400s on Fable-class models
(`claude-fable-5`, `claude-mythos-5`) at any effort level, and on Opus 5 itself
when paired with effort `xhigh`/`max` — both reachable the moment
`qa_llm` / `qa_think_harder_llm` (both `Kind.RUNTIME`) are overridden to such a
model, turning a previously-working config into an unhandled
`anthropic.BadRequestError` deep in the provider.

**Fixed by never sending `disabled` at all** — `thinking` is now omitted
entirely on that branch, for every model, with no model-family predicate.
This is not just the simplest option (of the four considered — a
model→capability predicate, a config-load validation that blocks Fable-class
outright, and a catch-and-retry-without-the-param loop — see lode-3dlt's own
description for why each was passed over): disabling thinking is the
*disfavoured* setting on Opus 5 even where it's legal, so omitting it is also
the behaviorally better choice, not merely a workaround. `qa.MAX_TOKENS` was
raised `4096 -> 8192` to give the now-possible adaptive thinking room to share
the budget with the claims response — headroom, not a hard truncation
guarantee. Net effect: **Sonnet 4.6** (`qa_llm` default) is unaffected, since
it runs no thinking when the parameter is omitted (matching pre-`lode-d1sr`
behavior exactly); **Opus 5** (`qa_think_harder_llm` default) now runs adaptive
thinking instead of disabled thinking, a deliberate change; **Fable-class**
overrides now work.

**The enrichment forced-tool-use branch needed no code change to avoid the
400** — it has never sent `thinking` at all (`lode-d1sr` never touched it),
so it already follows the same "never explicitly disable" rule and cannot hit
this 400. The separate risk named at the time — a `Kind.RUNTIME` override of
`enrichment_llm` to a thinking-capable model sharing its own (smaller,
unraised) `max_tokens=1024` between thinking and the forced tool-call JSON —
was then unreachable and tracked as a follow-up; it is now closed, see
[below](#enrichment_llm-max_tokens-headroom-for-a-thinking-capable-override-decided-lode-jgus).

### Q&A call timeout split from `llm_call_timeout_s` (decided, lode-wfyx)

> **Update (lode-7y6s):** `llm_call_timeout_s`, the knob this section is
> about, was subsequently renamed `enrich_call_timeout_s` — once this split
> landed, the general name covered only the enrichment call sites, and that
> mismatch is a real footgun (raising `llm_call_timeout_s` to fix a slow
> `lode ask` silently does nothing). The write-up below is left as written
> at decision time; read `llm_call_timeout_s` throughout it as
> `enrich_call_timeout_s`.

> **Update (lode-188q, decided lode-9i6y, 2026-11-17):** `qa_call_timeout_s`
> **stays 300s**, but it is no longer justified by the SDK-estimate derivation
> below; it is justified by a live measurement. Read decision (1)'s "derived,
> not measured" and every figure below that comes from the SDK's ~35.6 tok/s
> model (the ~230s expectation, the ~562s override example) as decision-time
> history. Why it was reopened: `lode-ugj5` raised `qa.MAX_TOKENS` 8192 →
> 10752, and that same model puts a full-cap response at ~302s, i.e. no
> headroom under 300s. The maintainer chose to measure first (2026-11-16),
> then to keep 300s (2026-11-17).
>
> **Measurement** (anthropic SDK **1.4.0** — the derivation below is pinned to
> 0.117.1, and `_calculate_nonstreaming_timeout`'s 3600s-per-128000-tokens
> model is unchanged in 1.4.0; golden set of 33 questions x 1 rep per cell,
> four cells run concurrently; timeout raised to 590s for the run so slow
> calls were seen uncensored; real Q&A path through `cited_answer.ask`, SDK
> client instrumented):
>
> - Sonnet 5.5, default effort, no tools: call wall p50 3.0s / p95 4.8s / max
>   6.9s; output tokens p50 258 / p95 648 / max 1075.
> - Sonnet 5.5, tools on (fetch only; 145 calls, 79 `tool_use`): call p50 2.1s
>   / p95 4.9s / max 7.6s; LLM time per run p50 10.1s / p95 18.9s / max 22.8s;
>   calls per run p50 4 / max 9; max output tokens 1123.
> - Opus 5.5, effort=high, no tools: call p50 4.2s / p95 6.7s / max 9.3s;
>   output tokens p50 421 / p95 822 / max 1163.
> - Opus 5.5, high, tools on (70 calls, 4 `tool_use`): call p50 4.3s / p95 9.4s
>   / max 11.5s; LLM time per run p50 8.7s / p95 16.2s / max 21.4s; max output
>   tokens 1333.
> - Observed speed on calls with >= 500 output tokens: Sonnet p5 113-132 tok/s
>   (p50 125-149), Opus p5 101-107 tok/s (p50 114-117); the SDK model assumes
>   35.6. Projected full 10752-token call at p5 speed: Sonnet 82-95s, Opus
>   101-106s, so 300s has roughly 3x headroom over **one** full-cap call.
> - 0 of 281 calls came within 20% of 300s; 0 retries, 0 errors; stop_reason
>   was only `end_turn` or `tool_use`, never `max_tokens`.
>
> **Limits of the measurement:** no call exceeded ~12% of the cap (the largest
> was 1333 of 10752 output tokens), so the full-cap figure is an extrapolation
> from short outputs, not an observation; n=33 per cell, single rep, one time
> of day. The ~3x figure is for one call, while `qa_call_timeout_s` is a
> per-run budget ([Models](#models) above): a tools-on run of several near-cap
> turns could still exhaust it, and no such run was exercised, which is why
> lowering the bound was considered and not taken. The
> "raise `qa_call_timeout_s` alongside any `max_tokens` override" coupling
> warning below is kept: it still holds for large overrides. At the measured
> Opus p5 speed its 20000-token example projects to roughly 190-200s for one
> call rather than ~562s, but two such turns in one tools-on run exceed 300s.

`lode-3dlt` (see [above](#thinking-on-the-qa-synthesis-call-decided-lode-3dlt)) raised
`qa.MAX_TOKENS` 4096 → 8192 and stopped disabling thinking on the Q&A
`messages.parse` branch, which lets Opus 5 (`qa_think_harder_llm` default) run
adaptive thinking it previously never did. That pushes wall-clock on the
think-harder path up in two ways at once, and `llm_call_timeout_s` (120s) —
the *actual* bound on this call, since the Anthropic SDK's own non-streaming
timeout guard is skipped outright whenever an explicit `timeout` is passed,
which the provider seam always does — was left unchanged. Generating up to
8192 tokens of thinking+answer on Opus 5 can plausibly exceed 120s, so the
realistic new failure mode on that path is `anthropic.APITimeoutError`, not
truncation.

**Three decisions (human, 2026-07-28):**

1. **No p95 measurement — declined deliberately, not skipped for lack of
   capability.** The ticket's original acceptance criteria required this
   decision be backed by a measured p95 latency of the think-harder call at
   `MAX_TOKENS=8192`. That bar is withdrawn by the human, knowingly: live API
   access was available at decision time, and running the benchmark was
   judged not worth the spend, not impossible. The value below is **derived,
   not measured** — cite it that way everywhere, and link back here for the
   derivation rather than restating the numbers.

2. **The knob is split, not raised in place.** `llm_call_timeout_s` used to
   reach four call sites — the Q&A synthesis call (`qa.py`) and all three
   enrichment call sites (`enrich.py`'s immediate call, batch submit, batch
   poll). Q&A is a foreground TUI call on Opus 5 with adaptive thinking and up
   to 8192 output tokens; enrichment is background work with a different
   latency profile entirely. Raising the shared knob to cover the first would
   silently loosen hang-detection on the second — a regression disguised as a
   fix, and correct regardless of what any p95 would have said. The Q&A
   synthesis call now reads its own `qa_call_timeout_s` ([Models](#models)
   above), wired only to `qa.py`'s `structured_call`; `llm_call_timeout_s` is
   untouched and still governs all three `enrich.py` sites exactly as before.

   `qa_call_timeout_s` defaults to **300s**, derived — not measured — from the
   pinned SDK's own model of how long this call should take.
   `_calculate_nonstreaming_timeout` (`anthropic` 0.117.1) prices generation at
   3600s per 128000 output tokens (~35.6 tok/s), which puts the SDK's own
   *expected* wall-clock for a full `MAX_TOKENS`=8192 response at **~230s** —
   already ~1.9x the old 120s. 300s is that ~230s expectation plus ~30%
   headroom, rounded.

   Two things ~230s is **not**, checked against the installed SDK: it is not a
   timeout the SDK would ever apply, and clearing it does not mean lode stops
   tripping before the SDK would consider the request unreasonable.
   `_calculate_nonstreaming_timeout` returns a **flat** `Timeout(600,
   connect=5.0)` and never a per-token value; the ~230s figure is an internal
   estimate it compares against its own 600s `default_time`, raising
   "Streaming is required for operations that may take longer than 10 minutes"
   only above that. So the SDK's actual refusal line is `max_tokens` > ~21333
   — the same ~21K figure `qa.MAX_TOKENS`'s note already carries — and at 8192
   the SDK finds the request entirely reasonable, with 600s the bound it would
   apply. 300s is therefore deliberately **tighter** than the SDK's own, not
   looser: it tracks the SDK's expected-duration model, not its refusal
   threshold. Moving it to 600s would match the SDK exactly, at the cost of
   doubling the worst case in the flagged risk below — a trade not taken here.

   **The derivation is against the *default* cap, and one legal config line
   invalidates it.** What `qa.py` actually sends is
   `ModelTier.resolve_max_tokens(MAX_TOKENS)` (`lode-d70n`) — a per-tier
   `max_tokens` override in the same [Models](#models) table above wins over
   the 8192 this 300s was derived from, and is validated only `gt=0`. Set
   `qa_think_harder_llm = {model = "claude-opus-5", max_tokens = 20000}` —
   still under the SDK's ~21333 refusal line — and the SDK's own expected
   wall-clock becomes ~562s against a 300s bound, i.e. `APITimeoutError`
   becomes the *expected* outcome of every think-harder ask rather than an
   exceptional one, three attempts deep. **Raise `qa_call_timeout_s` alongside
   any `max_tokens` override** — the two knobs are coupled and nothing
   enforces it.

3. **SDK retry-on-timeout left at the default (`max_retries=2`), not capped
   for this path.** Transient-blip self-healing was judged worth the
   worst-case wall clock.

**Flagged risk, surfaced at decision time and not overridden — recorded so
it isn't rediscovered as a surprise.** (2) and (3) together mean a single Q&A
call can retry twice at up to 300s each: **worst case ~900s (~15 minutes)**
on a foreground TUI call, with no intermediate feedback before an error
surfaces. `lode.progress.op_progress` — the heartbeat mechanism `lode work`
already uses for exactly this kind of "long, maybe-stuck" visibility
([Async work queue](#async-work-queue) above) — is **not** wired into the
Q&A call today.

**That worst case lands on *both* Q&A tiers, not just the one the derivation
argues from.** The reasoning above is entirely about `qa_think_harder_llm`
(Opus 5, adaptive thinking, 8192 tokens), but `qa_call_timeout_s` bounds the
single Q&A call site, so the default `qa_llm` tier moves with it. Sonnet 4.6
does *not* think when `thinking` is omitted — it gained nothing from
`lode-3dlt` — yet a wedged default `lode ask` now sits 300s instead of 120s
per attempt, ~900s instead of ~360s across retries. That is the same
"silently loosen hang-detection on a path that didn't need it" the split
refuses to do to enrichment, applied one level down; it is accepted here
rather than split a third time, but it is a cost of this decision and not an
edge case. If it bites, the lever is a per-tier bound, not a lower shared one.
If the 15-minute silent worst case proves unacceptable in
practice, the cheapest levers, in rough order, are: cap retries on the Q&A
path only (declined here), lower `qa_call_timeout_s`, or wire `op_progress`
around the Q&A call. None of those is done by this decision — it is left as
a known, accepted trade-off, not a follow-up ticket.

### enrichment_llm max_tokens headroom for a thinking-capable override (decided, lode-jgus)

> **Update (lode-ni7p):** enrichment no longer forces a tool, so the "forced-tool-use
> branch" below is now the immediate (`messages.create` since `lode-pdss`, `messages.parse`
> before it) / batch `output_config.format` route, and
> Haiku 5.5 (the default) shares `enrich.MAX_TOKENS` with adaptive thinking too — the
> forced `tool_choice` that made it skip thinking is gone. The constant is unchanged
> (3072); a default-tier response that spends it all on thinking surfaces as the same
> `LLMProviderError` / per-item `errored` `BatchResult` described here. Whether 3072 —
> derived for a thinking-capable *override*, never measured against the default tier
> thinking — and an unset `reasoning_effort` are still the right defaults is an open
> decision, `lode-ychx`.

> **Update (lode-9xsp, lode-ychx maintainer ruling 2026-11-18) -- supersedes the
> "constant unchanged" note above by appending:** `enrich.MAX_TOKENS` is now **6144**
> (3072 was sized for payload headroom, never for default-tier thinking; a heavy
> note overflowing it retries identically to dead-letter), **and**
> `enrichment_llm` defaults to `reasoning_effort="low"` (Anthropic's recommended lever
> for short-output Haiku routes) on both the immediate and batch routes. Both stay
> runtime-overridable (`enrichment_llm.max_tokens`, `enrichment_llm.reasoning_effort`);
> a user-set tier replaces the default whole, so it never inherits `low`, and `thinking`
> is still never sent (`lode-3dlt`). **Measurement was deliberately skipped** for now;
> the thinking+output token, truncation, latency and empty-`{}` rates on real notes
> are a deferred follow-up needing maintainer credentials (`lode-qcth`).

> **Update (lode-qcth, measured 2026-11-21) -- the deferred measurement, appended:** 30
> immediate-route enrich calls (`enrich._call_haiku`, the default `claude-haiku-5-5` tier,
> `reasoning_effort="low"`, `enrich.MAX_TOKENS` = 6144) against a scratch `LODE_HOME`.
> `_call_haiku` returns only the parsed result, so token usage, `stop_reason` and latency
> were captured outside it, by a harness that is not in the repo.
> Sample: the 6 non-URL notes in the maintainer's DB (502-14,903 chars, three of them
> over 10,000), 3 calls each = 18, plus 12 single calls on passages cut from this repo's
> design docs (300-16,000 chars) as a proxy for more long text. **Only 6 real notes
> existed**, short of the approved 30-50, so the proxy passages fill the call count; the
> real-note evidence is thin. Results (`usage.output_tokens`, which counts thinking plus
> the JSON): **0 of 30 truncated** (every `stop_reason` was `end_turn`), **0 of 30
> empty-`{}`**, output tokens min 241 / median 469 / max 667, latency min 0.95 s /
> median 3.0 s / p90 4.3 s / max 7.4 s (that and a 6.8 s call were on short inputs),
> input tokens 1,467-8,710. Totals consumed: 14,033 output and 128,053 input tokens.
> No response carried a thinking block at `low`. Output tokens do not grow with note
> length, so 6144 has roughly 9x headroom on this sample. 30 calls cannot bound the
> truncation or empty-`{}` rate below about 10% at 95% confidence, and that floor
> assumes 30 independent calls: these are 18 distinct texts, 6 of them real notes, so
> on real notes alone it is looser still (about 40%, counting each note once).
> Batch-route (`submit_enrich_batch`) was not measured.

> **Update (lode-eadh, measured 2026-11-21) -- the batch route, appended:** 51 enrich
> requests in one Anthropic Batches submission (batch `msgbatch_01SbMB1FnVsMDTLB7Q7DXRtM`),
> built by `enrich._build_batch_request` and submitted by `AnthropicProvider.submit_batch`
> (the production wire shape), default `claude-haiku-5-5` tier, default
> `reasoning_effort="low"`, `enrich.MAX_TOKENS` = 6144, current trunk (after `lode-4wgq`),
> against a scratch `LODE_HOME`. Per-call `usage.output_tokens` and `stop_reason` were read
> from the raw Batches results by `scripts/measure_enrich_batch.py`, which is in the repo
> (`BatchResult` drops both fields).
> Sample: every live version row in the maintainer's DB, which is 13 versions of 9 notes
> (84-14,903 chars, three over 10,000; none `no_egress`, none deleted), 3 requests each =
> 39, plus 12 passages cut from this repo's design docs (300-12,772 chars, three of them
> over 10,000) as a proxy for more long text. The script as run selected version rows, not
> each note's head, so 4 of the 13 are superseded earlier versions of 2 notes (one note
> sent 4 versions, another 2). The 9 notes are the 6 non-URL notes `lode-qcth` used plus 3
> whose bodies contain a URL; the script sends a body as text and fetches nothing.
> Results: **51 of 51 succeeded; 0 truncated** (every `stop_reason` was `end_turn`);
> **0 empty-`{}`**; **0 thinking blocks**. Output tokens (thinking plus JSON) min 217 /
> median 393 / max 706 (the 39 real-note requests: 217 / 392 / 706; the 27 of those on
> head versions: 217 / 455 / 706; proxy passages: 293 / 405 / 552), total 21,240; input
> tokens 1,383-8,710, total 167,401. Max 706 against 6144 is roughly 8.7x headroom, in
> line with the immediate route's 667 (`lode-qcth`): the batch route does not behave
> differently at this cap. The same caveat applies: 51 requests cannot bound the
> truncation or empty-`{}` rate below about 6% at 95% confidence (one-sided exact binomial
> with zero events, 1 - 0.05^(1/n)), and that floor assumes 51 independent requests. The
> real-note requests cover 9 distinct notes, so counting each note once the bound is
> about 28%. The script in the repo is not byte-for-byte the one that ran: review changed
> it to select each live note's head version (27 real-note requests on the same DB, not
> 39), to redact the proxy passages as well, and to refuse `~/.lode` however `LODE_HOME`
> spells it (an unexpanded `~` included). How a result is counted is unchanged.
> `enrich.MAX_TOKENS`'s comment is unchanged: its claim that the cap is the only bound on
> a batch item is about the mechanism, which this finding does not alter.

`lode-3dlt` named a real but then-unreachable risk on the enrichment
forced-tool-use branch of `AnthropicProvider.structured_call` (`enrichment_llm`,
[Models](#models) above): that branch never sends `thinking` at all — a
property of the *default* tier (Haiku 4.5 predates thinking-on-by-default),
not of forced tool use itself, since a forced `tool_choice` on the
first-party Claude API does not preclude thinking (only Amazon Bedrock
requires pairing it with an explicit `disabled`). A `Kind.RUNTIME` override
of `enrichment_llm` to a thinking-capable model (Opus 5, Sonnet 5,
Fable-class) therefore runs adaptive thinking on this call too, sharing the
same `max_tokens` budget between thinking and the forced tool-call JSON — the
identical truncation hazard `lode-3dlt`'s Q&A fix exists to avoid, on a path
that predates thinking, so nobody had sized headroom for it: the
immediate/batch enrichment calls both sent a hardcoded `max_tokens = 1024`.

**Fixed the same way `qa.MAX_TOKENS` was** — a new named constant,
`enrich.MAX_TOKENS`, replaces the two identical inline `1024` literals in
`_call_haiku` and `_build_batch_request` (which must stay byte-for-byte equal
per `lode-568v.2`'s wire-equivalence bar), raised `1024 -> 2048`: headroom
for adaptive thinking to share the budget with the tool-call payload, not a
hard truncation guarantee.

**The two routes are bounded differently, and that matters for which failure
mode to expect.** Neither is bounded by the Anthropic SDK's non-streaming
timeout guard — that guard is skipped outright whenever an explicit `timeout`
is passed, and the provider seam always passes one. Beyond that they diverge:
the *immediate* call passes [`enrich_call_timeout_s`](#async-work-queue) (120s) —
the Q&A path no longer does, having split off onto `qa_call_timeout_s`
(`lode-wfyx`) — so a runaway thinking budget there tends to surface as a
timeout before it exhausts the cap. The *batch* call has no
equivalent bound — a `BatchRequest` carries no per-item timeout (the `timeout_s`
on `submit_batch`/`collect_batch` bounds only their own HTTP calls) and
generation runs server-side — so `enrich.MAX_TOKENS` is the only thing bounding
a batch item, and **truncation, not a timeout, is the realistic failure mode
there**. That is the route the raised ceiling has to actually be sufficient for.

The raised cap is headroom, not a guarantee, so `AnthropicProvider` also
*handles* running out of it on both routes. A response that spends its whole
budget inside thinking carries no `tool_use` block at all. On the immediate
route that previously escaped as a raw `StopIteration` from an unguarded
`next(...)` — the identical failure shape (and identical fix) as the
`messages.parse` branch's "no text block" guard `lode-3dlt` added; it now
raises `LLMProviderError`. On the batch route `collect_batch` already caught
it, degrading the one item to an `errored` `BatchResult` rather than failing
the whole collection — correct, but its message named nothing, so the same
raise that makes this reachable there also made it undiagnosable; it now
carries the model and `stop_reason` the immediate branch reports.

No config-load validation, model→capability predicate, or different
mitigation was chosen — same rationale `lode-3dlt` gave for the Q&A branch:
raising the cap is the simplest option, needs no new capability-detection
surface, and works on every model regardless of whether it thinks.

**A fourth option — make the budget itself a knob — was considered during
technical review and deferred at the time (`lode-d70n`), and is now decided;**
see [below](#per-tier-max_tokens-override-decided-lode-d70n).

### Per-tier `max_tokens` override (decided, lode-d70n)

The gap the section above named: `enrichment_llm` / `qa_llm` /
`qa_think_harder_llm` are all `Kind.RUNTIME`, so a user can point any of them
at a model whose output-budget needs differ substantially, but the budgets
were source constants (`qa.MAX_TOKENS` = 8192, `enrich.MAX_TOKENS` = 2048) —
they could change the model and had no way to change the budget to match.
Sharpest on the enrichment **batch** route, for the bounding reason the
section above establishes: that cap is the only thing bounding a batch item,
so truncation is the realistic failure mode there, and it was precisely the
route with no user-side escape hatch — a clean, well-named
`LLMProviderError`, and no way to act on it except editing source.

**Decided yes, on `ModelTier`, both tiers.** `ModelTier` gained an optional
third field, `max_tokens: int | None = None` (validated `> 0` when set) —
back-compat by construction, the same way the existing bare-TOML-string
coercion already gives every field a default: an unset `max_tokens` (every
`config.toml` written before this ticket, and every tier that doesn't name
it going forward) falls back to the call site's own source constant exactly
as before, so nothing changes for a config that doesn't opt in. `ModelTier`
was the natural home because it already pairs `(model, reasoning_effort)`
precisely because those co-vary per surface; `max_tokens` co-varies with the
same choice, so a `Kind.RUNTIME` override that changes the model can change
the budget alongside it in the same TOML table.

**Wiring, symmetric across both tiers and both enrichment routes.** The
fallback lives on `ModelTier` itself (`resolve_max_tokens(default)`), so the
Q&A call and both enrichment routes share one definition of "unset means the
call site's own constant" rather than each re-deriving it — the same
byte-for-byte-equivalence bar `enrich.MAX_TOKENS` is itself pinned by
(`lode-568v.2`), which a per-route copy of the rule would put at risk.
Neither `qa.MAX_TOKENS` nor `enrich.MAX_TOKENS` was removed — they stay the
documented default headroom value (see their own sections above); the tier
field only ever *overrides*, never replaces, them.

**No floor beyond "positive integer," and no cap.** A user who sets
`max_tokens` too low reproduces the same truncation symptom the source
constants already guard against (`LLMProviderError` naming the model and
`stop_reason`) — that is the explicit tradeoff an override makes, not a new
failure mode this ticket introduces. `lode config` and the TUI `ConfigScreen`
render it alongside `reasoning_effort` when set (e.g. `claude-opus-5
(effort=high, max_tokens=4096)`), via the same `knob_rows` `ModelTier`
rendering `reasoning_effort` already used — extended, not duplicated.

### enrichment_llm refuses models that reject a forced `tool_choice` (decided, lode-eidi; removed by lode-ni7p)

> **Update (lode-ni7p): removed.** Enrichment — the immediate route
> (`structured_call`) and the batch route (`submit_batch`/`collect_batch`) —
> now sends `output_config.format` structured output, as Q&A's final turn has
> since [`lode-ugj5`](#default-llm-tiers-moved-to-the-55-generation-decided-lode-ugj5),
> and makes **no forced `tool_choice` request at all**. So an `enrichment_llm`
> override to any model — including the six that 400 on a forced `tool_choice`
> (Sonnet 5.5, Opus 5.5, Fable 5.1 / 5.2, Mythos 5.1 / 5.2) — works.
> `llm_provider.FORCED_TOOL_CHOICE_REJECTING_MODELS` and the `Settings`
> config-load validator that read it are deleted. The narrow exception to
> `lode-3dlt`'s "no model→capability prediction" rule that this section recorded
> is gone with them: the hand-kept list that lagged releases no longer exists.
>
> Consequences. The batch decode path now reads the first `text` content
> block as JSON (`json.loads`) instead of a `tool_use` block's `input`; a message
> cut off at `max_tokens` or declined (`refusal`) degrades that one item to an
> `errored` `BatchResult` without its text being read, like the no-text-block
> case ([stack.md](stack.md#error-contract--diagnosability-over-genericness)
> owns the inventory). A batch submitted by the previous, forced-tool code and
> collected after an upgrade carries `tool_use` blocks only, so its items report
> "no text block" and are retried once under the new shape. The constraint on
> `enrichment_llm` is now the reverse one: the model must support structured
> outputs (every current model does, per Anthropic's supported-model list —
> not live-probed here); one that does not fails at the seam as an
> `LLMProviderError`. And Haiku 5.5, which skipped thinking under a forced
> `tool_choice`, now thinks adaptively on enrichment like every other tier, so
> `enrich.MAX_TOKENS` (3072) is shared between thinking and the JSON payload on
> the default tier too — see
> [the headroom section](#enrichment_llm-max_tokens-headroom-for-a-thinking-capable-override-decided-lode-jgus).

The original decision, kept for the record: `Settings` refused, at config load,
an `enrichment_llm` whose model was in the hand-kept
`FORCED_TOOL_CHOICE_REJECTING_MODELS` (exact match, anthropic provider only),
because a forced-`tool_choice` 400 failed every call and a batch only failed at
collect time after its handle was persisted. Routing enrichment through
`output_config.format` was passed over then as out of scope; `lode-ni7p` did it.

### `reasoning_effort` wired to `output_config.effort` (decided, lode-wnz1)

A `ModelTier`'s `reasoning_effort` reaches Anthropic as `output_config.effort`
(`low`/`medium`/`high`/`xhigh`/`max` — GA since the 4.6 generation, `xhigh`
added on Opus 4.7) on every wire mechanism `AnthropicProvider` has: `structured_call`
(`messages.create` with `output_config.format`, `messages.parse` until `lode-pdss`;
enrichment used a forced-tool-use branch until `lode-ni7p`) and
`submit_batch`. Left unset — which is
every tier's default, and what a bare-string `enrichment_llm = "…"` coerces to
— the parameter is **omitted** from the request rather than sent as `null`. A
value outside the legal five raises `LLMProviderError` before any request is
sent, instead of being silently dropped.

**Caveat: the check is on the value, not on the value/model pairing — but an
unsupported pairing now fails clean, not raw (decided, lode-90o7).** Effort is
not accepted by every model — it errors outright on Haiku 4.5 and Sonnet 4.5,
and `xhigh`/`max` do not exist on the 4.6 generation. All three tiers are
`Kind.RUNTIME` and two default to affected models (`enrichment_llm` = Haiku
4.5, `qa_llm` = Sonnet 4.6), so setting `reasoning_effort` on a tier whose
model does not support the level you ask for still reaches the API and gets
rejected. A model→capability predicate to predict this ahead of time was
deliberately rejected again as a moving target (lode-3dlt's option 1,
reaffirmed by lode-90o7) — **set `reasoning_effort` only alongside a model
that supports it** is still the operative guidance. What changed: a request
the API *rejects* now surfaces as `LLMProviderError`, status code and request
id preserved, on both providers — `AnthropicProvider` gained that wrap at its
three request-submitting call sites, and `OpenAIProvider` already had it. (A
*timeout* is not a rejected request and is not covered: `anthropic`'s
non-status errors still surface raw — see `qa.MAX_TOKENS`.) `OpenAIProvider`
also gained the pre-flight *value* check `AnthropicProvider` already had; its
legal set is `none`/`minimal`/`low`/`medium`/`high`/`xhigh`/`max`, derived
from the installed SDK's own `Reasoning.effort` Literal rather than
hand-typed.

**`reasoning_effort` value is also validated at config load (decided, lode-tvps).**
lode-90o7 left the effort *value* check at the provider seam only — on the
first API call, not when `config.toml` is parsed — so a plain typo
(`reasoning_effort = "LOW"`) started clean but failed at first use; on the
enrichment path that failure was then classified as *transient* by
`worker.run_one`, charging an attempt, backing off, and dead-lettering the
job after `retry_max_attempts` rather than refusing to start. A `Settings`
`@model_validator(mode="after")` now checks **every `ModelTier` knob's**
`reasoning_effort` against the legal set for the configured `llm_provider` at
construction time, naming the offending tier and that set on failure. Since
every CLI entry point and the TUI resolve settings through `load_settings()`,
that surfaces as a one-line `invalid config file …` on stderr and exit 1
before any work starts. Legality is always relative to the *configured*
provider: a value legal only under the *other* one (e.g. `minimal`,
OpenAI-only) is rejected exactly like an outright typo. The provider-seam
value checks stay in place unchanged — they remain the guard for programmatic
callers that construct a provider directly, bypassing `Settings`. Still
deliberately unpredicted: the value/model *pairing* (lode-3dlt option 1,
reaffirmed by lode-90o7) — the load-time check reads the effort value against
the provider's legal set, never against what the tier's specific `model`
supports.

**Interaction with the `thinking`-omission decision above: not reachable.**
Opus 5 rejects `thinking={"type": "disabled"}` paired with effort
`xhigh`/`max` (400) — the same family of incompatibility lode-3dlt exists to
dodge. Since lode-3dlt omits `thinking` entirely on every branch and this
change only adds `effort` alongside that omission, the combination cannot
occur; the `AnthropicProvider` docstring carries a standing note against
reintroducing an explicit `disabled`.

### Default LLM tiers moved to the 5.5 generation (decided, lode-ugj5)

`enrichment_llm` / `qa_llm` / `qa_think_harder_llm` now default to
`claude-haiku-5-5` / `claude-sonnet-5-5` / `claude-opus-5-5` (list price per Mtok in/out:
0.10/0.50, 2/10, 4/20). Not a string swap; the API-surface facts below were verified against
the current Anthropic docs **and live API probes** before building (`lode-ugj5`'s ticket notes
carry the sources). The older decision sections above are left as written at decision time.

- **Forced `tool_choice` (`any`/`tool`) 400s on Sonnet 5.5 and Opus 5.5; Haiku 5.5 accepts it.**
  The enrichment path (forced tool-use in `structured_call`, and the batch path's
  `tool_choice` in `submit_batch`) was reachable only from `enrich.py`, i.e. the Haiku tier, and
  was left unchanged here; `lode-ni7p` later moved it to `output_config.format` too. The Q&A final turn of `run_tool_turns` used to reuse the forced helper; it now
  uses `output_config.format` structured output via `messages.parse` (`messages.create` since
  `lode-pdss`) — the same mechanism as
  the single-shot Q&A branch — with the tool definitions kept and `tool_choice` `none` (the
  history carries `tool_use`/`tool_result` blocks). Verified live that `output_config.format`
  works over tool-result history on both Q&A models. `strict: true` stays off (`lode-568v.3`).
- **`thinking: {"type": "disabled"}` 400s on both Q&A models** — already never sent
  (`lode-3dlt`). Sonnet 5.5 and Haiku 5.5 now think adaptively by default (Sonnet 4.6 and
  Haiku 4.5 did not), so the default `qa_llm` tier now runs adaptive thinking like the
  think-harder tier, and the `qa_call_timeout_s` accepted-cost note above applies to it as
  designed rather than as a side effect. On Haiku 5.5 a forced `tool_choice` skips thinking
  (the response starts with the tool call), so the enrichment default spends its budget on the
  tool JSON only.
- **Default effort differs by model:** Opus 5.5 and Haiku 5.5 default to `medium`, Sonnet 5.5 to
  `high`. `qa_llm` stays unset (`None`) and `enrichment_llm` defaults to `low` (`lode-9xsp`); set
  `reasoning_effort` to pin a level. `qa_think_harder_llm` is **pinned to `high`** (decided,
  `lode-9ytb`) to preserve what Opus 5 ran at and to keep it a step up from the default tier;
  `xhigh` was not chosen (no evidence `high` falls short). A user's `config.toml` override
  replaces the whole tier as before, so the pin does not carry over: an override naming only
  `model` (a bare string included, even one restating `claude-opus-5-5`) runs at that model's own
  API default — restate `reasoning_effort` in the table to keep it. Inheriting it instead would
  send `effort` to an override model that rejects it. `effort` is valid on Haiku 5.5, so the
  "effort errors on the enrichment tier" caveats above describe only the old Haiku 4.5 override,
  not the default.
- **Tokenizer:** Haiku 5.5 and Sonnet 5.5 produce ~30% more tokens than Haiku 4.5 / Sonnet 4.6
  for the same text (Opus 5.5 shares Opus 5's tokenizer). `enrich.MAX_TOKENS` 2048 → 3072 and
  `qa.MAX_TOKENS` 8192 → 10752 (~×1.3). The per-tier `max_tokens` override is unchanged.
- **`qa_call_timeout_s` stays 300s, which is no longer the margin its derivation describes.**
  The [`lode-wfyx` write-up](#qa-call-timeout-split-from-llm_call_timeout_s-decided-lode-wfyx)
  put a full 8192-token response at ~230s by the SDK's own model and added ~30% headroom; the
  same model puts a full 10752-token response at ~302s, so at the default cap the headroom is
  gone — the coupling that write-up warns about for a `max_tokens` override, now true of the
  default. The bound is a human-decided value traded against the retry worst case, so it is
  not re-derived here; whether to raise it is open (`lode-9i6y`).
  **Update (lode-188q, 2026-11-17):** decided on `lode-9i6y` — 300s is kept, and the headroom
  is gone only on paper: a live measurement found the real tiers several times faster than the
  SDK model, leaving roughly 3x headroom over one full-cap call. 300s now rests on that
  measurement, not on the SDK estimate; figures and limits are in that write-up's Update note.
- **Enrichment provenance.** `claude-haiku-5-5` is a fixed ID with no dated-snapshot form, so
  the "a pin target *does* exist" observation in
  [Model provenance](#model-provenance-the-enrichment-llm-decided-lode-g2745) describes the
  former default (corrected there by an Update note, `lode-tmyq`). Record + detect is unchanged, and it
  fires on upgrade: a corpus enriched under `claude-haiku-4-5` now disagrees with the
  configured default, so `lode status` reports stale enrichment annotations until
  `lode reenrich` is run or `enrichment_llm` is set back.

## `LODE_DOCS_NITS_THRESHOLD` — docs-nits batch-worth-building gate (lode-z1n5)

An env var, set the same way as `LODE_CODE_MAX_CONCURRENT_AGENTS` (a shell export, or
`.claude/settings.local.json`'s `"env"` block) — CLAUDE.md routes tunables to this file, so the knob
lives here even though `LODE_CODE_MAX_CONCURRENT_AGENTS` itself is documented in
[`docs/agents-workflow.md`](agents-workflow.md), not here; that file is a precedent for the mechanism,
not for the location.

`scripts/docs-nits-threshold-gate.sh` reads it (default **3**) to decide whether `/code`'s auto-select
should build a docs-nits collector ticket yet: `SKIP` while the collector's own `^NIT` note count is
below the threshold, `BUILD` once it meets or exceeds it. The count comes from
`scripts/bd-docs-nit.sh count`'s own `^NIT` line count for that one ticket — a **rough batch-size
signal**, not an exact nit tally (an addendum line, e.g. `NIT 3 addendum`, counts as its own row). Do
not add a second parser for a more precise count; the roughness is accepted, per
[`docs/agents-workflow.md`](agents-workflow.md#wording-only-doc-nits-go-to-the-docs-nits-collector-lode-t551).

## Lock-refresh release-age cooldown (`COOLDOWN` in `scripts/update-deps.sh`, lode-3s4d)

Not a `config.toml` knob: a shell variable at the top of `scripts/update-deps.sh`, default
**`7 days`**. The script's two upgrade modes (whole-set and `--package NAME`) pass it as
`uv lock --exclude-newer "7 days"`, so a release published less than that long ago is not taken
and a release pulled or found malicious inside the window never reaches `uv.lock`. Change the
value by editing that variable. `--reconcile` never applies it (it must not downgrade a pin), and
the script unsets any `UV_EXCLUDE_NEWER` in the caller's environment so a cutoff set there cannot
reach it. A cutoff set in a `uv.toml` is not guarded against.

**A cooled-down run never moves an existing pin back (lode-hdob).** uv applies the cutoff to the
whole resolution, so a pin already in `uv.lock` that is younger than it would otherwise move back
to an older release, `--package NAME` runs included. The script therefore also passes
`--exclude-newer-package NAME=<upload time of the locked release>` for every registry package
whose locked release is younger than the cutoff, read from `uv.lock`'s own `upload-time` values
(the newest among the release's files). That date replaces the cutoff for that package: the pin
is kept, releases uploaded after it are still excluded, and the `--no-cooldown` override for a
security fix survives later cooled-down runs. A package whose pin is older than the cutoff is not
exempted and may upgrade to any release older than the cutoff. If `pyproject.toml` requires a
release that is inside the window and not already locked, the run still fails and the script
names `--no-cooldown`. The script needs GNU `date -d` to compute the cutoff time.

**An exempted pin that moves is refused (lode-amyi).** For an exempted package the run can take a
release inside the window when that release was uploaded before the pin, for example a higher
version on a newer release line once `pyproject.toml` allows it. After the cooled-down pass the
script compares every exempted package with its pre-run locked version; if any changed it prints
each as `NAME  OLD -> NEW`, restores `uv.lock` and exits 1, before anything is installed or
gated. Only versions are compared, so a move to a release older than the cutoff is refused too
(for example a pin moved down by a new cap in `pyproject.toml`); an exempted package that leaves
the lock is not a move. With `--allow-exempt-move` the script names the moved pins and carries
on. The check applies to `--dry-run` too; `--no-cooldown` and `--reconcile` exempt nothing, so
it never fires there and the flag does nothing.

**Override for a security fix that must be taken at once:**
`scripts/update-deps.sh --package NAME --no-cooldown` (or `--no-cooldown` alone for the whole
set). `--no-cooldown` with `--reconcile` is refused, since reconcile has no cutoff to skip.

uv records the cutoff in `uv.lock`, which would make `nox -s lock_currency` report the lock
stale; the script follows the upgrade with a plain `uv lock` that drops it. See
[`decisions.md`](decisions/yc5us-a-release-age-cooldown-for-lock-refreshes-decided-lode-3s4d.md).

## Build constants (chosen once)

| Knob | Kind | Default | Notes |
|---|---|---|---|
| Content-address hash `H` | build | non-crypto 128-bit (xxh3-128) | Single-user/no-sync needs only low accidental-collision probability, not crypto resistance; length-prefixed framing. Changing `H` re-keys every node. blake2b-128 (stdlib) is the no-dep fallback. ([storage.md](storage.md#identity-vs-version)) |
| Single-instance advisory lock | build | on | Lockfile/PID beside the DB; required so async workers have a single owner. ([storage.md](storage.md#single-user-single-instance-linear-chains-no-merge)) |
| `_PRUNE_WINDOW` (`lode.vectorstore`) | build | `60` seconds | Age a vector-table version must reach before the periodic prune (`vectorstore_optimize_interval`) removes it. A read in flight in another process survives the prune when the version it pinned was written within the window; a zero window made such a read fail with `Not found`. The age runs from when a version was written, not from when it was superseded, so a read on a version older than the window still loses its files; `VectorStore`'s reads retry once on the latest version when that happens, so the window sets how often a read is retried. 60 s is a margin, not a tuned value. Measured in [`docs/decisions.md`](decisions/README.md) (`lode-2brb`, Update `lode-re5e`). |
| `ASSERTIVE_KINDS` (`lode.display`) | build | `{"action_item"}` | Annotation kinds the [stale-display policy](storage.md#stale-display-policy-decided-implemented-lode-npx4) hides (rather than shows-flagged) once not fresh. No extractor emits one yet — a forward-compatible hook for action-item extraction. |
| `_MODEL_CACHE_IDENTITY` (`lode.config`) | build | the `(sources.hf, model_file)` pair for each pinned model id above | On-disk cache identity for the pinned models — **duplicated from `fastembed`'s own `list_supported_models()`** so `lode status`'s cold-cache hint can answer "are the weights on disk?" via `huggingface_hub.try_to_load_from_cache` alone and **never `import fastembed`** (~830 modules via onnxruntime/numpy, ~740ms warm — it made a pure-DB-read command ~1.4x slower just to print "No action needed."; `lode-l38d.6`). Needed because the HF repo id can differ from the friendly model id (`BAAI/bge-small-en-v1.5` caches under `qdrant/bge-small-en-v1.5-onnx-q`). Deliberately duplicated data, so it can drift on a `fastembed` upgrade: `tests/test_model_cache_identity.py` is the drift guard, asserting the pin still matches the installed registry (**that** test may import `fastembed`; production must not). A model id outside this set — a `config.toml` override — falls back to importing the registry, which is fine: it is already off the fast path. |

## Python style: multi-exception `except` must be parenthesized (lode-buay)

**Decided (lode-buay, 2026-08-13) — SUPERSEDES lode-mkm below.** lode writes every multi-exception
handler as `except (A, B):`, and reverses the tree-wide adoption of PEP 758's bare form recorded in
the superseded entry. Reasons the maintainer reversed it: the bare form was a `SyntaxError` in
3.0–3.13 and in Python 2 meant `except A as B` (bind, shadowing `B`), so it reads as a bug — an
Opus reviewer on lode-fhql.3 flagged one as a syntax error before checking — and it silently
creates a 3.14-only syntax floor that fails under older grammars and tooling with a bare,
unhelpful `SyntaxError`.

**Mechanism: a per-line `# fmt: skip`.** ruff infers `target-version` from `requires-python =
">=3.14"`, and its formatter has no per-rule toggle, so the only ways to hold the parentheses are a
pragma or a pinned older target. The pin was rejected on measurement: `ruff check --target-version
py313` over this tree reports 9 errors (6 `TC004`, 3 `F821`) that exist only because PEP 649's lazy
annotations make `if TYPE_CHECKING:` imports legal under 3.14 — pinning would force six
`TYPE_CHECKING` blocks restructured and three suppressions added, permanently, and would misstate
the target, to save four one-line comments. The pragma's known weakness is that it degrades
*silently*: drop a marker and `nox -t fix` quietly restores the forbidden form with nothing turning
red. The `as`-bound caveat below still holds unchanged and needs no marker.

**Superseded — Decided (lode-mkm):** with `requires-python = ">=3.14"` (lode-93o), lode adopts [PEP 758](https://peps.python.org/pep-0758/)'s unparenthesized multi-exception `except` clauses **tree-wide, deliberately** — `except ValueError, OSError:` rather than `except (ValueError, OSError):`. This is a 3.14-only style choice, not a workaround: no `# fmt: skip` pragma and no pinned older `[tool.ruff] target-version` — ruff infers `target-version` from `requires-python` and its formatter performs the flip automatically on every `ruff format .` / `nox -t fix`. Once flipped, the tree is stable (no further reformats on repeat runs).

**Caveat — `as`-bound clauses keep their parens.** PEP 758 only relaxes parentheses when the clause has no `as` binding. `except A, B as err:` is a `SyntaxError` under 3.14 ("multiple exception types must be parenthesized when using 'as'") — parens remain mandatory whenever a name is bound. So clauses like `src/lode/auth.py`'s `except (ValueError, KeyError, TypeError) as err:` are correctly left parenthesized by ruff; that is expected behavior, not a ruff gap or an inconsistency to fix.
