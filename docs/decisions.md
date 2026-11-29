# lode — Open decisions (deferred, not forgotten)

*(§9)* Decisions deliberately left open, with the current leaning where there is one. Revisit each
when the build reaches the feature that forces it. The tunable parameters several of these reference
are catalogued in [configuration.md](configuration.md).

**This file is a dated log, not a living doc — an entry is never edited in place when later work
makes it stale.** An entry records a decision (or a finding) as it stood at the time; when something
later invalidates part of it, the correction is a **new entry, or a marker appended to the existing
one**, never a silent rewrite. Every such marker opens with one fixed lead-in —
`**Update (<id>[, <date>])`, asterisks included, the id never wrapped onto the next line — so
`grep -n '\*\*Update (' docs/decisions.md` finds every stale claim in this file. What follows the
lead-in is free prose; only the lead-in is load-bearing. Where no ticket owns the correction, the id
slot takes whatever does (a bare date, or `maintainer decision`). The rule binds markers that point
*backwards* at another entry; an entry narrating its own history in one pass ("settled X, then
re-decided Y") is prose, not a marker, and is left alone. Contrast this with an
*operational* doc like [`.claude/skills/land/SKILL.md`](../.claude/skills/land/SKILL.md), which
describes current behavior and so *is* corrected in place — there is no history to preserve there,
while erasing it here would lose the record of what was believed, and when. The marker *shape* is
gated by [`tests/test_decisions_supersession_markers.py`](../tests/test_decisions_supersession_markers.py);
what that gate cannot catch is recorded in its module docstring (lode-nlk6).

**A correction always APPENDS a marker to the entry it corrects (`lode-llxw`, 2026-11-18, maintainer).**
The first paragraph's "a new entry, or a marker appended to the existing one" does not make the new
entry enough on its own: an agent reads this file one top-level entry at a time, so a correction that
lives only in a new entry leaves the stale entry retrievable with no warning. Whichever form carries
the correction, the corrected entry gets an appended `**Update (<id>[, <date>])` marker. The new
entry that does the correcting is not itself a marker, and its head is free: it need not open with
the Update lead-in.

**Under a `## ` entry the marker is indented, never a column-zero bullet (`lode-v1gnv`, 2026-11-25).**
Write it two spaces in, after the entry's closing paragraph, as every existing one is (checked on
that date). The docs index (`scripts/docs_index_chunker.py`) starts a unit of its own at every
column-zero bullet after a `## ` section's own text, so a column-zero marker there is indexed apart
from its entry and a hit on the entry does not show the correction. The gate named above fails on
such a bullet. It cannot tell a marker from a new entry whose head opens with the lead-in, so such a
head fails too: reword it.

**Before the first `## ` heading the marker is indented too (`lode-px81z`, 2026-11-25).**
There the chunker makes every column-zero bullet a unit of its own, so a marker written at column
zero after a bullet entry is cut off from it the same way. Indent it two spaces under that entry.
The gate scans those units too. Seven older entries whose own head opens with the lead-in are
excused by name in the gate module. Each bears on an earlier entry that carries its own indented
marker (checked on that date; the `lode-3xzy` entry had none and got one then). Nothing is added to
that list: a new head that opens with the lead-in is reworded.

**Update (lode-nsq11, 2026-11-28):** the docs index is retired, so the reason the two paragraphs
above give no longer exists, and the gate that failed on a column-zero marker was removed with the
chunker it took its units from; the list of seven excused heads went with it. Nothing checks the
indent now. The indent rule itself is left standing: nobody has ruled on it, and an indented marker
still reads as part of the entry it corrects.

**This file is out of scope for pointer sweeps, by construction (`lode-1dmu`, 2026-08-08).** A
mechanical sweep that repoints every reference to a file/symbol that moved or was renamed (e.g. the
pre-split monolithic CLI module's later break-up into a package) must skip this file. Every entry
below is a **dated historical record** — it names the file/symbol that existed *when the entry was
written*, and this file's own append-only rule (plus [`CLAUDE.md`](../CLAUDE.md)) forbids rewriting
an existing entry in place. Repointing an old entry's reference to match the current tree would not
fix drift; it would falsify the record of what was true at the time. A reference here naming a
since-moved or since-deleted path is therefore expected, not a defect — leave it alone. (This does
not exempt this file's own *preamble* — the rules section you are reading now — from being appended
to when a new rule is needed, as this paragraph itself demonstrates; it exempts only the dated
entries below from being rewritten to chase the current tree.)

- **External refresh: on-access revalidation vs. scheduled background refresh.** Leaning
  **on-access with a short TTL cache** for a single instance with finite API quota — but it's
  really a per-source judgment (a closed ticket changes rarely; an active PR changes hourly).
  Decide per connector when building it. ([externals.md](externals.md#the-broken-assumption-external-staleness-is-not-topological))
  **Decided-for-web (`lode-w0h.6`):** a **scheduled TTL sweep**, not a true on-access hook — every
  synchronous read path in this codebase is deliberately network-free, so an on-access hook would
  have to add a blocking fetch to interactive Q&A/retrieval, which this ticket's scope (staleness
  detection + scheduling only, no second fetch path) does not take on. `lode.reconcile`'s new
  `refresh_stale` step re-enqueues a `refresh` job for any external whose head snapshot is older
  than `refresh_ttl_s` (default 1h, [configuration.md](configuration.md)), riding the reconciliation
  scan's existing periodic cadence (worker startup + every `--loop`/`--wait` tick) rather than a new
  mechanism. Tombstoned externals are excluded (mirrors `embed_gap`'s own tombstone exclusion — a
  permanently-failed source is not blindly re-fetched forever). Full write-up:
  [externals.md](externals.md#refresh-policy-ttl-based-revalidation-decided-for-web-lode-w0h6).
  **Still open** for any future non-web connector — decide per connector when building it, as
  originally noted above; nothing here presumes the same TTL-sweep answer is right for, say, a
  webhook-capable source.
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
- **History compaction / squash policy.** Not needed for years; revisit if storage matters.
  ([storage.md](storage.md#identity-vs-version))
- **Minimal / archival backup export.** v1 backup is `cp lode.db` — a superset copy that drags
  rebuildable cache (harmless). A true irreplaceable-only dump is a row-level `lode export` (owned
  tables + `source = user` rows), with restore rebuilding the cache via reconciliation + re-embed/
  re-enrich ([stack.md](stack.md#the-partition-is-by-rows-not-by-file)). Deferred — the superset
  copy is correct and free; build the export only if a minimal dump is actually wanted.
- **Cache rebuild cost is non-uniform** ([stack.md](stack.md#the-derived-layer-is-not-uniformly-disposable)).
  Embeddings / lexical / explicit edges rebuild cheaply (local, minutes); AI annotations + inferred
  edges cost real dollars + hours (Claude Batches) to regenerate from scratch. Decide whether to
  *snapshot* the LLM tier of the cache purely to skip recompute on restore — not for correctness,
  only to dodge the cost.
- **LanceDB maturity.** Younger / faster-moving than the rest of the stack; acceptable because the
  cache is disposable and lives behind the repository interface. Watch for breaking changes;
  sqlite-vec is the simpler fallback-down if it churns too hard.
- **Span-annotation fuzzy re-anchor threshold** — tune when span annotations are actually built.
  ([storage.md](storage.md#anchoring-strategy))
- **Local-LLM fallback for `no_egress` notes.** v1 marks sensitive notes/sources `no_egress`: they
  are locally retrievable but excluded from cloud enrichment + Q&A and cited as "withheld from
  synthesis" ([externals.md](externals.md#privacy-consequence-of-aggregation)). A future option is a
  **local generative model** that could enrich and synthesize over withheld notes entirely on-box, so
  they participate in answers without egress. Deferred — it needs a local LLM (quality/latency hit)
  and is a large scope addition; decide if the "withheld" gap proves too limiting in practice.
- **Redact-before-egress pattern set.** What counts as an "obvious secret" stripped before content is
  sent to Claude (keys, tokens, `.env` shapes, PII?) is a rule set that will need iterating; start
  with high-precision patterns to avoid mangling legitimate content, expand from real misses.
- **Substring/span redaction** (upgrade to the [hard delete](externals.md#hard-delete-the-deliberate-immutability-break-corrective-half)).
  v1 purges at version/note granularity; surgical "redact this string everywhere it appears, keep
  the rest of the note" is deferred as YAGNI. Revisit if coarse purge proves too lossy in practice.
- **Faithfulness entailment threshold (ships untuned, must be revisited).** v1 verifies citations
  deterministically (verbatim-span + extractive coupling) **and** runs a local NLI / cross-encoder
  **entailment check** so genuine multi-note synthesis is *answered*, not refused
  ([retrieval.md](retrieval.md#faithfulness-verify-citations-dont-just-require-them)). The stage and a
  default model ship in v1, deliberately **conservative and fail-closed**. The open knob is the
  **model choice + acceptance threshold**: too loose readmits unsupported synthesis (mode 4), too
  tight collapses to extractive-only. It cannot be set honestly without data, so tune it against the
  eval harness once there's a real corpus; treat v1 synthesis answers as capability-present,
  quality-untuned. An LLM-judge second pass remains an optional high-assurance toggle (off by
  default — round-trip + $ + off-box).
- **Chunk size + overlap.** Passages are structure-aware with a token-window fallback
  ([retrieval.md](retrieval.md#chunking-passages-are-the-retrieval-unit)); the fallback threshold
  `N` and the overlap are tuning knobs. Too small fragments context and citations; too large
  re-introduces the recall dilution chunking was meant to fix. Pick a sane default (e.g. ~256–512
  tokens) and tune against the eval harness — passages are regenerable, so re-chunking with new
  parameters is a cheap local rebuild.
- **Eval harness for retrieval + faithfulness — scheduled for build step 1.** A small held-out Q&A
  set (~20–50 questions with known-good citations) scored on retrieval recall@k, citation/faithfulness
  accuracy, and abstention correctness. It is **no longer deferred** — it ships in step 1
  ([design.md](design.md) §7) because three knobs (rerank, the entailment threshold, chunk size) all
  tune against it. **Determinism — settled (lode-5y8.1):** the scorer
  (`lode.eval.harness.score_golden_set`) is reproducible for a fixed corpus because it injects two
  seams. Retrieval is model-free in the lexical leg (FTS5/BM25) and deterministic in the dense leg
  (local embeddings), so **recall@k is corpus-deterministic** — and it is the leg that scores real
  seed prose even with a stubbed embedder. The Q&A LLM call is *not* deterministic, so the
  faithfulness/abstention legs are sourced through an injected **answerer** seam (the same mock seam
  `cited_answer.ask` / `qa.answer_question` already expose via their `client` parameter): a fixed
  answerer over a fixed corpus yields a fixed score. Tests inject deterministic stubs and never hit
  the network; production wires the real embedder + a real-client `ask`. **Command + CI wiring —
  settled (lode-5y8.2), then re-settled (Shape A, lode-5y8.5):** the original wiring shipped eval as
  a top-level `lode eval` command (`src/lode/cli.py`) that ran the scorer against a fresh ephemeral
  store and printed the three metrics. **Re-decided (Shape A, supersedes lode-5y8.2):** eval is a
  maintainer/CI **integration test in a live-like state**, not an end-user feature, so it is **no
  longer a shipped CLI command**. The `lode eval` subcommand is removed from `src/lode/cli.py` (and
  from the E10 shipped surface, lode-y42); the live-wiring entry point moves to a `tests/`
  integration test (`tests/test_eval_live.py`) that `nox -s eval` runs. Rationale: Python extras only
  gate *dependencies* — `lode[dev]` decides whether fastembed/anthropic/test deps are installed, not
  which first-party modules ship — so a `lode eval` command would land in the base wheel for every
  end user regardless of extras. Relocating the live entry point into `tests/` keeps it out of *every*
  shipped wheel while preserving its value as a real-seam integration check; the `dev` extra carries
  the deps needed to run it. It still scores against a fresh ephemeral store (in-memory SQLite + a
  throwaway LanceDB dir — never the user's notes) over the *real* seams — the local ONNX embedder
  (`FastEmbedEmbedder`) and a real-client answerer (`cited_answer.ask`) — so its Q&A leg needs
  `ANTHROPIC_API_KEY` and the network, and stays **out** of the offline test gate: the noxfile keeps
  `nox.options.sessions = ["fix", "tests"]` so a bare `nox` and `nox -s tests` stay offline + keyless,
  and the `nox -s eval` session is the explicit, credential-gated CI-style check — it `skip`s itself
  when `ANTHROPIC_API_KEY` is absent rather than failing or hitting the network. **Exclusion mechanism
  — re-settled (lode-b4w.7, 2026-07-10):** credential presence alone was, for a while, the *only* thing
  keeping the live pass out of `nox -s tests` (a bare `pytest.skip` when `ANTHROPIC_API_KEY` was
  absent). `nox -s tests` applies no marker filter by design (lode-pql, so nothing slow is ever skipped
  before trunk) and `@pytest.mark.slow` alone doesn't gate it — so whenever `ANTHROPIC_API_KEY` was
  ambient in the shell (the normal case in agent environments, not just CI), `nox -s tests` silently
  ran the live, ~273s, API-billed Q&A pass on every invocation, breaking the offline/deterministic gate
  split this entry establishes. The test's skip is now gated on an explicit opt-in env var,
  `LODE_RUN_LIVE_EVAL=1`, checked *before* the credential check; `nox -s eval` is the only session that
  sets it, so `nox -s tests` and `nox -s unit` skip the test unconditionally regardless of ambient
  credentials, and `nox -s eval` still self-skips without a key once opted in. The deterministic
  offline scorer tests (`tests/test_eval_*.py`, stubbed seams) are unchanged, and
  `lode.eval.harness.score_golden_set` stays a library function shared by both the offline stub tests
  and the live integration test. Knock-on: the Phase-A exit gate (lode-6w1 / lode-6w1.1) wording
  moves from "`lode eval` runs green" to "the `nox -s eval` integration test runs green." **Mechanical
  enforcement — added (lode-85q):** the offline/keyless split this entry establishes is no longer
  just session wiring — `tests/conftest.py`'s autouse `_block_unmocked_network_and_llm_access` fixture
  fails any test, loudly, that reaches a real `anthropic.Anthropic()`/`AsyncAnthropic()` construction
  or non-loopback socket egress, with `@pytest.mark.network` as the single explicit, greppable escape
  hatch. One residual hole is deliberate: `@pytest.mark.slow` additionally relaxes *only* the socket
  guard (never the client-construction guard), so the cold-cache `FastEmbedCrossEncoder` reranker's
  one-time HuggingFace Hub download can proceed without weakening the Anthropic-client guard, which
  still covers every `slow` test. **Pass bar,
  metric weighting, and golden-set curation — settled (lode-7lp).** The harness previously shipped
  with no quality floor (`tests/test_eval_live.py` asserted only that each metric fell in `[0, 1]`, so
  even 0% recall passed); a live baseline is now recorded and enforced. **Weighting: independent
  per-metric floors, not a combined score.** Recall@k, faithfulness, and abstention measure distinct
  failure modes (retrieval missed the note vs. the answer cited the wrong thing vs. the system
  answered/abstained wrongly) and a single blended score would let a collapse in one metric hide
  behind headroom in the other two — exactly the silent-regression risk this ticket exists to close.
  Each of the three metrics in `tests/test_eval_live.py` must independently clear its own floor for
  `nox -s eval` to pass. **Baseline (recorded 2026-07-02, two independent live runs against the
  committed golden fixture, `k=20`):** recall@20 = 1.000, faithfulness/citation accuracy = 1.000,
  abstention correctness = 1.000 — all stable across both runs. **Floors: 0.95 per metric**, a
  one-item margin below the perfect baseline (24/25 = 0.960 clears it, 23/25 = 0.920 does not, on the
  25-item answerable population; the 33-item abstention population has more headroom still) to absorb
  the live Q&A leg's run-to-run sampling variance without masking a real multi-item regression. Floors
  are recorded as named constants (`RECALL_FLOOR`, `FAITHFULNESS_FLOOR`, `ABSTENTION_FLOOR`) next to
  the assertions in `tests/test_eval_live.py`, not only here, so a future re-baseline finds them
  in-context. **Golden-set curation policy:** the set is maintainer-curated, not auto-generated or
  crowd-sourced — every item is hand-authored against the committed seed corpus (`src/lode/eval/`),
  with each citation's verbatim span mechanically checked against the cited note's body
  (`tests/test_eval_golden.py`) so a stale or fabricated quote fails loudly rather than drifting. It
  grows the same way: a new question is added only alongside the seed-corpus note(s) it targets (or as
  a new out-of-corpus item for abstention coverage), and a re-baseline (rerun both `nox -s eval` and
  this entry) follows any change that could move the recorded metrics — a new item, a seed-corpus edit,
  or a retrieval/answerer knob change. The set intentionally stays small (~20–50 items, current: 25
  answerable + 8 abstain) so it remains fully hand-auditable; it is a regression harness for the
  tuning knobs (rerank, entailment threshold, chunk size), not a statistically powered benchmark.
  **Update (`lode-887o`, 2026-08-14):** "`nox -s tests` applies no marker filter by design" above is
  stale. It applies two, which between them still run every test. See the `lode-887o` entry below.
- **Rerank model + threshold tuning.** The rerank *stage* ships in v1 ([retrieval.md](retrieval.md))
  with a default local cross-encoder behind a toggle; choosing/tuning the model and cutoffs — and
  A/B'ing rerank vs none — waits until there's a real corpus to evaluate against. Don't tune
  pre-data.
- **`$LODE_HOME` on-disk layout (settled); migration moot — no install base.** The on-disk layout
  is a single root, `$LODE_HOME` (default `~/.lode`), holding the DB, lock, `lancedb/`, `logs/`, and
  optional `config.toml` ([configuration.md](configuration.md#paths--locations)) — replacing the old
  XDG-style `~/.local/share/lode/lode.db` (`$LODE_DB`) binding (lode-qd9). The data-migration question
  lode-qd9 raised (auto-move-if-present vs document a manual move for existing
  `~/.local/share/lode` data) is **resolved as not-applicable: there is no install base, so there is
  no on-disk data to migrate** — qd9's "`$LODE_HOME` for new installs, no auto-move" is the complete
  fix, and the discovered-from migration ticket (lode-qfp) is closed as moot. If a deployed install
  base ever predates a path change again, re-open the move-vs-document question then.
- **`lode --debug` coupled to DEBUG log level (accepted tradeoff, split deferred).** The top-level
  `lode --debug` flag (lode-1i8.3) ties log **verbosity** to diagnostic **feature-enablement**:
  passing it forces the root logger to `DEBUG` for that invocation, and every DEBUG-gated diagnostic
  (e.g. the TUI's event-loop-lag `latency_probe`, lode-0wj.2) checks that same level to decide
  whether to run — there is no separate "enable this diagnostic" switch
  ([configuration.md](configuration.md#paths--locations) `lode --debug` row). **Accepted tradeoff:**
  one flag, one concept — simplest thing that works, at the cost of always paying DEBUG-level log
  volume to get the diagnostics, and vice versa. **Split trigger:** revisit if a future debug feature
  needs enabling *without* DEBUG-level log spam (a diagnostic cheap enough to always want on, but
  DEBUG logging is too noisy to also flip on), or the reverse (DEBUG logging wanted without enabling
  every diagnostic) — then decouple verbosity from feature-enablement into two flags/knobs. Until
  one of those forces it, the coupling stands.
- **Landing loop — architecture + mechanics settled; two future upgrades noted.** The whole landing
  loop is decided in
  [agents-workflow.md](agents-workflow.md#the-landing-loop--build-review-land) — all landing
  through one `/land`, split technical/semantic review, the `ready-for-land` **label**, minimal
  landing context (head SHA + summary), `land/<ticket-id>` branches, and the v1 single-lander lock (a
  local "skip if running" guard + the one-machine convention). Deferred, *not* blocking v1: (1) a
  **distributed remote-lock ref** (`refs/locks/land`, owner + timestamp for stale-break) to replace
  the v1 guard once true concurrent multi-machine landing is wanted — the seam toward real CI; (2) a
  **stale-escalation sweep** — **surfacing** (not GC'ing) a `land-escalated` branch that has sat
  unresolved unusually long, so a long-abandoned decision is called out distinctly rather than
  blending into the routine digest. This is deliberately a refinement of surfacing, not a deletion
  mechanism: `/sweep` (lode-nps.1, [agents-workflow.md](agents-workflow.md#running-the-loop-family-unattended--epic-audit-sweep))
  already surfaces every open `land-escalated` item every pass regardless of age; a `land-escalated`
  branch is otherwise never touched by an automated sweep — only the human-driven resolution
  exits ([agents-workflow.md](agents-workflow.md#the-lander--land-drained-by-a-self-paced-loop))
  remove the label and let the branch go.
- **`bd dolt push` retry-on-reject: a backoff wrapper, not a Dolt server-mode migration (lode-83d).**
  lode-nps.3 validated that `bd dolt push` is fast-forward-only + atomically CAS-protected on the
  branch ref (a losing concurrent writer is *rejected*, never silently dropped) but surfaced two
  gaps: no call site retried a rejection, and lode's **embedded** (in-process Dolt engine) mode is
  documented by beads itself as single-writer-via-file-lock, the wrong mode for `/code`'s
  multi-producer fan-out, whose failure mode is a hard "database is locked" error with no built-in
  retry. **Decision: fix both with one mechanism — a shared backoff-and-retry wrapper
  (`scripts/bd-dolt-push.sh`), not a switch to Dolt server mode.** Every literal `bd dolt push` call
  site across the skills (`.claude/agents/coding.md`, `.claude/agents/code-reviewer.md`,
  `.claude/skills/land/SKILL.md`, `.claude/skills/epic-audit/SKILL.md`) now calls the wrapper
  instead: on a non-zero exit it runs `bd dolt pull` (folds in the winner's commit so a rejected push
  has a shot at fast-forwarding on retry) and retries with exponential backoff + jitter (default 5
  attempts, ~2s/4s/8s/16s base delays, `BD_DOLT_PUSH_MAX_ATTEMPTS` / `BD_DOLT_PUSH_BASE_DELAY`
  override the defaults), surfacing the final failure's exit code if every attempt is exhausted.
  **Follow-up (lode-bpl): that enumeration was itself prefix-blind** — it greped
  `"rtk bd dolt push"`, missing any call site written without the `rtk` prefix. A prefix-agnostic
  re-audit found and wrapped two more unattended-loop call sites (`land/SKILL.md`'s exit-(a)
  re-entry step, `sweep/SKILL.md`'s publish step) and confirmed three deliberate exemptions —
  `challenge/SKILL.md` (human-invoked/interactive, a failed push is observed), `.beads/README.md` and
  `AGENTS.md` (generic beads-generated quick-reference prose, not automated call sites). See the
  "Concurrent `bd dolt push` under fan-out" section in [agents-workflow.md](agents-workflow.md) for
  the full inventory.
  **Why not switch to Dolt server mode:** it's the operationally heavier fix — every contributor
  machine would need a running `dolt sql-server` process, port/credential config, and a lifecycle
  story (start on session begin, survive across worktrees, restart on crash) before any producer
  could write bd state at all; a single-repo, single-machine, short-lived-lock workload doesn't
  warrant that infrastructure. Embedded mode's lock window is one bd operation (milliseconds to low
  seconds), well inside the wrapper's backoff schedule — a few seconds of retry absorbs contention
  from `/code`'s N-producer fan-out without a new daemon to run, monitor, or fail. **Revisit if:**
  lock contention or push rejections become a *frequent* rather than occasional event (i.e. the
  wrapper's default 5-attempt budget starts exhausting under normal fan-out width, not just an
  unlucky race), or lode's contributor base grows to where a shared always-on Dolt server earns its
  keep for reasons beyond this ticket's concurrency concern.
- **`/land` bounce-lineage cap — deferred, not built (lode-nps).** A `land-review` bounce supersedes
  the original ticket into a fresh rebuild; if that rebuild is bounced again for the same reason,
  nothing today stops an unbounded chain of rebuild tickets — a real internal livelock needing no
  external churn. The mechanism sketched to close it is sound and cheap (a `bounce_depth` metadata
  counter carried across each supersede, escalating to `land-escalated` past a cap), but no real
  bounce chain has ever been *observed* — and `/sweep`
  ([agents-workflow.md](agents-workflow.md#running-the-loop-family-unattended--epic-audit-sweep)) is
  already the detector for one: it would surface a stuck lineage the moment it escalates, with no cap
  needed to make that visible. **Revisit if:** a real bounce chain is actually observed running past
  one or two rebuilds without landing.
- **`/code` rebase-attempt cap — deferred (YAGNI).** A parallel safeguard considered for
  `needs-rebase` starvation under perpetual `trunk` churn (a `rebase_attempts` counter, escalating
  after N attempts). The failure mode is churn-only — a finite backlog of rebases quiesces on its
  own — and a genuine rebase *conflict* already escapes to `land-escalated` today, so there is no
  observed gap this cap would close. **Revisit if:** perpetual-churn starvation (a ticket rebasing
  repeatedly without ever landing, absent any real conflict) is actually seen in practice.
- **Epic auto-close + confirming re-audit — rejected, not merely deferred (lode-nps).** `/epic-audit`
  never closes an epic itself and, after filing gap children, does not re-arm itself — closing an
  `epic-audited` + all-children-closed epic stays a manual act (`/epic-audit <id>` to re-verify, or a
  direct `bd close`). A `/challenge` pass considered auto-closing an epic once every filed gap child had
  landed and a confirming re-audit came back clean. **Rejected:** epic closure is a human
  **capability judgment** — "did the delivered set actually satisfy what this epic promised" — not a
  mechanical check a re-audit can safely stand in for. Every gap child already passes code-review +
  land-review + the land gate on its own merits, so an automatic confirming re-audit would only redo
  judgment a human should own, to save one rare click; the downside of a false-positive auto-close
  (an epic quietly marked done when it wasn't) outweighs that saving. `/sweep` now surfaces a
  closable epic (`epic-ready-to-close`) so the human is prompted rather than left to notice on their
  own — that is the whole fix; manual `/epic-audit <id>` remains available to re-verify on demand.
- **Loop poll / quiescence cost — deferred.** `/code`, `/land`, `/epic-audit`, and `/sweep` are all
  designed to poll forever on a fixed interval (`/loop 5m /land`, `/loop 30m /sweep`, …); a no-op tick
  still spends a model turn even when every queue is empty. Fixed-interval polling is accepted as-is
  for now. **Revisit if:** no-op poll cost is actually *observed* to matter — then consider adaptive
  backoff or a quiescence stop ("N consecutive empty passes → stop the loop") — rather than
  pre-optimizing against a cost that hasn't been shown to bite.
- **Loop topology — landing-side loops are a one-machine invariant, stated explicitly (lode-nps).**
  `/land`, `/epic-audit`, and `/sweep` are all expected to run on **one** machine. This was previously
  an implicit convention riding on `/land`'s single-lander lock
  ([agents-workflow.md](agents-workflow.md#mechanics-decided)); with `/epic-audit` and `/sweep` now
  also writing bd state as their own loop legs, the same one-machine expectation has to cover all
  three explicitly — the lock itself only ever guarded overlapping `/land` ticks, and says nothing
  about where the other two run. **`/code` producers are the one leg that MAY fan out across
  machines**, because they write disjoint issue rows and push their own branches rather than touching
  any landing-side shared state — see the concurrent-`bd dolt push` validation above. Distributed
  cross-machine landing (the `refs/locks/land` ref, above) stays separately deferred; this invariant
  does not un-defer it, it just states plainly what was always assumed.
- **`/code` invocation topology — concurrent invocations documented as unsupported, not locked
  (lode-pzr).** Surfaced by the lode-t83 technical reviewer: `/code`'s step-0 `needs-rebase` sweep and
  step-1 stranded-`ready-for-code-review` sweep (lode-t83) both select a ticket by **label**, and that
  label is only cleared at the very *end* of the agent the sweep dispatches — so a *second*, concurrent
  `/code` invocation's sweep can select the same ticket while the first invocation's agent is still
  live, and dispatch a second agent onto the same builder worktree via `git -C`. This is distinct from
  producer-level fan-out (the previous entry): **within** one invocation each producer/reviewer works a
  ticket that invocation itself resolved, so they never collide; the race is specifically two *separate*
  `/code` invocations each running their own start-of-run sweep. Today's consequence is benign (the
  loser's push non-fast-forward-rejects; clean-tree assertions guard the worktree), which is why
  lode-t83 didn't treat it as a regression to fix inline — but "benign today" is an observation about
  current code paths, not an invariant. **Decision: document it as unsupported (option (a) from
  lode-pzr's design), not build a claim mechanism (option (b)).** Rationale: `/code` fan-out already
  parallelizes within one invocation across the whole ready frontier, so a second concurrent invocation
  buys negligible extra parallelism for the cost of a claim-before-dispatch mechanism on *both* sweeps.
  Mirrors how the entry above states `/land`/`/epic-audit`/`/sweep`'s one-machine invariant by
  documentation rather than a distributed lock — same shape of tradeoff, cheaper fix for a race with no
  observed harmful failure. Recorded in
  [agents-workflow.md](agents-workflow.md#the-coding-loop--code--coding--code-reviewer) and
  [`.claude/skills/code/SKILL.md`](../.claude/skills/code/SKILL.md): run only **one** `/code` invocation
  at a time against a given repo; get more parallelism by passing more IDs (or bare `/code`) to that
  same invocation. **Revisit if:** concurrent `/code` invocations become an actual desired mode (e.g.
  two humans/agents each wanting to drive their own fan-out simultaneously) — then a per-ticket claim
  stamp (label swap or metadata, applied by the sweep *before* dispatching, on both step 0 and step 1)
  is the right mechanism, at per-ticket granularity — explicitly **not** a lockfile like `/land`'s,
  since the contended resource here is a per-ticket worktree, not a single shared `trunk` write path.
- **Review architecture — the reviewer checks the branch out into its own worktree; the `git -C
  <builder-worktree>` architecture is retired (lode-k5e, lode-8k3).** Both `code-reviewer` (its
  technical review) and `coding`'s rebase-pickup cycle used to stay in their own launch worktree and
  drive the *builder's* existing worktree in place via `git -C <path>`, reasoning that `EnterWorktree`
  into a path-entered worktree was refused for a worktree-isolated subagent. **That premise was
  falsified by a direct probe (2026-07-09):** `EnterWorktree(path=…)` reports success, but a separate
  isolation guard still hard-pins `Bash`/`Edit`/`Write` to the agent's own launch worktree regardless —
  so `git -C` was never a workaround for a nonexistent constraint, the constraint (no writing outside
  the launch worktree) is real, and it was never possible to `EnterWorktree` around it either way.
  Worse, `git -C` alone can only *read* the builder's worktree; every `code-reviewer` fix had to go
  through a `bash` single-match-replacement workaround (`Edit`/`Write` can't reach `$WT`), and a launch
  worktree freshly branched off `trunk` HEAD has an *empty* diff against the builder's actual branch —
  so `/code-review`/`/simplify` (both cwd-relative, no working-directory argument — they always review
  the current tree and cannot be pointed at another worktree's directory — even though a base/target
  rev-range or file/branch IS accepted, which is exactly why the explicit `trunk...HEAD` below works)
  silently reviewed **nothing**
  (lode-k5e), a false-green that six of six fan-out reviewers missed on one observed day. Separately,
  `coding`'s rebase-pickup cycle had *no* mechanism at all for writing a conflict resolution once it
  hit the same guard, so it escalated every conflict to a human — including trivially mechanical ones
  (lode-8k3) — undermining `/code`'s "no manual nudge needed" claim.

  **Decision: fetch `origin/land/<id>` and check it out into the agent's *own* launch worktree**
  (originally `git fetch origin land/<id> trunk && git checkout -B land/<id> FETCH_HEAD`, or `--detach`
  if that branch name happened to be checked out elsewhere — see the lode-em6v update below for why the
  bare name and the detach fallback were retired), instead of reaching into the builder's worktree at
  all. Builders themselves never contend for the name: they work on `worktree-agent-<hash>` branches and
  only *push* `land/<id>` as a remote ref. Once checked out locally, `Edit`/`Write`/`nox` all work
  natively — no guard to work around — and `/code-review high --fix trunk...HEAD` / `/simplify` see the
  real diff (the explicit `trunk...HEAD` base matters: `checkout -B` leaves no upstream, and
  `/code-review`'s own fallback base is `main...HEAD`, the wrong default branch for this repo).
  `coding`'s rebase pickup gets the identical treatment and, as a consequence, gains a real capability: a
  **mechanical** conflict (both sides add independent, non-overlapping content) is now resolved directly
  with `Edit` and the rebase continues; a **genuine disagreement** (the two sides changed the same
  content incompatibly) still aborts and escalates — that remains a deliberate judgment boundary, not a
  tool-guard consequence, and it should stay that way even though the tooling limitation that used to
  force *every* conflict down that path is gone.

  **Update (lode-em6v): the "no `land/<id>` branch is ever checked out elsewhere" assumption above held
  only for a single isolated cycle, not in steady state.** Neither `code-reviewer` nor `coding`'s rebase
  pickup ever removed its own launch worktree when it finished, so a *second* review/rebase cycle on the
  same ticket (or one that ran later, after the first cycle's worktree was simply left on disk) found
  `land/<id>` already checked out and fell back to `git checkout --detach FETCH_HEAD`. A detached
  worktree owns no branch ref, so back when `/land`'s worktree GC was still branch-name-keyed (walking
  `git worktree list --porcelain`'s `branch refs/heads/...` lines, or enumerating branch refs directly)
  it structurally could not see it — at the time, the only net that ever caught it was a separate
  by-SHA/by-detached-state sweep, added in lode-mxeu specifically because the name-keyed sweep couldn't
  see a worktree with no branch. (lode-jiyk has since **unified** those *two* worktree sweeps — and only
  those two — into a single loop keyed on HEAD-sha ancestry, which is why both are described here in the
  past tense.) Worse, the leak was self-compounding: every leaked worktree was exactly the "already
  checked out elsewhere" state that forced the *next* cycle onto the same detaching path.

  The actual fix is on the agent side, not `/land`'s: `code-reviewer` and `coding`'s rebase pickup now
  check `land/<id>` out under a local name suffixed with their own launch worktree's directory name
  (e.g. `land/<id>--agent-<hash>`), which is unique by construction, so the
  collision — and with it the detaching fallback — can no longer arise. The suffixed name still starts
  with `land/`, but `/land`'s worktree GC (lode-jiyk) doesn't match on that prefix, or on any branch
  name at all, any more: it reclaims any worktree under `.claude/worktrees/` that is **unlocked** and
  whose **HEAD commit** is already an ancestor of `trunk` (`git merge-base --is-ancestor`), so this
  worktree is reclaimed exactly as it always was, once merged into trunk. That name-independence is
  scoped to the worktree loop only — `/land`'s dangling-**ref** backstops still match `land/*` and
  `worktree-agent-*` by name (they must: `refs/heads/*` is shared with human branches, so a name-blind
  "delete any merged local ref" would eat them too). One `/land` sweep did have to follow the rename,
  though: the dangling-**ref** sweep over `land/*` keys on an **exact** name match against `git
  ls-remote`'s listing to decide "remote gone ⇒ stale", and a suffixed `land/<id>--agent-<hash>` can
  never equal origin's `land/<id>` — left alone, its keep-the-in-flight-ref arm becomes dead code and
  the sweep silently degrades into "delete every `land/*` ref not currently checked out", taking an
  in-flight ticket's unpushed commits with it the moment its worktree goes away by any route. It now
  strips the suffix (`${BR%%--*}`, safe because a bd id never contains `--`) before comparing, restoring
  the original semantics for both the suffixed and the bare shape. A detached worktree is still caught,
  by that same HEAD-sha-ancestry test — as defense against a crash mid-cycle, not steady-state
  operation, since the rename means the detach fallback no longer fires at all. The mechanism of record
  for all of the above is [`.claude/skills/land/SKILL.md`](../.claude/skills/land/SKILL.md#4-land-the-survivors)
  §4 — check this prose against it, not the other way round.

  **Accepted costs:** (1) the reviewer's launch worktree has no venv, so `./scripts/python-init.sh`
  rebuilds one every review — a few extra seconds per review, not a correctness issue. (2)
  `metadata.review_worktree` is now vestigial for the reviewer and the rebase pickup — neither opens it
  — but it is **not** removed from the hand-off: `/land`'s worktree GC still keys off it to reclaim the
  builder's local worktree after a clean land, so the builder keeps recording it. **Update (lode-h1vn)
  — superseded, below: that GC loop is deleted, so `review_worktree` is now vestigial outright —
  recorded by the builder, read by nobody. The builder's worktree is still reclaimed after a clean
  land, but by the backstop sweep, which discovers it from `git worktree list` instead.** `/code`'s
  step-1 stranded-review guard is re-keyed onto `metadata.review_head` instead (the field the reviewer
  actually consumes). (3) Uncommitted work left in the builder's worktree is now structurally invisible
  to the reviewer (it never opens that worktree at all) — accepted because the builder's hand-off
  contract already requires a clean tree before recording `review_head` (lode-tpt); if that contract is
  ever violated, this architecture can no longer even detect it as a "dirty builder worktree" the way
  the old `git -C` architecture nominally could (though in practice the old detection existed only in
  prose, not in a proven catch). (4) **Which `/code-review` resolves inside a subagent is now recorded
  and confirmed (2026-07-09), closing lode-k5e's acceptance criterion that was never written down**:
  it is the built-in first-party skill, not the marketplace `claude-plugins-official/code-review`
  plugin of the same name. The evidence is behavioral, not just nominal — `/code-review high --fix
  trunk...HEAD` wrote a fix directly to the reviewer's own working tree, which the marketplace plugin
  cannot do under any invocation: its `commands/code-review.md` scopes `allowed-tools` entirely to `gh`
  subcommands (`gh pr view`, `gh pr diff`, `gh pr comment`, …) and its whole flow is "review a GitHub
  PR, then comment back on it via `gh pr comment`" — there is no path from that command to a local
  working-tree edit, and a `land/<id>` branch has no PR to comment on in the first place. If the
  marketplace command ever shadows the built-in in some environment, this review step would silently
  no-op again in a new way (the same failure shape as the `git -C` false-green above).

  **Update (lode-axyq, 2026-07-20) — (4) is not wrong, it is STALE: an upstream dependency changed
  underneath it.** `/code-review` is now **USER-GATED** — a human keystroke can invoke it anywhere, but
  *no model context, main session or subagent, can invoke it at all*, regardless of cwd or which
  `/code-review` would resolve. Two independent confirmations: a direct keystroke test by the
  maintainer (it runs when typed), and its absence from the model-invocable skill listing handed to
  both subagents and the main session (so there is no `Skill`-tool handle and nothing resolves).

  **This does not impugn (4)'s 2026-07-09 behavioral test.** Both records are literally true, because
  the capability was removed between them, deliberately, by upstream. The Claude Code 2.1.215
  changelog entry reads verbatim:

  > Claude no longer runs the `/verify` and `/code-review` skills on its own; invoke them with
  > `/verify` or `/code-review` when you want them

  The installed version is exactly 2.1.215 (`claude --version`), and 2.1.215 is the newest published
  release, so nothing has restored it since. On 2026-07-09 the model *could* invoke `/code-review` and
  (4) recorded that faithfully; the upgrade to 2.1.215 removed it, which is why the breakage surfaced
  abruptly rather than having always been there. So the pipeline was never built on a false premise —
  this is dependency drift, not a design defect, and the earlier claim that step 1 "has been inert for
  every branch this pipeline has reviewed" is retracted: the inert window is only branches reviewed
  after the 2.1.215 upgrade.

  **This claim is therefore version-bound, and that is the one thing a future reader must not lose.**
  Every other file states it flatly ("unreachable from any model context") and points here; *here* is
  where the version pin lives. **WATCH ITEM [RETIRED 2026-07-21 — see the maintainer-decision note at
  the end of this thread; do NOT re-file a watch ticket for this]:** because this was a deliberate
  upstream product decision rather than a stable constraint, a later release could revise it or add an
  opt-in — re-check the changelog for an entry restoring model invocation before assuming this still
  holds. If it is restored, the correct fix collapses to simply un-breaking the old step 1 rather than
  keeping the hand-reasoned pass. **Tracked as lode-ebhk** so this does not live only as prose here — a
  watch item with no owner goes stale exactly the way (4) above did. Likely rationale for the removal (LIKELY — not stated in the changelog):
  `/code-review` and `/verify` are both expensive multi-agent skills and the `ultra` variant is
  separately billed, so gating them behind a human keystroke stops an autonomous agent firing them in
  a loop at unbounded cost.

  **Update (lode-ebhk, 2026-07-20) — re-checked; NOT restored, watch item re-affirmed.** Installed
  version is now **2.1.216** (`claude --version`), one release past the 2.1.215 regression recorded
  above, and 2.1.216 is the newest published release — confirmed against the local changelog cache
  (`~/.claude/cache/changelog.md`), whose newest heading is `## 2.1.216` with nothing newer beneath it.
  The 2.1.216 entry contains exactly one line touching `/code-review`: "Improved `/code-review ultra`
  empty-diff message to name the exact base ref and suggest passing an explicit base" — a cosmetic
  error-message improvement, not a restoration of model invocation. No entry in 2.1.216, nor anywhere
  else in the changelog, reverses or qualifies the 2.1.215 removal quoted above. **`code-reviewer.md`
  step 4's hand-reasoned correctness pass is therefore still the correct design, unchanged** — the
  acceptance (a) approach from lode-axyq stands, and nothing collapses back to the old direct-invocation
  step 1. Re-filed as **lode-cbc0** for the next check, per this entry's own instruction that a watch
  item with no owner goes stale as prose alone.

  **Update (lode-cbc0, 2026-07-21) — re-checked; NOT restored, watch item re-affirmed again.**
  Installed version is still **2.1.216** (`claude --version`) — no release has shipped since the
  lode-ebhk check the day before — and the local changelog cache
  (`~/.claude/cache/changelog.md`) confirms `## 2.1.216` is still the newest heading, with nothing
  newer beneath it. The 2.1.216 entry's sole `/code-review`-touching line is unchanged: "Improved
  `/code-review ultra` empty-diff message to name the exact base ref and suggest passing an explicit
  base" — still cosmetic, still not a restoration of model invocation. Nothing in the changelog
  reverses or qualifies the 2.1.215 removal quoted above. **`code-reviewer.md` step 4's
  hand-reasoned correctness pass stands, unchanged.** Re-filed as **lode-01tv** for the next check.

  **Update (lode-01tv, 2026-07-21) — re-checked; NOT restored, watch item re-affirmed again.**
  Installed version has moved to **2.1.217** (`claude --version`) — one release past the lode-cbc0
  check earlier the same day — and the local changelog cache (`~/.claude/cache/changelog.md`)
  confirms `## 2.1.217` is the newest heading, with nothing newer beneath it. The 2.1.217 entry
  contains **no `/code-review`-touching line at all** (`grep -ni "code-review"` against the full
  changelog cache finds nothing under the `## 2.1.217` heading; the nearest hit above it is still
  2.1.216's cosmetic empty-diff-message line, unchanged from the prior check). Nothing in the
  changelog reverses or qualifies the 2.1.215 removal quoted above. **`code-reviewer.md` step 4's
  hand-reasoned correctness pass stands, unchanged.** Re-filed as **lode-fr6z** for the next check.

  **Update (maintainer decision, 2026-07-21) — watch item RETIRED; the re-file loop is struck.** By
  maintainer decision, the recurring re-check-and-re-file cycle (lode-axyq→ebhk→cbc0→01tv→fr6z) ends
  here: **lode-fr6z is closed and will not be re-filed, and no successor watch ticket is to be stood up
  for this.** This supersedes the standing WATCH ITEM directive above — treat the upstream user-gating
  of `/code-review` as settled and not expected to revert. `code-reviewer.md` step 4's hand-reasoned
  correctness pass is the standing design regardless of what upstream does, so nothing here depends on
  continued monitoring. If upstream ever does restore model invocation of `/code-review`, re-open this
  thread **on explicit request only** — do not re-create a self-perpetuating watch ticket to poll for
  it. (The version pin above stays as the historical record of when and why the capability was removed.)

  Either way, one thing stays rejected regardless of what upstream does: do **not** hand-roll a local
  copy of the bundled skill into a project-scope `.claude/skills/code-review/SKILL.md` to make it
  nominally invocable. That forks a prompt whose source we cannot see, drifts silently as the real
  skill gains features, and reads as official while being a local hand-roll — precisely how this class
  of bug regenerates under a new name. `code-reviewer.md` instead runs its own reasoned correctness
  pass (see `.claude/agents/code-reviewer.md` step 4 and `docs/agents-workflow.md`'s landing-loop
  section).

  **Update (lode-1fyb, 2026-11-14) — thread RE-OPENED on explicit maintainer request; upstream has
  restored model invocation.** On Claude Code 2.1.325, `code-review` is back in the `Skill` tool's
  listing for the main session and for a dispatched general-purpose subagent (both asked only whether
  it was listed; nothing was invoked). So the claims above and in the instruction files that it "never
  appears in the skill listing" and is "unreachable from any model context" no longer hold. Not yet
  verified: that a dispatched `code-reviewer` can invoke it against the checked-out `land/<id>` diff,
  and what a run costs. Whether the reviewer keeps the hand-reasoned pass, adds `/code-review`, or
  replaces the pass with it is an open human decision carried by `lode-1fyb` — a one-off decision
  ticket, not a successor watch ticket. Until it is decided, `code-reviewer.md` step 4 stands as
  written. The rejection of a hand-rolled project-scope copy, just above, is unaffected.

  **Update (lode-bldq, 2026-11-16) — DECIDED: option (b), `/code-review` at effort medium first, then
  the hand-reasoned pass.** The decision, both trials and the two open unknowns are recorded in the
  `lode-1fyb` entry at the end of this file; `code-reviewer.md` step 4 no longer stands as it was
  written when the update above was made.

  **Update (lode-905v, 2026-07-20) — the multi-agent bug hunt is rebuilt as a Workflow, invoked by the
  `/code` ORCHESTRATOR, not by the reviewer.** lode-axyq made the definitions honest about the loss
  above; this ticket restores the CAPABILITY without touching the two rejected paths (extraction from
  the Claude Code binary, a hand-rolled skill impersonating `/code-review` — both stay rejected).

  The first build attempt (superseded — see below) wired the workflow *inside* `code-reviewer.md` step
  4, on the assumption the reviewer's own dispatched context could invoke the `Workflow` tool. That
  assumption was checked and falsified: **two direct probes, both invocation-gated (a `ToolSearch`
  attempt, not just a tool-list inspection), on both a `coding` producer and a `code-reviewer`,
  dispatched the same way this pipeline dispatches every producer and reviewer (Agent tool, `isolation:
  "worktree"`), found `Workflow` absent from the tool set in both cases.** The `/code` orchestrator's
  own (main) session is the only context confirmed to reach it. So the boundary is main-session-only
  vs. every dispatched subagent, not a coding-vs-reviewer difference — and the agent registry's own
  "Tools: All tools" label for both subagent types is not a reliable guide to their actual runtime tool
  surface.

  **Update (lode-rlyx, 2026-07-27) — superseded: `/code` no longer invokes the workflow at all.
  Everything from here down to the lode-rlyx update at the end of this thread is the record of a
  design that was shipped and then removed; read that update before relying on any of it.**

  **Rescoped design (shipped): the orchestrator runs the workflow, the reviewer consumes its output as
  input.** `.claude/workflows/correctness-review.js` (FIND — one agent per correctness dimension:
  logic/edge cases, error handling, concurrency/ordering, API/contract misuse, test adequacy, sensitive
  data exposure — → VERIFY, a refute-biased skeptic per finding, default-refuted when uncertain → REPORT,
  ranked survivors; `pipeline()` over the dimensions so one dimension's findings verify while another is
  still finding, no barrier without a cross-item reason) is unchanged from the first attempt — its
  defect was *where it was invoked from*, not what it does, so it is salvaged rather than rewritten.
  What moved is the call site: `.claude/skills/code/SKILL.md` Phase 2 now runs
  `Workflow({ scriptPath: ".claude/workflows/correctness-review.js", args: { refRange: "trunk...land/<id>" } })`
  itself, right after verifying each builder's hand-off and right before dispatching that ticket's
  `code-reviewer`, and folds the surviving findings into the reviewer's dispatch prompt as
  **orchestrator-supplied, pre-computed candidates** — the reviewer still independently confirms each
  one against the real diff before acting on it (`.claude/agents/code-reviewer.md` step 4), and still
  runs its own hand-reasoned pass regardless of whether the workflow ran, errored, or returned nothing.
  This preserves the property that mattered from the start: the main session did not write the code
  under review, so an orchestrator-run correctness pass is still not the author's own review.

  **Concurrency (lode-2cf): one workflow call at a time, chosen over capping its internal fan-out.**
  The workflow fans one agent out per correctness dimension (six today) inside a *single* call; running
  two calls concurrently for two different tickets in a fan-out batch would silently double that
  fan-out on top of whatever builders/reviewers are already in flight, against the same memory budget
  `CODE_MAX_CONCURRENT_AGENTS` protects. `/code` Phase 2 runs each ticket's workflow call to completion
  before starting the next ticket's — the *reviewer dispatches themselves* still run concurrently as
  before, since each reviewer receives its own findings already computed and needs nothing further from
  the workflow once dispatched. Chosen over capping the workflow's own internal concurrency because it
  needs no new per-workflow knob and the added serialization is bounded (six agents' worth of one
  correctness pass per ticket, not a whole review pipeline).

  **The benchmark acceptance criteria remain open — both comparisons need a `Workflow`-capable session,
  which no producer dispatch is.** The ticket requires (a) a live head-to-head against a
  keystroke-invoked `/code-review high trunk...HEAD` on a real branch, and (b) a retrospective run
  against a genuine pre-upgrade review commit, with the exact verified ref ranges for five candidates
  already recorded on the ticket (`bd show lode-905v`) — best first candidate `b70be43`/lode-gpzn.13
  (`77960d8...22e4341`), which alone contains two distinct genuine correctness catches spanning two
  different dimensions. Neither comparison is buildable from a `coding` producer's dispatched context
  (this build's own re-probe reconfirmed `Workflow` absent, matching the first attempt) — (a) never was,
  since no model context can type a keystroke, and (b), even though the rescoped design makes the
  *production* wiring run from a `Workflow`-capable session, still needs a human (or the maintainer's own
  interactive session) to actually invoke it and record the result; a `coding` producer building this
  ticket is not that session. Do not declare parity or close this ticket's comparison criteria until both
  have actually been run and recorded here.

  **Update (2026-07-23) — both comparisons have now been run; the acceptance bar is reframed from
  parity to additive-value; the gate lands (lode-905v).** The retrospective (b) came back 2/2 and
  green (best candidate `b70be43`/lode-gpzn.13, `77960d8...22e4341`). The live head-to-head (a) was
  run by the maintainer's interactive session (runbook `specs/11-correctness-review-live-benchmark.md`):
  a keystroke `/code-review high trunk...HEAD` on `land/lode-568v.2 @ fe31ecf` (the
  "behavior-preserving LLMProvider seam" refactor) as the baseline, then the workflow 3× on the
  identical range, scored finding-by-finding by a fresh session (full table on `bd show lode-905v`).
  Result: **zero false positives across all three runs** — the refute stage killed every non-bug —
  and the workflow recalled the `lode config` ModelTier display regression (2/3 runs) and the
  batch-collect failure-isolation narrowing (1/3). It **missed the baseline's dominant finding in all
  three runs** (the Q&A synthesis timeout silently cut 600s → 120s), and worse, every run's finder
  *inverted* it — asserting trunk was unbounded when the Anthropic SDK's default client timeout is in
  fact 600s. That is a **systematic FIND blind spot** — finders trusting a diff's own
  "behavior-preserving" self-description instead of independently establishing prior behaviour
  (including implicit library defaults) — filed as **lode-eohb**, and distinct from the *stochastic*
  single-pass recall caveat **lode-p5gf**.

  **The decision: parity with `/code-review` is NO LONGER the bar — this supersedes the paragraph
  above.** **Update (lode-rlyx) — superseded by the lode-rlyx update at the end of this thread: the
  wiring described in this paragraph no longer exists; "supersedes the paragraph above" was not
  terminal.**
  correctness-review is wired as an **additive backstop**: Phase 2 folds its survivors into
  the reviewer's dispatch as pre-computed candidates, and the `code-reviewer`'s own hand-reasoned pass
  runs regardless of whether the workflow ran, errored, or returned nothing. A recall miss therefore
  *degrades the backstop on that run; it can never suppress the reviewer's own review*. So the honest
  bar for landing is **"adds real findings at an acceptable false-positive rate," not finding-count
  parity** — and on that bar the live evidence clears cleanly (0 FP, two genuine catches that
  `/simplify` alone would not have made). lode-905v lands on this bar. The two residual FIND-quality
  gaps — lode-p5gf (stochastic recall; a K-round-union mitigation is built but **unvalidated**, so it
  does not land with this ticket) and lode-eohb (the systematic blind spot) — are tracked as
  follow-ups and validated together via `specs/12-correctness-review-recall-validation.md`; neither
  blocks landing an additive backstop, because the failure mode of both is "sometimes adds less,"
  never "removes the reviewer's reasoning."

  **Update (lode-eohb) — the FIND-prompt fix for the "behavior-preserving" blind spot is built; the
  dev-loop validation is NOT, for the same structural reason lode-905v's own benchmarks needed a
  human.** `.claude/workflows/correctness-review.js`'s Find prompt (shared verbatim across all six
  dimensions — logic, errors, concurrency, contracts, tests, exposure — so the fix is general, not a
  timeout special-case) now instructs: treat a diff's own "behavior-preserving" / "no-op" / "pure
  refactor" self-description as a claim to **disprove**, not a fact; independently establish the
  PRIOR (base-of-range) behavior for every changed call — reading the base commit directly, not
  inferring it from the diff's framing — **including implicit library/SDK defaults** (timeouts,
  retries, pagination, …) that the diff may silently tighten. A new `reviewBase` (the left side of
  the range, when the caller passes a two-sided one) is threaded into the prompt alongside the
  existing `reviewTip`, so the instruction can point agents at a concrete `git show <reviewBase>:
  <path>` rather than leaving "check the prior behavior" unanchored. Verified end-to-end (script
  syntax + prompt rendering, both branches of the `reviewBase` ternary) against a stub Workflow
  harness (`bun`, the only JS runtime available in this producer's dispatched context — `node` is
  not installed) since the real `Workflow` tool is unreachable from here, same finding as every prior
  ticket in this thread.

  **Why this ships escalated, not `ready-for-code-review`:** the ticket's own acceptance bar requires
  a **dev-loop re-run against the saved fe31ecf baseline** (does the fixed prompt now recall the B1
  Q&A-timeout finding, still 0 false positives, B2/B3 not regressed) — that requires actually
  invoking `Workflow`, which no dispatched `coding`/`code-reviewer` context can do (confirmed once
  more this build: `ToolSearch` for `Workflow` and `select:Workflow` both return nothing). Sending
  this to `code-reviewer` first would hit the identical wall the reviewer also cannot cross, spending
  an Opus review cycle on a gap that isn't about code quality — so this escalates directly, mirroring
  exactly how lode-905v's own two required benchmarks were handled.

  **A second, compounding gap found this build**: the raw fixture files lode-905v's hand-off said
  were "preserved" and would be "committed onto the FIND-quality follow-up branch" —
  `specs/905v-live-results/` (the `/code-review` baseline text + 3 saved workflow-run JSONs) — **do
  not exist anywhere on this machine.** Searched recursively across the main checkout and every
  worktree under `.claude/worktrees/`: nothing. Only the *scored*, finding-by-finding table survived,
  pasted verbatim into `bd show lode-905v`'s notes. The extended `specs/12-...md` runbook (Part B)
  reproduces that scored table so a human running the validation isn't blocked on the missing raw
  files — re-running the workflow against the *code* at the verified-reproducible range
  `51dc7c2...fe31ecf` (confirmed via `git diff --stat` to touch exactly the files B1–B5 cite) doesn't
  need the old raw JSON, only the scored baseline to compare against — but the original runs can no
  longer be diffed byte-for-byte against new ones, which is worth knowing before anyone goes looking
  for them.

  **Explicitly out of scope**, filed as a follow-up (lode-3ci): whether the builder still needs to
  *keep* its worktree at all now that neither the reviewer nor a rebase pickup opens it, and whether
  `/land`'s worktree GC should change as a result. **Resolved below — kept as-is.**

  **Update (lode-p5gf) — FIND-recall reliability: K-round union + semantic dedup, mitigation shipped,
  validation still pending.** lode-905v's own retrospective already showed FIND recall is stochastic
  run-to-run — the tombstone bug above was found by 0 of 6 finders in one run and 4 of 6 in another,
  identical code and prompts — filed separately as lode-p5gf per maintainer decision to land lode-905v
  and treat reliability separately. Chosen mitigation, implemented in
  `.claude/workflows/correctness-review.js`: run each dimension's FIND prompt `FIND_ROUNDS` times (2,
  a starting default) independently and union the results via a shared near-duplicate merge, rather
  than loop-until-dry (rejected: no natural cost ceiling for a dimension that stays flaky every round,
  where a fixed K has a hard, predictable bound) or more finders/a completeness-critic pass (rejected:
  adds a whole extra reviewing role rather than reusing the redundancy the stochasticity itself calls
  for). **Cost tradeoff, explicit since this runs inside every `/code` pass:** Find calls multiply by
  `FIND_ROUNDS` (12 finder calls instead of 6, at the K=2 default); Verify calls do **not** multiply by
  `FIND_ROUNDS` — a dimension's own cross-round duplicates are merged *before* Verify runs, so a bug
  found in every round of the same dimension still costs exactly one Verify call.

  **Semantic dedup, not just line-proximity.** The original REPORT-stage dedup collapsed survivors only
  on an *exact* file:line match — deliberately, since a raw proximity window risked collapsing two
  genuinely distinct bugs. That left the residual gap this ticket names directly: the tombstone was
  cited at `:319` by some finders and `:322` by others, the *same* bug, missed by exact-location dedup.
  The fix (`mergeNearDuplicates` in the script) requires **both** a location match (same file, line
  within a small window) **and** title-token-Jaccard similarity above a threshold before two findings
  are treated as the same bug — closing the residual gap without reintroducing the risk the original
  exact-match rule was guarding against. The same function also unions a single dimension's own
  `FIND_ROUNDS`, so the K-round mitigation does not reopen the duplicate-findings problem lode-905v's
  REPORT dedup was built to close.

  **What is NOT yet true: `FIND_ROUNDS = 2` is a starting default, not a validated optimum, and the
  distribution-level acceptance bar (run the gpzn.13 retrospective, `77960d8...22e4341`, N≥5 times and
  report per-run recall) has NOT been executed.** That validation needs a `Workflow`-capable session —
  the same constraint as lode-905v's own benchmark above: no `coding` producer or `code-reviewer`
  dispatch reaches the `Workflow` tool, only the `/code` orchestrator's own main session does. A
  producer building this ticket is not that session, so it cannot run or record that validation itself.
  `specs/12-correctness-review-recall-validation.md` is the runbook (mirroring `specs/11`'s precedent
  for lode-905v's own live-benchmark step) for a human or the maintainer's own interactive session to
  run the retrospective N≥5 times against both the pre-mitigation and post-mitigation script and record
  per-run recall on lode-p5gf. **Do not declare this ticket's reliability bar met until that has
  actually been run and recorded there** — the code above is built and reviewable now, but "solved" is
  a claim only the runbook's result can support.

  **Reconciliation (2026-07-24) — the lode-eohb "ships escalated" note above is now historical, not
  current.** The `specs/12-correctness-review-recall-validation.md` Part-B validation this thread
  called for was run from a `Workflow`-capable session: B1 (the qa.py `600s`→`120s` timeout finding)
  went from missed-and-inverted 0/3 to surfaced-and-correctly-characterized 3/3, at 0 false positives.
  The B2/B3 recall dip observed under eohb-alone was single-round stochastic variance, not a
  regression from the FIND-prompt fix — it recovered to ~pre-fix rates once measured under the
  combined eohb+p5gf production config (the K-round union + semantic dedup this ticket describes
  above, which is what actually ships once both land). lode-eohb subsequently landed on `trunk` via
  `/land` (merge `3e4f3c4`), after lode-p5gf. The paragraphs above are left as-is as the accurate
  record of what was true at build time.

  **Update (lode-wtwb, 2026-07-24) — a crashed VERIFY agent was defaulting its finding to
  `refuted`, silently discarding real bugs; fixed to a third `unverified` state.** During the
  `/code` run of 2026-07-24, the workflow was invoked over `trunk...b760b3d` (lode-ns3r) and hit an
  API session limit: 14 of 22 agents errored, most of them VERIFY skeptics. The workflow returned
  `findings: []` — an apparently clean review — but every one of the 10 entries in `refuted[]`
  carried the reason `'verifier produced no verdict — defaulted to refuted'`. Zero of the
  refutations were real; a High-severity `set -o pipefail` + `grep -q` SIGPIPE finding in
  `scripts/release-bump.sh` (mechanically confirmed true, see lode-ns3r's own comment thread) was
  discarded this way, and the orchestrator only caught it by hand-inspecting refutation-reason
  strings. The failure mode is fail-**open** on the wrong side, and gets *worse* under load — the
  more agents in flight, the more likely a verifier dies, exactly when review matters most.

  **Fix, in `.claude/workflows/correctness-review.js`:** a verifier that produces no verdict is now
  a genuine third state — neither confirmed nor refuted — returned in its own `unverified` array
  (never folded into `refuted`), each entry carrying an `unverifiedReason` instead of a
  `refutationReason`. The same near-duplicate merge `survivors` already used (lode-905v's
  `mergeNearDuplicates`) applies to `unverified` too — within that array only, so the several copies
  one infra fault leaves unverified across dimensions collapse to one. It deliberately does NOT
  collapse across the three arrays: they partition findings by verification *state*, so a bug one
  dimension confirmed and another left unverified legitimately appears in both, each label true of
  its own copy. Cross-pool merging is the thing to avoid — dropping an unverified copy because a
  similar-titled entry sits in `refuted` would re-create this very bug. The top-level
  result also gains **`degraded`** (true the moment any Find round, Verify agent, or whole dimension
  in the run failed to produce output) plus `stats.{findRoundsFailed,verifyAgentsFailed,
  dimensionsFailed,unverifiedCount}` — a partially-failed run is now distinguishable from a clean
  one by the caller checking one boolean, never by parsing reason strings by hand.

  **Wiring — the fix alone doesn't help unless the two consumers actually read the new fields.**
  `.claude/skills/code/SKILL.md` Phase 2 now folds `result.unverified` (labeled plainly as
  "unverified, not refuted") and `result.degraded` into the reviewer's dispatch prompt, alongside
  the existing survivors, and step 5's user-facing report calls out a degraded run explicitly.
  `.claude/agents/code-reviewer.md` step 4 now says an `unverified` finding gets at least as much
  scrutiny as a confirmed survivor (its skeptic never weighed in at all, unlike a `refuted` one that
  was actively checked and rejected), and that a degraded run's silence on a failed dimension is not
  evidence that dimension is clean.

  **Acceptance criterion 3 (regression replay of the lode-ns3r run, `resumeFromRunId
  wf_9b60ff50-0c6`) is NOT executed by this fix — same structural reason lode-p5gf's and lode-eohb's
  own validations needed a human.** `Workflow` is reachable only from the `/code` orchestrator's own
  main session (verified empirically, lode-905v); a `coding` producer building this ticket is not
  that session, so it cannot invoke `Workflow` (with or without `resumeFromRunId`) to confirm the
  SIGPIPE finding now survives to the reviewer as `unverified` rather than vanishing. The runbook for
  a human (or the maintainer's own interactive session) to execute this replay and record the result
  is `specs/13-correctness-review-verify-crash-regression.md`, following the `specs/11`/`specs/12`
  precedent. **Do not treat lode-wtwb's acceptance bar as fully met until that replay has actually
  been run and its result recorded on this ticket** — the code above is built and reviewable now,
  but the regression-replay criterion specifically needs the runbook's result.

  **Update (lode-rlyx, 2026-07-27) — REVERSED: the `correctness-review` Workflow is removed from the
  `/code` path entirely. Everything above about how `/code` *invokes* it is now historical.** The
  script (`.claude/workflows/correctness-review.js`) is deliberately **kept on disk** and remains
  manually invocable from a Workflow-capable session — `specs/11`–`specs/13` still reference it, and a
  one-off review of a genuinely hairy diff is a reasonable use. What changed is that `/code` Phase 2 no
  longer runs it before dispatching a reviewer; the `code-reviewer`'s own reasoned pass **is** the
  correctness review, not a backstop to one.

  **Why — measured, not asserted.** *Provenance of the figures below: the harness's per-agent token
  accounting as reported in that invocation's task notifications, read by the orchestrating session as
  the batch ran. They are not reproducible from anything in this repo and no artifact of them was
  persisted — treat them as a faithful contemporaneous record, not as a citation a later reader can
  independently check. The orders of magnitude are what the decision rests on, not the third digit.*
  The 2026-07-26 fan-out (16 tickets dispatched) ran four workflow
  passes. They consumed **~8.1M subagent tokens, roughly 80% of the entire invocation's spend**, against
  ~1.6M for eleven builders and ~0.4M for five reviewers *combined*. That exhausted the operator's
  session limit in about twenty minutes, killing four in-flight reviewers mid-work and stranding more
  work than the batch landed (one ticket merged; two reached `ready-for-land`; ten sat built-but-
  unreviewed). The workflow was additionally single-flight by design — its per-dimension fan-out draws
  on the same memory budget `CODE_MAX_CONCURRENT_AGENTS` protects (lode-2cf) — so it serialized every
  reviewer dispatch behind it and was the batch's throughput bottleneck as well as its cost centre.

  **What the spend bought did not justify it, on that same run's evidence:**
  - Reviewers **overturned** workflow findings repeatedly, on facts the workflow had not checked.
    `lode-wtwb`'s reviewer refuted a four-finding cluster by reading the persisted artifacts of the very
    crash that motivated the ticket (10 failed verifiers ↔ 10 no-verdict entries, a 1:1 match proving
    `agent()` resolves falsy rather than rejecting), and rejected a `falsePositiveRate` finding outright.
    `lode-hwbm`'s reviewer falsified its ticket's entire premise with two `bd list` calls.
  - The two branches that received **no** workflow at all (`lode-cs5u.1`, `lode-k9ef`) produced findings
    at least as good as the workflow-backed ones — `cs5u.1`'s reviewer caught a wrong cross-reference
    that pointed readers at exactly the stale record the ticket existed to retire.
  - Near-duplicate survivors (nine entries for four distinct bugs on `lode-wtwb`; seventeen for two
    regressions plus a test gap on `lode-3dlt`) meant the reviewer spent effort de-duplicating a list
    before it could reason about the diff. That is lode-lgvv, which is real — but fixing it would have
    made an unjustified cost merely cheaper, not justified.
  - One verify agent attempted `rm -rf /land-state`, constructing an absolute path from a relative one.
    It failed harmlessly (no such path exists), but a review mechanism that can attempt destructive
    filesystem operations on a bad path inference is carrying risk the reviewer's read-and-reason pass
    does not.

  The honest read is that the signal was coming from the Opus reviewer's own reasoning throughout, and
  the fan-out was buying volume rather than accuracy. **Do not reintroduce it to the `/code` path
  without new evidence that it beats the reviewer's own pass per token** — the bar is comparative, not
  "does it ever find something real." It does find real things; so does the reviewer, for ~5% of the
  cost. **What would actually meet that bar:** the head-to-head runbooks already written for exactly
  this question — `specs/11-correctness-review-live-benchmark.md` (workflow vs. a real review on the
  same diff) and `specs/12-correctness-review-recall-validation.md` (recall against known-seeded bugs)
  — re-run with per-side token cost recorded alongside the findings, showing findings-per-token in the
  workflow's favour on diffs the reviewer alone had already passed. Absent that, an argument that it
  "would have caught X" is not evidence: the reviewer has to have *missed* X first.

  **Enforcement is instruction-only, deliberately.** By the lode-kt6g rule (below), an
  irreversible-and-public act earns a mechanical fence and a local-and-recoverable one earns
  instruction — a stray workflow run costs only tokens. More decisively, a `PreToolUse` hook *could not
  work here*: the forbidden call (inside `/code` Phase 2) and the deliberately retained one (a manual
  one-off, or `specs/11`–`specs/13`) are the same tool, the same `scriptPath`, from the same main
  session, so any deny broad enough to stop the first would destroy the second. Don't build one.

  **Consequences for dependent tickets.** `lode-arx1` (gate the workflow on diff content) was built and
  pushed before this decision and is now moot — a gate on a call that no longer happens. `lode-lgvv`
  (mergeNearDuplicates under-merges), `lode-m73d` (per-run telemetry), `lode-eltr` (no empty-range
  guard) and `lode-dwtp` (make the unverified path demonstrable) all remain *correct* descriptions of
  real defects in a script that is now off the hot path; all five are **deferred rather than closed**, so
  nothing is discarded if the workflow is ever revived for manual use at scale.

  **`lode-arx1`'s built branch is deliberately left on origin, and its stale `ready-for-code-review`
  label was removed (lode-rlyx's technical review).** `origin/land/lode-arx1` (`157e44b`) edits the very
  `/code` Phase 2 block this ticket deletes, so it can never merge cleanly again and must not be landed
  as-is; if the workflow is ever revived, that branch is a design reference, not a mergeable change.
  Deferring the ticket keeps it off `/land` (which queues on the `ready-for-land` label) and off
  `/code`'s stranded-review sweep (which filters `--status in_progress`), but the ticket was still
  carrying `ready-for-code-review` — inert only because of that status filter, and armed the moment
  anyone moved it back to `in_progress` to un-defer it, at which point a reviewer would have been
  dispatched at a moot branch and pushed it to `ready-for-land`. The label is gone; the deferred status
  is now the single thing holding it. Two residues are accepted, not bugs: `/land` §1a enumerates
  **every** `origin/land/*` ref for its stacked-branch graph, so a parked branch adds pairwise
  merge-base work to every pass forever (bounded, and the graph is only consulted for branches actually
  in the queue), and `/sweep` will list the five deferred tickets report-only each pass, which is the
  intended visibility.

  **Update (lode-blrl, 2026-08-09) — FULLY RETIRED: the script is deleted from the tree, and the five
  deferred tickets are closed. Everything above about the workflow being "kept on disk" and manually
  invocable is now historical.** lode-rlyx kept it for deliberate manual use on the reasonable argument
  that "a one-off review of a genuinely hairy diff" would justify it. **That did not happen.** In the
  thirteen days between lode-rlyx (2026-07-27) and this entry, the preserved-run directory
  (`~/.claude/projects/-home-dmklein-PROJECTS-lode/metrics/correctness-review/`) still held exactly the
  three runs from 2026-07-25 — zero manual invocations. Retaining it was costing a live bug (`lode-eltr`),
  four parked tickets, and a `/sweep` report line every pass, in exchange for a capability nobody reached
  for. `.claude/workflows/correctness-review.js` is therefore removed; `.claude/workflows/` is now empty
  and gone with it.

  **One artifact, not two — worth recording, because it was not obvious.** There is no
  `correctness-review` SKILL.md anywhere on disk and never was. The `correctness-review` entry that
  appeared in a session's available-skills list was generated from the `meta` block *inside* the workflow
  `.js` file, so deleting that single file removed both the Workflow and the apparent skill. Anyone
  reconstructing this should not go looking for a second file to restore.

  **Retrieval.** The full 29,680-byte source is one command away and always will be:
  `git show 974f832246cd4d42ca002f5bc8e21c40ad2148a6:.claude/workflows/correctness-review.js`. That SHA
  is the last commit that touched the file (lode-rlyx's own technical review). Deletion was chosen over
  an `attic/` copy deliberately: a 30KB script no test guards and no doc owns reads as live-but-mysterious
  to the next reader, whereas git is a perfectly good attic with a citation.

  **Tickets closed with it (all five, reversing the "deferred rather than closed" disposition above):**
  `lode-arx1` (gate on diff content — moot, gates a call that cannot happen), `lode-m73d` (per-run
  telemetry — its acceptance criterion was "every invocation *from /code* leaves a record", and there are
  none), `lode-lgvv` (mergeNearDuplicates under-merges), `lode-dwtp` (make the unverified path
  demonstrable), and `lode-eltr` (no empty-range guard). **`lode-eltr` deserves its own note**: it was
  briefly un-deferred *earlier in the same session* as this entry, on the correct-at-the-time reasoning
  that the manual retrospective mode was the workflow's only surviving exposed path and its empty-range
  fail-open therefore still bit. Full retirement removed that path minutes later, so it closed unbuilt.
  The un-defer was not wrong on its own facts; it was overtaken. Recorded rather than folded silently
  into the cleanup, per this file's append-only rule.

  **`specs/11`–`specs/13` are KEPT, and stamped.** Each of the three runbooks carries its own
  "Delete it once the result is recorded" exit condition, and every ticket they serve (`lode-905v`,
  `lode-p5gf`, `lode-eohb`, `lode-wtwb`) is closed — so by their own terms they were already deletable,
  independent of this retirement. They stay anyway (maintainer call): `specs/` is a numbered sequence and
  a `10` → `14` hole is a worse artifact for a reader than three stale runbooks. Each now opens with a
  **RETIRED — NOT EXECUTABLE** banner naming the deleted script and the retrieval SHA, so nobody follows
  a step into a file that is gone.

  **The bar for ever reconstructing this is now strictly higher than the one stated above, and that is
  intended.** "What would actually meet that bar" named re-running `specs/11`/`specs/12` with per-side
  token cost — which now presupposes reconstructing the script from the SHA first. A reconstruction is
  therefore a deliberate project, not a low-friction experiment. The comparative bar itself is unchanged
  and still binding: findings-per-token in the workflow's favour on diffs the reviewer alone had already
  passed. The reviewer has to have *missed* something first.

  **The `PreToolUse`-hook argument above is now moot, and no hook should be built.** That reasoning
  turned on the forbidden call (`/code` Phase 2) and the deliberately retained one (a manual one-off)
  being indistinguishable — same tool, same `scriptPath`, same session. With the script deleted there is
  no legitimate call left to protect, but there is also nothing to fence: the `scriptPath` does not
  resolve, so an attempt fails on its own. Enforcement stays instruction-only for the simpler reason that
  the target no longer exists.

  **`origin/land/lode-arx1` is DELETED, reversing the "deliberately left on origin" disposition above
  (maintainer instruction, 2026-08-09).** That branch was kept as a design reference in case the workflow
  was revived for manual use at scale. With the script deleted, it edits a `/code` Phase 2 block that no
  longer exists, for a script that no longer exists — a reference to two absences. It was at
  `157e44b20063e771676643a9a14111dd2ffb462b` and is gone from origin, which also retires the accepted
  residue noted above: `/land` §1a no longer pays pairwise merge-base work for a parked branch on every
  pass, forever.

  **Do not read that SHA as a promise of retrievability.** Unlike the deleted *script*, whose bytes are
  reachable from a commit on `trunk`'s own history, this commit is on no surviving ref — recording its id
  does not make it durable, and it is GC-eligible. What the branch *did* is described in prose in this
  thread, and that prose is the durable record; the branch content should be treated as gone. This is the
  distinction to keep in mind before citing any SHA as an archive: a commit reachable from a permanent ref
  is an archive, and a dangling one is a receipt.

  **Update (lode-vs7g): eliminating the collision (lode-em6v, above) closed the *invisible*-worktree
  half of the leak, but not the *proactive-cleanup* half.** lode-em6v's own acceptance criterion 1 —
  "a clean code-reviewer run and a clean rebase-pickup run leave NO worktree behind" — was satisfied
  only in the sense that the worktree is now always branch-attached and hence *reachable* by `/land`'s
  backstop 1; it was never actually **removed** on a clean run, only left for that backstop to sweep up
  later, once the branch **merges into `trunk`**. Two gaps followed directly from that: (1) a ticket
  reviewed or rebase-picked-up N times across N cycles left N such worktrees standing simultaneously,
  all waiting on the same eventual land; (2) an **escalated** ticket's branch never merges into `trunk`
  at all, so backstop 1 structurally cannot reach it — that worktree leaked **indefinitely**, until a
  human resolved the escalation and the branch eventually landed.

  **Fix: `/code`'s own orchestrating session reclaims the worktree, right after the subagent that used
  it returns — on *either* outcome (`ready-for-land` or `land-escalated`) — and *derives* which worktree
  that was, rather than being told.** Neither `code-reviewer` nor a rebase pickup can `git worktree
  remove` the worktree it is currently standing in, so `/code` (never itself worktree-isolated — it runs
  from the repo root, the same place `/land`'s own GC already runs its `git worktree remove --force`
  from) does the removal immediately after collecting that agent's result, per ticket, not batched to
  the end of a fan-out.

  The derivation is the load-bearing choice, and it falls straight out of lode-em6v: the agent's branch
  is always `land/<id>--<its-own-worktree-dir>`, so the **ticket id alone** recovers both the worktree
  path and the branch name from `git worktree list --porcelain`. An earlier draft had each agent
  *report* its path and branch in its final message and had `/code` act on that string; deriving instead
  is strictly better on the cases that actually leak. It needs no cooperation from the agent, so it
  still fires when the agent **crashed**, **escalated**, or returned a garbled path — whereas a reported
  string is exactly what a crashed agent never sends, leaving the very case this ticket exists to close
  (an escalated branch, which never merges into `trunk`, so backstop 1 can never reach it) uncovered a
  second time. It also reclaims **every** worktree a ticket accumulated across N review/pickup cycles,
  not just the last one, and it removes the trust boundary (and the path-validation guard that boundary
  would otherwise need). It cannot touch the **builder's** worktree: that is branch-named
  `worktree-agent-*`, never `land/<id>--*`, so the filter skips it by construction and `/land`'s
  `review_worktree` GC still finds it. **Update (lode-h1vn) — superseded, below: `/land` reclaims
  the builder's worktree via its backstop sweep now — the `review_worktree`-keyed loop is deleted.
  The guarantee is unchanged; only the mechanism is.**

  Two `git` behaviours this depends on, both verified live: `rtk` reformats `worktree list --porcelain`
  and breaks the field parse, so the reclaim uses **plain `git`** (same hazard as lode-9j7); and the
  agent harness **locks** a launch worktree while its agent runs (`locked claude agent <name> (pid …)`)
  and unlocks it on exit, so a **single** `--force` removes a finished agent's worktree but *refuses* a
  still-locked one — it fails safe. `-f -f` must not be used: it would override the lock and rip a
  worktree out from under a live agent.

  Safe on both outcomes, for the same reason the fetch-and-checkout architecture is: by the time either
  agent returns, its worktree holds nothing `origin/land/<id>` doesn't already have — a clean pass
  pushes first, and an escalation's aborted merge (rebase pickup) or reverted-to-green commit (reviewer)
  leaves the checkout an exact mirror of what is already on origin. `/land`'s backstops 1-4 are untouched
  and remain a *partial* net — they still only reach a worktree whose branch eventually merges into
  `trunk`, which is precisely why the reclaim above must not depend on the agent saying anything.
  Scope: `.claude/skills/code/SKILL.md` (one reclaim block, defined at step 0 and referenced by step 1
  and Phase 2), `.claude/agents/code-reviewer.md` and `.claude/agents/coding.md`'s rebase-pickup section
  (both now say plainly that they neither remove nor report their own launch worktree). Docs-only
  change, no code/tests affected — same shape as lode-em6v.

  **Update (lode-7ndi): the unlock-on-exit premise above is falsified in production.** "The harness
  locks a launch worktree while its agent runs and unlocks it on exit, so a single `--force` removes a
  finished agent's worktree but refuses a still-locked one" does not hold: one of two finished
  `code-reviewer` dispatches stayed locked for 10+ minutes after its completion notification, and a
  60-second retry loop of the single `--force` never cleared it. The lock's pid+starttime token turned
  out to be the **orchestrating session's own**, not the agent's — so while that session stays alive,
  nothing can prove the pid dead, and the lock is invisible to every liveness-based backstop for the
  whole session's lifetime. The single `--force` is kept, but it is no longer what makes the reclaim
  safe — the call **timing** is: the reclaim now runs only after the agent's own completion
  notification, the positive evidence that the agent has actually stopped, and it unlocks explicitly
  (only when the lock reason names that worktree's own directory) before the single-`--force` remove,
  rather than waiting on a harness unlock that may never come. Full rule:
  [`docs/agents-workflow.md`'s lode-7ndi discussion](agents-workflow.md#the-step-0-pickup-merges-it-never-rebases-lode-cln)
  and `scripts/code-reclaim-launch-worktree.sh`'s own header comment.

- **Builder worktree retention — kept as-is; the builder keeps its worktree through the whole
  build → review → land lifecycle, and `/land`'s GC still reclaims it only on a clean land (lode-3ci,
  a follow-up to lode-k5e/lode-8k3 above).** After the reviewer/rebase-pickup architecture change,
  nothing ever *reads* the builder's original worktree again after the push — the reviewer and the
  rebase pickup both fetch `origin/land/<id>` into their **own** fresh worktree instead. So the
  builder's worktree's only remaining function, for the rest of the lifecycle, is to sit on disk as a
  path for `/land`'s GC to `git worktree remove` once the ticket lands. That raised the obvious
  question: could the builder (or `/land`, earlier) reclaim it right after hand-off instead of waiting
  for land?

  **Decision: no change.** Three reasons. (1) **No proven problem.** A live check (2026-07-09, mid a
  heavy `/code` fan-out) found 20 worktrees on disk; every one not this session's own was either an
  active reviewer/rebase-pickup worktree with `land/<id>` checked out, or a builder worktree for a
  ticket still genuinely `in_progress` (`ready-for-code-review` or `needs-rebase`) — none belonged to
  an already-`closed` ticket. `/land`'s land-time GC is doing its job; there is no observed leak to fix
  by moving the reclaim point earlier, only a hypothetical reduction in *peak* worktree count that
  scales with fan-out width and review/land latency, not with which pipeline stage does the reclaiming.
  (2) **Real cost to change it.** Reclaiming right after hand-off would need `coding.md`'s hand-off step
  to stop recording a worktree the GC can still find (or `/land`'s `git worktree list` guard to accept
  "already gone" as the normal case rather than a machine-mismatch signal), plus edits to the repeated
  "I must NOT remove my worktree" invariant across `coding.md`, and to `land/SKILL.md`'s GC section and
  its "best-effort... on a clean land" framing — a wide blast radius for an unproven benefit, and it
  touches `/land`'s mechanics directly (the reason this was split out of lode-k5e to begin with). (3)
  **An existing mechanic depends on the worktree surviving past the build step**: `/land`'s bounce path
  explicitly keeps the worktree because "the rebuild ticket may still want the tree" — an early-reclaim
  policy would have to special-case that, not just the clean-land path.

  **Revisit trigger:** a *demonstrated* leak, not mere in-flight count — e.g., a worktree found rooted
  at an already-`closed` or long-abandoned ticket (GC actually missing one), or a concrete disk-pressure
  incident tied to worktree accumulation. If that happens, the two candidate fixes are (a) the builder
  reclaims its own worktree right after a clean hand-off (`ready-for-code-review`, gates green, pushed),
  accepting that `/land`'s GC then always no-ops for tickets built after the change, or (b) `/land`
  reclaims it one stage earlier, at the review→`ready-for-land` swap, instead of waiting for the land
  itself. Either requires updating `coding.md`, `code-reviewer.md`, and `land/SKILL.md`'s GC section
  together so the hand-off contract and the GC contract don't drift apart.

  **Update (lode-rapj, 2026-11-19):** the "Revisit trigger" fired, so "No proven problem" and "no
  observed leak" are stale. The `lode-r78` entry below ("The revisit trigger above fired") records
  `/land`'s GC missing `land/<id>`-branched worktrees and dangling `land/<id>` refs. Its fix extends
  the backstop sweep, not the builder's reclaim point, so the "Decision: no change" on the reclaim
  point stands.

- **The revisit trigger above fired: `/land`'s GC backstop was blind to `land/<id>`-branched
  worktrees, and to dangling local `land/<id>` refs (lode-r78, decided 2026-07-10).** The
  lode-k5e/lode-8k3 architecture change (above) means the reviewer and a rebase pickup each check
  `land/<id>` out into their **own** fresh worktree, not the builder's — exactly the new worktree shape
  the "no `land/<id>` branch is ever checked out in any worktree" note (above, describing the state
  *before* that decision) stopped being true of. `/land`'s per-ticket GC net only knows one worktree per
  ticket (`metadata.review_worktree`), and the lode-9j7 backstop sweep matched only
  `branch ~ /^worktree-agent-/` — so a ticket reviewed across multiple cycles left *extra*
  `land/<id>`-branched worktrees neither net could see, and they accumulated indefinitely (5 observed
  live on one pass, plus older ones rooted at already-`closed` tickets going back weeks — precisely the
  "worktree found rooted at an already-closed ticket (GC actually missing one)" trigger condition
  above). Local `land/<id>` branch refs had the same gap for a narrower reason: the per-ticket removal
  only runs `git branch -D` when it also finds a matching worktree, so a ref that lost its worktree by
  any other path lingered even after `origin/land/<id>` was deleted.

  **Fix (minimal, no architecture change):** extend the backstop sweep's branch match from
  `^worktree-agent-` to also match `^land/`, under the *same* `locked`+`merged-into-trunk` guard already
  used for `worktree-agent-*` (an in-flight `land/<id>` worktree is excluded because its branch hasn't
  merged into `trunk` yet, or because the worktree is locked mid-build/-review — never both false for
  live work). Add a second, independent backstop step that deletes any local `land/<id>` branch ref
  whose `origin/land/<id>` counterpart is gone: an in-flight ticket's remote branch always exists (only
  `/land` itself deletes it, only after landing/bounce/drop), so "remote absent" is sufficient signal on
  its own — no extra locked/merged check needed, since `git branch -D` already refuses harmlessly if the
  ref is still checked out in some worktree. See
  [`.claude/skills/land/SKILL.md`](../.claude/skills/land/SKILL.md#4-land-the-survivors).

  **Update (lode-jiyk): the branch-name-match half of the fix above was superseded.** lode-jiyk
  unified this backstop's worktree-sweep branch-name match (`^worktree-agent-`/`^land/`) with
  lode-mxeu's separate by-SHA/detached-worktree sweep into a single loop keyed on **HEAD-sha
  ancestry** (`git merge-base --is-ancestor <HEAD-sha> trunk`) plus `unlocked` — the worktree sweep
  matches no branch-name pattern any more. The **second backstop** decided here — deleting a dangling
  local `land/<id>` ref whose `origin/land/<id>` counterpart is gone — is a separate, bare-**ref**
  sweep, unaffected by that unification: it still matches `refs/heads/land/*` by name, and must, since
  `refs/heads/*` is shared with human branches. It was, however, amended by **lode-em6v**: it keys on
  an *exact* name match against origin's listing, so it now strips the worktree suffix
  (`${BR%%--*}`) before comparing — the "remote gone ⇒ stale" semantics decided here are unchanged.
  The lode-em6v update above has both stories in full (the unification, and why skipping that strip
  would turn this backstop into a ref shredder). Mechanism of record:
  [`.claude/skills/land/SKILL.md`](../.claude/skills/land/SKILL.md#4-land-the-survivors) §4 — verify
  any new claim against it, not against this entry.

- **Dead-lettered `refresh` jobs tombstone their external: a `worker.py` terminal-transition hook, not
  a reconcile sweep (lode-at8, decided 2026-07-09).** The gap: a `refresh` job that exhausts its
  retries and reaches `dead` left no record against the external at all — `head_snapshot_id` stayed
  `NULL`, indistinguishable from a draw-down still in flight. [externals.md](externals.md#draw-down-rules)'s
  "Fetch-outcome taxonomy" already documented "on `dead`, the caller writes a tombstone snapshot" —
  nothing had ever implemented that caller. **Chosen mechanism: (a) a `worker.py` dead-letter hook**
  (`register_dead_letter`, `src/lode/worker.py`), invoked once, in its own transaction, immediately
  after a job's status commits to `'dead'` — from *both* dead-letter gates (`run_one`'s max-attempts
  gate and `_reclaim_stale_running`'s crash-reclaim gate). `refresh` registers
  `_refresh_dead_letter_hook`, which calls `lode.externals.ingest_snapshot` with
  `status='tombstone'` and a body carrying the job's `last_error`, under the exact same convention a
  PERMANENT (non-retrying) fetch failure already uses — no schema change. **Rejected: (b) a
  `reconcile.py` sweep** for dead `refresh` jobs with no tombstone — cheaper (no worker change) but
  introduces a lag (a dead-lettered URL stays indistinguishable from "in flight" until the next
  reconcile pass) and a second module that has to know about `externals`/`snapshots` shape, on top of
  `lode.drawdown`/`lode.externals` already owning that. **Generalization deferred, not built:** the
  hook registry is per-job-type (mirrors the existing `HandlerFn`/`_REGISTRY` run-handler pattern), so
  `embed`/`enrich` could register their own dead-letter hooks later, but neither needs one today —
  `lode-bvg` (the sibling "`failed` vs `dead` under-observed" ticket) resolved by fixing a *read*
  predicate (`enrichment_view._enrichment_state`), not by adding a write-side dead-letter effect.
  **Accepted gap:** the hook's tombstone write is a *separate* transaction from the status-to-`dead`
  UPDATE (never nested — mirrors this codebase's existing "sequential, not nested" composition of
  standalone-transactional functions, e.g. `lode.drawdown.refresh_external`'s own
  ingest-then-repoint sequence); a crash between the two commits leaves a job `'dead'` with no
  tombstone yet. Narrow and accepted — the job row's own `last_error` already carries the diagnostic,
  and nothing sweeps this specific gap today. **Also decided: no "leave prior content alone" carve-out.**
  If an external already has an `ok` head snapshot and a *later* refresh (`lode-w0h.6`'s staleness
  policy, not the paste-triggered first draw-down) exhausts retries, the hook still moves the head to
  a tombstone — `docs/externals.md`'s TRANSIENT-failure row commits to writing a tombstone on `dead`
  unconditionally, and the alternative (silently keeping stale "known-good" content live while its
  own refresh machinery has given up on it) is a worse failure mode to ship silently. Revisit if this
  proves too aggressive once `lode-w0h.6` ships and staleness re-fetches are common.

- **Dead-letter recovery ownership — settled: two mechanisms, split by job type, no overlap
  (lode-621, cross-referencing lode-at8).** Both tickets are instances of the same defect shape — a
  job reaching the terminal `dead` status (max retries exhausted) with nothing observing or acting on
  it — but for two different job types, and the right recovery action differs per type:
  - **`embed` jobs (lode-621) → owned by `reconcile._embed_gap_step`'s periodic sweep.** A dead embed
    job means only that the *async* attempt to vectorize a still-valid body failed; the body itself
    (a note version or an external snapshot) is untouched and still embeddable. A blind periodic
    re-enqueue is a safe, cheap, idempotent recovery (`ON CONFLICT DO NOTHING` against
    `idx_jobs_live`) — no per-job-type hook is needed. lode-621 extended this existing sweep (already
    the mechanism for notes) with a snapshot arm, so a dead embed job on an external's current
    snapshot is now re-enqueued exactly like a note's version — closing the gap that made a
    lode-w0h.8-mirrored snapshot silently vector-less forever once its embed job died.
  - **`refresh` jobs (lode-at8) → owned by a worker terminal-transition hook.** A dead `refresh` job
    means the URL is *permanently* unfetchable (retries already exhausted the backoff chain); blindly
    re-enqueueing the same fetch forever would not converge, so instead the terminal transition writes
    a durable **tombstone snapshot** recording the failure, distinguishing "permanently dead" from "draw-down
    still in flight." That needs a hook fired at the exact moment a job goes `dead` (a periodic sweep
    would only add unbounded discovery lag to a failure that is already final) — lode-at8's `worker.py`
    dead-status-transition hook, registered per job type (mirroring the existing job-handler `_REGISTRY`
    shape), fired sequential-not-nested immediately after the `dead` status commit.

  **Why this doesn't collide:** the two mechanisms watch disjoint job-type sets (`embed` vs.
  `refresh`) and take disjoint actions (retry-by-re-enqueue vs. record-permanent-failure). Nothing
  implements the same recovery twice. If a *third* job type's dead-letter needs recovery, the fork is
  this: "is the underlying content still valid and cheap to retry?" → sweep; "is retrying pointless and
  the interesting fact is that it's permanently dead?" → terminal-transition hook.

- **Dead-letter recovery classification lives in `worker`, and the per-type *remediation prose* lives
  at the registration site (lode-tr3i, decided 2026-08-10).** `src/lode/cli/status.py` used to declare
  both halves of the taxonomy as its own frozensets (`{embed, enrich}` self-healing, `{refresh}`
  terminal), so adding a job type meant editing four places. Settled: `worker.dead_letter_recovery(
  job_type)` returns `"terminal" | "self_healing" | "unclassified" | None`, derived from the registries
  that already decide runtime behavior (`_DEAD_LETTER_HOOKS`, `jobs.DERIVE_JOB_TYPES`, `_REGISTRY`) —
  no hand-listed table, and `None`/`"unclassified"` both fall to the renderer's conservative
  "unknown, needs manual follow-up" arm rather than a safe-looking default. **The review's addition:**
  classifying by registry alone would have made *every* terminal type inherit `refresh`'s "re-add the
  URL" hint — exactly the inheritance lode-tix0 removed, reintroduced one layer up. So the advice
  itself is declared with the hook: `register_dead_letter(job_type, hook, remediation=...)` records
  plain prose (no console markup — `worker` knows nothing about rendering) which `status.py` reads via
  `dead_letter_remediation()`. A terminal type that declares no advice gets the renderer's generic
  fallback. Net: adding a job type needs the schema `CHECK` plus a worker registration and nothing
  else; no job-type name remains in the CLI's dead-letter hint logic. **Known residual:** the
  self-healing hint's prose still names `embed`/`enrich` and `lode reembed`/`lode reenrich` — that
  hint is irreducibly type-specific (its `no_egress` caveat is enrich-only), so it was deliberately
  left alone rather than half-genericized.

- **`/land`'s worktree backstop 1 predicate widened from "merged into trunk" to "merged into trunk OR
  captured on origin" (lode-amif, a residual gap surfaced by lode-vs7g's own review).** lode-vs7g made
  `/code`'s orchestrating session eagerly reclaim a reviewer's / rebase-pickup's launch worktree right
  after the subagent returns, on either outcome (`ready-for-land` or `land-escalated`) — closing the
  steady-state leak. What it explicitly could not close: backstop 1's own predicate
  (`.claude/skills/land/SKILL.md` Section 4), `unlocked AND HEAD-sha is-ancestor-of trunk`, is never
  satisfied by an **escalated** branch (it never merges into `trunk` by definition — that's what
  "escalated, held for a human" means). So if the `/code` session itself dies **before** it can run its
  own eager reclaim (a crash mid-fan-out), the worktree leaks **indefinitely** — the same failure
  lode-vs7g exists to prevent, one level up, and structurally unreachable by the trunk-only backstop.

  **Decision: widen the predicate's real invariant from "merged into trunk" to "already captured
  elsewhere," and test it via a second arm.** "Merged into trunk" was always a stand-in for "this
  worktree's content is safely captured elsewhere, so removing it loses nothing" — never the goal
  itself. A reviewer/rebase-pickup worktree satisfies that real invariant by construction the moment it
  has pushed to `origin/land/<id>` (lode-k5e/lode-8k3), regardless of whether the branch ever lands.
  Backstop 1's loop now reclaims a candidate if `git merge-base --is-ancestor "$SHA" trunk` **or** — for
  a branch-attached worktree — `git merge-base --is-ancestor "$SHA" "origin/${BR%%--*}"` (the `${BR%%--*}`
  strip maps the lode-em6v worktree-uniqueness suffix `land/<id>--<worktree-dir>` back to the bare
  `origin/land/<id>` ref, the same mapping backstop 2 already applies). A detached worktree (no branch
  name to resolve) and a builder's own `worktree-agent-*` worktree (never pushed to origin — no origin
  counterpart exists, so the ancestor test simply fails) are unaffected by the new arm; it is `false`
  for both, leaving their behavior exactly as before.

  **Accepted, not newly introduced — and benign on this arm: the zero-divergence residual (lode-9hgu)
  cannot reach a *live* reviewer/rebase-pickup worktree, because the harness locks it.** A
  reviewer/rebase-pickup worktree, freshly checked out at `origin/land/<id>`'s current tip, is trivially
  "an ancestor of" that same tip from checkout until its first local commit — during that window the new
  arm's ancestry test reads true even though nothing new has been pushed. What stops the sweep there is
  the loop's existing `locked` filter: **the Claude Code harness locks every `isolation: worktree` launch
  worktree for the lifetime of the agent standing in it** (lock reason `claude agent <name> (pid <n>
  start <n>)`, released when the agent exits). Neither `.claude/agents/code-reviewer.md` nor `coding`'s
  rebase pickup calls `git worktree lock` itself — that is why an earlier draft of this entry recorded
  them as "unlocked" — but both *run inside* such a worktree, so a live one is `locked` in practice and
  the awk filter drops it before the predicate is ever evaluated. (`coding.md` additionally takes an
  *explicit* lock on its producer build worktree, per lode-oqr, because it unlocks again at its first
  commit — earlier than the harness would.) Verified against a running reviewer during this ticket's own
  technical review: `git worktree list --porcelain` reported the reviewer's worktree `locked`, with the
  harness's pid-keyed reason, though the reviewer never locked anything itself.

  **Update (lode-t76f, 2026-11-17): `coding.md` takes no explicit lock any more.** With the harness
  lock already present, that lock call exited 128 and took nothing, and the matching unlock removed
  the harness's lock. See the `lode-t76f` entry below.

  So the widened arm can only reach an **exited** agent's worktree, which at zero divergence holds
  nothing but uncommitted, ungated scratch from a run that never finished — while the authoritative
  content sits on `origin/land/<id>` and the ticket is re-reviewed from there. That is *precisely* the
  worktree this widening exists to reclaim, so the residual is benign here, unlike on the trunk arm
  (where the same proxy destroyed two live builds before lode-oqr added the explicit lock). **lode-9hgu
  has since landed (6591ba9)**. It did not *replace* the "merged"/"captured" proxy — both ancestry arms
  still run, and still decide candidacy — it added a real dirty-tree guard (`git -C "$WT" status
  --porcelain`) directly below them in the loop, gating **both**: a worktree that is captured yet dirty
  is KEPT, not reclaimed. See the entry below and the loop itself in
  `.claude/skills/land/SKILL.md`. lode-9hgu's build correctly relied on the harness lock rather than
  duplicating it: "code-reviewer / land-review worktrees do not lock" is true only of the *agent docs*,
  not of the *running system*, so lode-9hgu did not add a doc-driven `git worktree lock` to
  `code-reviewer.md` — that would have duplicated the harness lock and, having no pid to key staleness
  on, would not have been released if the agent died, reopening the very indefinite leak lode-amif (this
  entry) closes.

  Scope: `.claude/skills/land/SKILL.md` Section 4 (backstop 1's loop and its surrounding prose) plus
  this entry. Docs/prompt-only — no Python code changed.

- **`/land`'s worktree-reclaim backstop now guards on the ACTUAL invariant (dirty tree), not just the
  "merged into trunk" proxy that reads TRUE at zero divergence (lode-9hgu, decided/built 2026-07-13,
  cross-referencing lode-oqr/lode-jiyk/lode-amif).** lode-jiyk's unified backstop (`.claude/skills/land/SKILL.md`
  Section 4) reclaims any unlocked worktree under `.claude/worktrees/` whose HEAD-sha is an ancestor of
  `trunk`. That predicate is a *proxy* for the real safety question ("is this work captured
  elsewhere"), and the proxy is exactly wrong at zero divergence: a worktree freshly branched off
  `trunk` HEAD is trivially "merged" before a single commit exists, so its live, uncommitted working
  tree reads as safe to `--force`-remove. lode-oqr closed this gap only for the `coding` producer
  (which locks its worktree before writing and unlocks after its first commit). The system has exactly
  **two** lock sources, and between them they leave three worktree classes holding no lock at all by the
  time the sweep sees them: the harness locks a *live* `isolation: worktree` agent's worktree for that
  agent's lifetime and *releases it on exit*, and `coding.md` locks the pre-first-commit window — so an
  interactive `EnterWorktree` session, a human's hand-made worktree (which `CLAUDE.md` *mandates* for
  all work), and an **exited** agent's leftover scratch are all unlocked. Each of those, sitting at
  trunk HEAD with uncommitted edits, was a live candidate for the lode-oqr failure mode (which
  destroyed two builds' uncommitted work) every time `/land` ticked (it self-paces on a 5-minute loop).

  **Update (lode-t76f, 2026-11-17): one lock source now, the harness.** `coding.md` no longer locks
  or unlocks its build worktree, and "releases it on exit" was already found unreliable
  (`lode-7ndi`). See the `lode-t76f` entry below.

  **Considered:** (a) add a dirty-tree guard testing the actual invariant directly; (b) narrow the
  path guard to a harness-owned directory convention (e.g. `.claude/worktrees/agent-*`) — rejected,
  re-introduces a name dependency lode-jiyk exists to eliminate, and does not protect an *interactive*
  `agent-*` worktree, the likelier victim; (c) require every worktree-creating path to raise
  `git worktree lock` (spread lode-oqr's protocol beyond `coding.md`) — rejected, most places to keep
  in sync and cannot cover a human's manual `git worktree add`; (d) accept and document only —
  rejected, leaves a P1 that destroys uncommitted work. **Chose (a).**

  **Fix:** the generalized backstop loop now checks `git -C "$WT" status --porcelain` immediately
  after the existing `merge-base --is-ancestor` check, and skips (keeps) the worktree unless that
  command both succeeds AND prints nothing. Scoped to *that* loop only — the per-ticket removal loop
  earlier in the same section reaches a much narrower candidate set (its `--force` is keyed to
  `metadata.review_worktree` on a ticket that *just landed this pass*, and nothing ever writes an
  interactive or hand-made worktree's path into a ticket's metadata, so it cannot reach one), and the
  P1 was deliberately not made to carry a rider. **That exemption is narrower than it first reads, and
  is tracked in lode-h1vn:** "the content is provably on trunk" is a claim about the *branch tip* that
  merged, not about the *working-tree state of that directory* at GC time — and the per-ticket loop has
  neither a `locked` check nor a dirty check, so it force-removes unconditionally. Same primitive, same
  risk class, only one loop fails safe. The fix there is not simply "add the same guard" (a dirty-guard
  could silently no-op the per-ticket cleanup entirely, re-opening the very leak Section 4 exists to
  close), which is exactly why it is its own ticket. **Resolved by lode-h1vn (below): the per-ticket
  loop was deleted outright rather than guarded — see that entry for the measurement that ruled out the
  silent-no-op risk and the reasoning for why deletion, not guarding, was the simpler correct fix.**

  **The guard is coupled to `.gitignore`, and that coupling is load-bearing.** `status --porcelain`
  reports *untracked* files too, and a finished builder worktree is full of them: `venv/` (every
  producer runs `scripts/python-init.sh` in its own worktree), plus `.nox/`, `__pycache__/`,
  `.pytest_cache/`, `.ruff_cache/` and setuptools-scm's generated `src/lode/_version.py`. All of those
  are gitignored today, so a real, finished builder worktree reads *clean* and is still reclaimed —
  verified against every live worktree on the build machine when this landed. But if a build artifact
  ever stops being ignored, **every** worktree reads dirty, and this backstop silently stops reclaiming
  anything at all (it fails safe, so it leaks worktrees rather than destroying work — the failure is
  quiet, not dangerous). If worktrees ever start accumulating with no explanation, suspect `.gitignore`
  before suspecting this loop.

  **Fail-safe, not fail-open — the same class of bug this decision exists to fix, one level down.**
  `git -C "$WT" status --porcelain` prints nothing both when the tree is clean and when the command
  itself errors (missing directory, corrupt worktree admin entry, unreadable `.git` file, …). A naive
  emptiness test alone would therefore fail *open* on error and reclaim anyway — exactly the "the
  proxy reads the wrong way at the edge" mistake this decision exists to close. The guard captures the
  command's own exit status separately from the emptiness test
  (`STATUS=$(git -C "$WT" status --porcelain 2>&1) && [ -z "$STATUS" ] || continue` — a command
  substitution assignment inherits the command's exit code), so an error is treated identically to
  "dirty": skip, keep the worktree.

  **Accepted residual, unchanged from before this fix:** a *clean* worktree at trunk HEAD that raises
  no lock — a human's hand-made worktree they happen to be sitting in, or an exited agent's clean
  leftovers — is still reclaimed by the ancestry+clean predicate; nothing is destroyed (the tree is
  clean), the directory simply vanishes out from under whoever is standing in it. This does *not*
  extend to a **live** harness agent's worktree, which the harness locks for the agent's lifetime (see
  the paragraph below) and which the backstop's `!locked` filter therefore drops before the predicate
  is ever evaluated. The failure direction this decision moves the whole backstop to is "remove an
  empty checkout, never destroy uncommitted work" — that trade is intentional and not being chased
  further here.

  **Open, not settled by this ticket [Likely, not Certain]:** whether a hard crash of the Claude Code
  host process leaves stale pid-keyed `git worktree lock`s behind. If it does, the harness's own lock
  (held for the lifetime of an `isolation: worktree` agent, released on exit — verified live against a
  reviewer's own worktree during lode-amif's review) would cause backstop 1 to skip those worktrees
  entirely, and the crash-mid-fan-out leak lode-amif targets would still not be reached by this
  backstop (though the dirty-tree guard above would still hold if the crashed worktree also happens to
  be dirty, which is the common case for a build that crashed mid-edit). Confirm empirically if this
  ever needs chasing further; not a blocker for this decision.

- **`/land`'s per-ticket worktree GC loop was DELETED, not guarded — the generalized backstop now owns
  all local worktree/branch reclaim (lode-h1vn, decided/built 2026-07-14; folds in lode-ux1n's
  acceptance criteria as a duplicate).** lode-9hgu (above) added a dirty-tree guard to the *generalized*
  backstop but deliberately left `/land`'s separate **per-ticket** GC loop (`.claude/skills/land/SKILL.md`
  Section 4, ~line 539 before this change) untouched — it read `metadata.review_worktree`/`review_branch`
  off each just-landed ticket and ran `git worktree remove --force` unconditionally, with neither a
  `locked` check nor a dirty check, sharing the exact destructive primitive and risk class the
  generalized backstop had just been guarded against. lode-9hgu's own justification for the exemption
  ("the content is provably on trunk already") answered a different question than the one that
  matters: that claim is about the *branch tip* that merged, not the *current working-tree state* of
  that same directory at GC time.

  **The ticket named three options:** (1) add lock+dirty guards to the per-ticket loop; (2) delete the
  loop outright and let the generalized backstop own all worktree GC (flagged by the ticket itself as
  "probably right," since the backstop's candidate set already subsumes the per-ticket loop's — same
  `.claude/worktrees/` path prefix, and a landed ticket's worktree HEAD is by construction an ancestor
  of trunk the moment this pass's `--no-ff` merge lands); (3) accept and document.

  **MEASUREMENT BEFORE THE DECISION (lode-ux1n's AC1, binding):** the standing worry — stated explicitly
  in lode-9hgu's own decision record — was that a dirty-tree guard here could *silently no-op the entire
  per-ticket cleanup*, because this repo's beads pre-commit hook re-exports and re-stages
  `.beads/issues.jsonl` on every commit, and a producer's/reviewer's final `bd update` (labels, claim)
  happens *after* their last commit. If that write routinely left the working tree dirty, a naive
  `status --porcelain` guard would match *every* worktree and convert a cleanup into a permanent leak
  while looking like it worked — a guard that leaks everything is not a guard. This was checked against
  real state rather than reasoned out: `git -C "$WT" status --porcelain` was run against the **real**,
  live builder worktree for lode-amif (`metadata.review_worktree`, post-build, at the time still
  `needs-rebase`) and the **real** reviewer worktree for the same ticket (`land/lode-amif--<dir>`, one
  commit ahead — the reviewer's own fix already applied). **Both came back empty (clean).** Scanning all
  8 worktrees live on the build machine at measurement time, the *only* dirty one was a currently
  **locked**, live, mid-merge-conflict worktree — already excluded by the `locked` check before a dirty
  check would ever run. Root cause of why the feared jsonl-drift scenario doesn't materialize in
  practice: a `bd update` writes to the Dolt DB only; `.beads/issues.jsonl` on disk is regenerated,
  staged, and committed *only* by the pre-commit hook, which fires at commit time, not at bd-write time
  — so a bd write with no subsequent commit leaves the tracked file exactly as it was at the last
  commit (stale relative to the DB, but byte-identical to what git already has), and `git status` reads
  clean. This measurement is what makes option (1)'s guard — and by extension option (2)'s deletion,
  which relies on the *same* already-guarded backstop — safe rather than a leak waiting to happen.

  **RE-VERIFIED AT REVIEW, because this claim is the linchpin and the repo contradicts itself about it.**
  The builder's measurement observed that finished worktrees *are* clean; it did not, on its own, prove
  *why* — and "the file matches HEAD" is equally consistent with a competing explanation (that `bd` does
  churn the export, but something scrubs it). Those two were separated directly: inside an agent worktree,
  a `bd` **read** and then a real `bd` **write** were each followed immediately by `git status --porcelain`
  **in the same shell invocation** — so no `Stop` hook could intervene — and the tree was **empty both
  times**, while the write itself was confirmed to have landed in Dolt. The stated root cause therefore
  **holds**: a bd write goes to Dolt and does not touch the tracked `.beads/issues.jsonl`.

  **But the claim is CONTESTED elsewhere in this repo, and that is now a live coupling rather than
  trivia.** `/land`'s own SKILL.md Section 3 (~line 354) asserts the opposite — *"any `bd` read
  regenerates the passive `.beads/issues.jsonl` export and leaves it **staged**"* — and defensively runs
  `git restore --staged --worktree .beads/issues.jsonl` before every merge; `.claude/skills/release/SKILL.md`
  has a whole section for a recurring lone `M .beads/issues.jsonl`; and `.claude/settings.json` carries a
  `Stop` hook whose entire job is *"Discarding passive bd export churn."* Either those are **stale** (bd's
  behavior changed) or the churn is version/config/path dependent. It matters because the clean-tree gate
  is the **only** thing standing between a finished builder worktree and reclaim, and — since this ticket
  deletes the per-ticket loop — there is no second net and no alarm: if `bd` ever *does* leave a staged
  export in a builder worktree, **every** worktree reads dirty, the sweep reclaims **nothing**, and it
  does so silently. Not resolved here (the deletion is safe under measured behavior); tracked by
  **lode-bns3**, whose deeper fix dissolves the coupling rather than documenting it — exclude the passive
  export from the gate outright, since by invariant (`import.auto: false`, lode-6ra) it is *never* work,
  and every other clean-tree check in the repo already excludes it.

  **RESOLVED by lode-bns3.** Reconciled, not just patched: the generalized backstop's clean-tree gate
  (`SKILL.md` Section 4) now **excludes** `.beads/issues.jsonl` / `.beads/interactions.jsonl` from the
  cleanliness judgment outright (`:(exclude)` pathspecs on the `status --porcelain` guard), so a staged
  or modified export, from whatever cause, present or future, can never zero out the sweep on its own;
  the coupling is *dissolved*, not merely documented. It **excludes** rather than restoring (the build's
  first cut mirrored Section 3's restore; changed at review): Section 3 must genuinely *clean* the index
  or its `git merge --no-ff` refuses to run, whereas the GC loop only needs to *judge*. Restoring would
  have made a read-only judgment **write into candidate worktrees — including the dirty ones it then
  decides to KEEP**, silently discarding their export churn as a side effect of merely looking at them;
  exclusion has zero blast radius, which is the right posture for a loop that ends in `--force`. It also
  sidesteps a trap the restore form walked into: `git restore` aborts *wholesale* on an unmatched pathspec
  and would restore *neither* file (silently, under `|| true`) for a candidate sitting at a commit that
  predates one of these paths — a stale leftover worktree being exactly what this backstop reclaims.
  Separately, Section 3's own claim ("any `bd` read regenerates … and leaves it
  staged") turns out to be the overstatement that produced the apparent contradiction in the first place:
  measured a third time, independently (a bare `bd show`/`bd ready` **and** a real `bd update` write),
  a worktree still reads clean — bd writes go to Dolt, and the tracked jsonl is regenerated+staged by
  the **pre-commit hook at commit time**, not at `bd`-call time. Section 3's text is corrected
  accordingly, and its restore is **kept**, not deleted.

  **The positive cause remains UNESTABLISHED, and the record says so deliberately.** The obvious next
  move — name `bd dolt pull` as "the real cause" and move on — was tried and **rejected at review**:
  bd-sync discipline names `bd dolt pull` only as an explicit *defensive assumption* ("on the assumption
  it may be staged even when `git diff` says otherwise"), never as a measurement, and a direct attempt to
  reproduce it staged nothing. Replacing one confidently-wrong causal story with another — in prose about
  a `--force`-wielding loop — is the very defect this entry exists to close, one step removed (the
  lode-9i2p pattern — see the [gate exit-code
  contract](agents-workflow.md#gate-exit-code-contract-012-lode-jhry) for the canonical statement of
  that rule: inventing a plausible machine-level cause is worse than an admitted gap). Crucially,
  **nothing depends on the answer**: the export is by invariant never work (`import.auto: false`,
  lode-6ra), so restoring it unconditionally is correct *whatever* the trigger is — which is precisely
  why the restore is the right fix for an unestablished cause, rather than a reason to keep hunting one.

  Verified end-to-end by **executing the loop** against a synthetic five-worktree fixture set (not by
  reading it): a worktree whose only dirt is a staged `.beads/issues.jsonl` is now correctly reclaimed
  (previously silently skipped — the exact regression this entry flagged); one with genuine uncommitted
  content is still correctly KEPT (exclusion narrows what counts as dirt, it does not mask real dirt);
  not-merged and locked worktrees are still kept; and the buckets partition the candidates exactly.

  The sweep also now emits one summary line per pass (`worktree GC: reclaimed X of Y candidate(s) …
  (skipped: locked=.., not-merged=.., dirty=..; failed=..)`), so a regression that zeroes out GC reads as
  visibly different from "nothing to do," closing the observability gap this entry also flagged. `failed`
  is a bucket of its own because the count is taken from `git worktree remove`'s **actual exit status**:
  incrementing `reclaimed` merely for *attempting* the removal (the build's first cut) would let the
  summary report "reclaimed N" when every removal had failed and nothing was reclaimed at all — the
  observability feature lying in precisely the direction it exists to expose.

  **Also caught at review — a `--force` hole the observability change itself opened.** Counting the
  `locked` skips meant moving the `locked` test out of `awk` (where it had been a filter) into the shell
  loop, reading four tab-separated fields. Tab is IFS *whitespace*, so `read` collapses adjacent tabs and
  does **not** preserve an empty *middle* field — and `branch` is empty for a **detached** worktree (a case
  the loop explicitly supports). A detached worktree's line therefore shifted every field left: `$BR`
  swallowed the locked flag, `$LOCKED` read empty, `[ "$LOCKED" = "1" ]` was false, and a **locked, live
  agent's worktree would have sailed past the locked gate into `git worktree remove --force`** — the exact
  rip-it-out-from-under-a-running-agent harm of the pre-lode-oqr disaster, reopened by a change whose only
  goal was observability. Fixed by ordering the fields so the one possibly-empty field (`branch`) is
  **last**, where an empty value is a harmless trailing delimiter. Recorded because the lesson generalizes:
  a purely "additive" observability change reached into a destructive gate's control flow, and the bug was
  invisible to reading — it took executing the actual `read` against a synthetic detached-worktree line.

  **Chose (2), not (1).** Once the measurement ruled out the silent-no-op risk, (1) and (2) are safe in
  the same way, but (2) is strictly simpler: no new guard to write, test, or keep in sync with the one
  the generalized backstop already carries, and no per-ticket `review_worktree`/`review_branch` metadata
  trust (which can drift) where the backstop already does better — it discovers the worktree and its
  branch directly from `git worktree list --porcelain`, live, every pass. The `git push origin --delete
  "land/$id"` remote-branch cleanup that lived in the same per-ticket loop was **kept**, unchanged and
  still per-ticket: deleting a remote ref carries none of the destroy-uncommitted-work risk this ticket
  is about, so it never needed a guard and isn't the generalized backstop's job (it doesn't touch remote
  refs at all).

  **Verification that the cleanup is not neutered (lode-ux1n AC3):** since no ticket happened to land
  during this build to observe an actual reclaim, the exact backstop predicate (`locked` → skip;
  `merge-base --is-ancestor $SHA trunk` → keep if false; `status --porcelain` → skip if non-empty or
  erroring; else reclaim) was evaluated read-only against all 8 live worktrees. It correctly kept every
  not-yet-merged and every locked worktree, and the lode-amif builder worktree — clean, unlocked, and
  blocked from reclaim *only* by not yet being merged (it was mid-`needs-rebase`, not landed) — would
  satisfy every remaining condition (unlocked, clean) the instant its ancestry condition is met by
  landing. No live-fire test of an actual `--force` removal was performed, deliberately: destructively
  reclaiming another concurrent agent's real, in-use worktree to manufacture a positive case was not an
  acceptable price for this verification, and none was needed — lode-9hgu's own landing already
  regression-tested the backstop loop itself (mutation-tested against every acceptance case); this
  ticket only had to confirm the *candidate set* now includes what the per-ticket loop used to cover,
  which the dry-run against real worktrees does.

  **"Subsumes" is true of the CANDIDATE set, NOT the RECLAIMED set — the cleanup is strictly WEAKER
  than before, and that must not be glossed.** The backstop *considers* every worktree the per-ticket
  loop did (confirmed at review: a landed ticket's builder worktree is always under
  `.claude/worktrees/`, is unlocked by then, and its HEAD — the recorded `review_head` — is by
  construction an ancestor of `trunk` once the pass merges the branch; verified against four really
  landed tickets, lode-9hgu/nggm/vs7g/9i2p, all YES). But the backstop then applies three gates the old
  loop did not — `locked`, clean-tree, and HEAD-ancestry — so what it actually *removes* is a strict
  **subset** of what the old loop removed. Worktrees **can now accumulate in cases where they
  previously did not**. Three cases, all failing in the safe direction (leak a directory rather than
  destroy uncommitted work):
  1. **DIRTY** — a landed builder worktree with uncommitted state is now **kept**; the old loop
     force-removed it. This is a **permanent** leak, not a deferred one: the tree stays dirty, so every
     later pass skips it too and nothing else ever reclaims it — it needs a human to inspect and remove.
     Measured to be rare (see the measurement above), and keeping it is the *correct* call: a dirty tree
     holds work captured nowhere else. This is the trade lode-9hgu already made; it is only *new* here
     in that the per-ticket loop used to be exempt from it.
  2. **LOCKED** — a landed ticket's worktree that is `locked` at GC time is no longer force-reclaimed;
     see the dedicated paragraph below.
  3. **NOT-ANCESTOR** — a landed ticket's builder worktree whose HEAD carries commits that never
     reached `origin/land/<id>` is now kept. Strictly speaking this one is a **bug fix wearing the
     costume of a regression**: the old loop removed such a worktree *and* `git branch -D`'d its branch,
     destroying those unpushed commits outright. It is listed here only because it is a case where GC no
     longer reclaims — nobody should "restore" it.

  Note the weakening is intrinsic to the **guards**, not to the deletion: option (1) — add lock+dirty
  guards to the per-ticket loop — produces the identical weakening. Only option (3), accept+document,
  preserved the old reclaim behavior, and it does so by keeping a P2 that destroys uncommitted work.

  **This RAISES the stakes of the `.gitignore` coupling lode-9hgu recorded.** The clean-tree gate reads
  clean on a finished builder worktree *only* because its untracked build junk (`venv/`, `.nox/`,
  `__pycache__/`) is ignored. Un-ignore any one of them and every worktree reads dirty, so the backstop
  reclaims **nothing** — and there is no longer a per-ticket loop as an unguarded second net. A
  `.gitignore` regression now silently disables *all* local worktree GC at once, where before it only
  degraded the backstop.

  **`review_worktree`/`review_branch` were VESTIGIAL at this point — written by `coding.md`, read by
  nobody.** The deleted loop was their only GC consumer; the backstop discovers worktrees live off
  `git worktree list --porcelain`, and `/code`'s own reclaim *derives* its target from the ticket id
  rather than trusting a recorded path (lode-vs7g). The stale cross-references that claimed `/land`'s
  GC "keys off `review_worktree`" were corrected at review across `.claude/skills/code/SKILL.md`,
  `.claude/agents/coding.md`, `.claude/agents/code-reviewer.md`, and `docs/agents-workflow.md` — the
  *guarantee* those docs protect (the builder must not remove its own worktree; `/land` reclaims it on
  a clean land) is unchanged; only the mechanism is. Whether to stop writing them was deferred to
  **lode-2m89** — resolved below, at the end of this file: the fields are retired outright.

  **The `locked`-worktree question, answered (lode-ux1n AC5):** yes, deleting the per-ticket loop means
  a landed ticket's worktree that happens to be `locked` at GC time is no longer force-reclaimed — this
  *is* a real, deliberate behavior change (the old per-ticket loop ignored lock state entirely). Is it
  reachable in practice? **Believed unreachable under the current architecture, not proven impossible:**
  `coding.md` unlocks a builder's worktree immediately after its first commit and never re-locks it, and
  the harness's own lock is scoped to a *live* `isolation: worktree` agent — the producer that built a
  ticket has already exited (its task ended) by the time that ticket reaches `ready-for-code-review`,
  let alone `ready-for-land`. The only way a landed ticket's *builder* worktree could be locked at GC
  time is if some other agent were later re-entered into that exact worktree, which nothing in the
  current design does (every task gets its own fresh worktree). If this residual is ever hit in
  practice, the correct behavior is the one this change produces anyway: leave a locked, in-use worktree
  alone rather than force-remove it out from under whoever holds the lock — per the ticket's own
  framing, "arguably the correct behavior."

  **Update (lode-t76f, 2026-11-17): reachable now.** The builder no longer unlocks, so a landed
  builder's worktree is locked at GC time whenever the harness left its launch lock behind
  (`lode-7ndi`) and the orchestrating session is still alive. The sweep keeps it until that session
  ends. See the `lode-t76f` entry below.

  **Why the per-ticket loop and the generalized backstop deliberately used different predicates before
  this change — so a future reader does not "unify" them back into a silent leak by re-adding a
  metadata-trusting fast path:** the per-ticket loop's predicate (`review_worktree` metadata lookup,
  unconditional force) was never a *safety* predicate at all — it was a *convenience* shortcut trusting
  bookkeeping the backstop doesn't need. It looked different from the backstop's guarded predicate
  because it was solving a narrower, seemingly-safer-by-construction problem ("this exact ticket just
  landed, so its exact recorded worktree must be safe") that turned out to share the *same* underlying
  risk (destroy uncommitted work) the moment that assumption's premise — "nothing ever re-dirties a
  just-landed worktree between build and GC" — went unstated and unverified. There is no longer a
  second predicate to keep in sync: this is now the fix, not a design tension to preserve.

- **`review_worktree`/`review_branch` metadata — RETIRED, not merely deprecated (lode-2m89, follow-up
  to lode-h1vn above).** lode-h1vn deleted `/land`'s per-ticket worktree-GC loop, the last consumer of
  these two bd metadata fields; every remaining reader was already gone by construction — the backstop
  sweep discovers worktrees live off `git worktree list --porcelain`, `/code`'s own reclaim derives its
  target from the ticket id rather than trusting a recorded path (lode-vs7g), and the code-reviewer
  reads only `review_head` (live — it's what it actually checks out and diffs for drift). Confirmed by
  grep at the time this ticket was built: zero readers of either field anywhere in `.claude/` or
  `docs/`.

  **Decision: (a) stop writing them**, not (b) keep them as documented forensic bookkeeping. Two fields
  maintained forever for a dead consumer is exactly the kind of orphaned machinery the "simplest thing
  that works" principle argues against, and the risk the ticket named — a future reader "restoring" a
  phantom consumer because the fields are still there, looking load-bearing — is real precisely because
  they *were* load-bearing once, under the deleted per-ticket loop. Retiring the write is the more
  legible signal: no field, no expectation. `review_head` stays exactly as-is — it is live and this
  ticket does not touch it. Its two real readers, named precisely so this entry does not repeat one
  field over the very mistake it records: the **code-reviewer** (it is what the reviewer checks out and
  compares against for drift, `code-reviewer.md`) and **`/code`'s step-1 stranded-review guard**, which
  refuses to dispatch a reviewer at a ticket whose `metadata.review_head` is empty
  (`.claude/skills/code/SKILL.md`, lode-k5e/lode-t83). **`/land` is *not* a reader** — its 2a drift
  precheck reads `land_head` (written by the code-reviewer and refreshed by a rebase pickup);
  `.claude/skills/land/SKILL.md` never mentions `review_head` at all.

  **What changed:** `coding.md`'s hand-off (step 9, both the green path and the build-time-escalation
  path) no longer calls `--set-metadata review_worktree=…` / `--set-metadata review_branch=…` — only
  `review_head` is written. `code-reviewer.md`, `.claude/skills/code/SKILL.md`, and
  `.claude/skills/land/SKILL.md` had their cross-references updated: passages describing the fields as
  "still recorded" or "vestigial-but-written" now say they no longer exist; passages describing the
  *historical* per-ticket loop that used to key off them are left as history (they are still accurate
  descriptions of what the old, deleted loop did). The worktree-must-not-be-removed-by-its-builder
  invariant, and `/land`'s backstop-sweep-reclaims-it-on-a-clean-land invariant, are both **unchanged**
  — this ticket only removes a write nobody was reading, not any part of the reclaim mechanism itself.
  **Update (`lode-8n4k`, 2026-08-08):** this entry says twice that the code-reviewer checks out
  `review_head`. It checks out `origin/land/<id>` and only compares `review_head` for drift. See the
  `lode-8n4k` entry below.

- **`jq` is a hard prerequisite, and both `PreToolUse(Bash)` jq-shelling guards now FAIL CLOSED
  when it is missing, rather than silently falling through (lode-oii9).** `jq` was never documented
  as a dependency anywhere — not `docs/onboarding.md`, not `CLAUDE.md`'s new-machine-setup steps, not
  `scripts/python-init.sh` — yet the two committed `PreToolUse(Bash)` guards in
  [`.claude/settings.json`](../.claude/settings.json) both shell out to it: the `bd create --deps
  blocks:` inversion guard (`lode-ij24`) and the external-tracker write guard (`lode-o29m`). Each has
  the shape `CMD=$(jq -r '.tool_input.command // empty'); ...`. With `jq` absent, that command
  substitution silently yields empty output, nothing matches the guard's regex, and the hook exits 0
  — the guard falls through with **no signal at all**. Verified live during `lode-o29m`'s own land
  review: with `PATH=/nonexistent`, `gh issue create --title x` was **not** denied. Both guards' own
  test suites (`tests/test_bd_deps_guard.py`, `tests/test_gh_write_guard.py`) `skipif jq is None`, so
  on a jq-less machine the tests do not fail either — they silently skip. Nothing anywhere goes red.

  **Decision: FAIL CLOSED, for both guards, consistently.** When `jq` is unreachable on `PATH`, each
  hook now denies the Bash call outright — before it ever tries to parse `tool_input.command` — with
  a `permissionDecisionReason` naming `jq` as the missing prerequisite and pointing at
  `docs/onboarding.md`. This is a broader denial than "just the guarded pattern": with `jq` missing,
  the hook cannot classify the command *at all*, so there is no narrower-but-still-safe deny to fall
  back to; the choice is between denying every Bash call or falling back to today's silent no-op.

  Options considered, per the ticket's own framing:
  - **(a) Leave as-is** (prereq documented, hook stays a silent-fallthrough backstop) — rejected. The
    entire point of these two guards is to catch an agent that is *not* going to stop itself — an
    obedient agent following a ticket that says "ask upstream" (`lode-s1uz`) or emitting an inverted
    `bd create --deps blocks:` (`lode-ij24`). A guard whose failure mode is silence is invisible
    precisely in the unsupervised case it exists to cover; nothing short of an actual deny reaches an
    agent that would not otherwise notice.
  - **(c) Loud warning, but allow** — rejected. A warning written to hook stdout/stderr is not
    guaranteed to reach a human in an unsupervised producer/reviewer pass (the whole scenario `lode-
    o29m` was filed to close), and an agent has no standing instruction to *stop and read hook output*
    the way it does for an actual `deny`. A warning that nothing downstream reads is functionally the
    same as silence.
  - **(b) Fail closed** — **chosen.** The named downside — "a missing prereq then blocks EVERY Bash
    call" — is real but bounded and self-correcting: `jq` is now a one-line, documented prerequisite
    (`docs/onboarding.md` §Prerequisites, `CLAUDE.md` §New machine setup step 0), install-and-retry
    fixes it permanently for that machine, and the failure is **loud and immediate** — the very first
    Bash call after a fresh, broken-onboarding clone fails with a message naming the exact missing
    tool and the doc to read, rather than the guard quietly doing nothing for the life of the session.

    **The remedy is only performable from outside Claude Code, and the deny reason says so.** Fail
    closed means *every* Bash call is denied while `jq` is missing — including `apt-get install jq`
    itself. A deny reason that said only "install jq and retry" would therefore walk an agent into an
    infinite loop: it would attempt the install through `Bash`, be denied with that same message, and
    retry. Both hooks' reasons instead name the install commands, state explicitly that the guard
    denies every Bash call *including the install*, and instruct an agent to surface the problem to
    the human and stop. This is the one sharp edge fail-closed genuinely has, and it is a wording
    obligation on the deny path, not an argument against the policy — a human installs `jq` in their
    own terminal in one command.
    That is a strictly better failure mode than a security-relevant check disappearing without a
    trace. Because `jq` is genuinely trivial to install (`apt-get install jq` / `brew install jq` /
    `choco install jq`, no compilation, no config), the "worse dev experience" risk named in the
    ticket's own design text is judged not to materialize in practice: a correctly-onboarded machine
    never reaches this branch at all — it is dead code on every machine that followed the onboarding
    doc, and an alarm exactly once on any machine that did not.

  **Consistency across both hooks, deliberately (AC3).** They share the identical `jq` dependency and
  the identical risk shape (a security-relevant guard silently defeated), so they get the identical
  policy — divergence here (one fails closed, one stays silent) would just relocate the same
  unnoticed gap to whichever guard chose to stay soft. Implementation: `tests/test_bd_deps_guard.py`
  and `tests/test_gh_write_guard.py` each gained `test_fails_closed_when_jq_is_missing` and
  `test_jq_missing_deny_reason_names_jq_and_points_at_the_fix`, run with `PATH=/nonexistent` against
  the hook exactly as shipped — the same `PATH=/nonexistent` reproduction used during `lode-o29m`'s
  land review to first discover the gap.

  **Not touched: the guards' matching regex / deny-vs-allow table for commands where `jq` IS
  present.** This decision is scoped to the `jq`-availability question only, per the ticket's own
  design text ("Do not change lode-o29m's regex or its guard's matching logic") — the settled
  `lode-o29m` deny/allow surface (tracker-write verbs, the implicit-POST fields, the read-only
  exemptions) is unchanged. **Update (lode-9mbt) — superseded for the matching *shape* only, not for
  the `jq` question.** The `lode-9mbt` entry below inverts that surface from a denylist to an
  allowlist.

- **The `bd create --deps blocks:` guard collapses backslash-continuations, and deliberately
  OVER-matches on `;`/`&`/`|` (lode-m6px, portability fix lode-9gm2).** The guard's regex is
  evaluated per-line by `grep`, and `.` never crosses a newline, so it required `bd create` and
  `--deps ...blocks:` on the same *physical* line. A backslash-continued invocation — the normal
  shape for any real filing with a `--title`/`--description`, i.e. essentially every ticket an
  agent files — puts them on different lines and was silently missed. That is not hypothetical: it
  reached the live DB on 2026-07-17.

  **Fix, as shipped:** collapse literal backslash-newline sequences to a space before matching,
  using **only POSIX sh constructs** — capture the command via `$(jq -r ...)`, then pipe it through
  the classic "join backslash-continued lines" sed idiom: `CMD=$(printf '%s' "$CMD" | sed -e :a -e
  '/\\$/N; s/\\\n/ /; ta')`. This is safe precisely because it merges only what a continuation
  *is by definition* — one logical line — so a real, non-continued newline still separates
  statements and the anchor's per-statement intent survives untouched.

  **The first attempt at this fix (lode-m6px) shipped bash-only syntax and was bounced before
  landing (lode-9gm2).** It used `CMD="${CMD//$'\n'/ }"` — bash's `${var//pat/repl}` pattern
  substitution combined with `$'...'` ANSI-C quoting. Both are bash-only; the Claude Code harness
  runs PreToolUse hook commands under `/bin/sh`, which on Linux is **dash**, and dash rejects that
  line with a hard `Bad substitution` error. Verified live: the instant `lode-m6px`'s merge commit
  entered the working tree, the next Bash tool call errored, and the hook then errored on *every*
  subsequent Bash call — bricking the tool entirely (a hook that errors is not a clean deny; it is
  strictly worse than the fail-open the fix set out to close, and fails the ticket's own AC4 in
  spirit). The build's own `nox` gates and land-review both missed it because their test harness
  drove the hook through `bash -c`, under which the bash-isms work fine — the portability defect
  only surfaces under the harness's actual interpreter. `tests/test_bd_deps_guard.py` now drives
  every case through `/bin/sh -c` (dash) instead, and carries a dedicated sabotage test that splices
  the byte-exact original bash-only line back in and confirms it fails under dash while the shipped
  line does not — closing the "verified only under the wrong shell" gap that let this ship broken
  once already.

  **Rejected: also narrowing the interior `.*` to `[^;&|]*`.** The intent was to stop a match
  crossing a `;`/`&&`/`|` into an unrelated later `--deps blocks:` (a false deny). It was tried and
  **reverted — it introduced a worse, real fail-open.** A regex cannot parse shell quoting, so it
  cannot distinguish a `;` separating two statements from one sitting inside a quoted
  `--description` — and prose containing a semicolon is the *norm* here (this repo's own ticket text
  is full of them). Measured against the hook as shipped: `bd create --title="Fix A; also B" --deps
  blocks:lode-1` and five sibling shapes — including the exact prose-heavy filing the ticket was
  written about — went from **denied** to **falling through**. The narrowing thus re-opened the very
  hole it shipped alongside, on the common shape, to close a contrived one that has never been
  observed.

  The two goals are provably unsatisfiable together with a regex, so the tiebreak is decided by
  `lode-oii9` above, for this same hook: **when the guard cannot evaluate, it denies.** Over-matching
  costs a confusing deny whose own message states the remedy (`bd dep add <new-id> <id> --type
  blocks`) and is recoverable in seconds; under-matching silently corrupts the DB and is caught only
  by luck. The accepted over-matches are pinned as tests (`ACCEPTED_FALSE_DENIES` in
  `tests/test_bd_deps_guard.py`) rather than left as folklore: narrowing the pattern to "fix" them
  turns the prose-with-`;` cases in `DENIED` red, so the tradeoff cannot be silently re-traded. If
  the false denies ever do bite in practice, the answer is a real shell parser (or matching on
  `tool_input` structurally), **not** a narrower regex.

- **The `gh`-write guard (`lode-o29m`) is inverted from a write-verb DENYLIST to a read-only
  ALLOWLIST, default-deny (`lode-9mbt`).** The original guard enumerated write verbs and denied only
  those — a **list of verbs, not a category**. `lode-9l3d`'s technical review demonstrated this rots
  empirically, not just theoretically: every `gh` release can add a write verb, and probed live
  against the shipped hook, `gh codespace create|delete`, `gh repo rename`, `gh repo archive`, and `gh
  repo deploy-key add` all fell through even after `lode-9l3d` widened the alternation. The same
  inconsistency predates `lode-9l3d` — `gh repo edit` was denied, `gh repo rename` (same noun, same
  identity, comparable destructiveness) was not — purely because of which verbs someone thought to
  enumerate. `lode-9rim` was filed to widen the alternation again; that ticket is the treadmill this
  decision gets off, and is now **closed as superseded**, not built (reopen it only if this inversion
  is ever abandoned — the gaps it names are real and this is the only thing currently closing them).

  **The asymmetry that settles the direction.** A **false allow** is a public write to GitHub under
  the user's identity — the exact harm the guard exists to prevent, and unrecoverable in the sense
  that matters (the notification already went out; see `lode-o29m` above and `CLAUDE.md` General
  Directive 8). A **false deny** blocks a read; the agent reports it and a human unblocks it in
  seconds. Default-deny puts the cheap failure on the common path — that is the whole argument, and it
  generalizes past `gh` to any external-tracker CLI this repo might add a guard for later.

  **Why this was cheaper than a rewrite:** the guard already maintained an `ALLOWED` table of
  read-only forms as a regression pin against over-matching. Inverting the guard largely meant
  *promoting that table to be the decision*, instead of keeping it as a check against a denylist —
  not inventing a new mechanism from scratch.

  **The hard part: the `api` subcommand**, the one form that is read-or-write depending on flags, and
  therefore cannot be allowed merely by matching a verb. Per `CLAUDE.md` General Directive 8, `gh
  api`'s default with `-f`/`-F`/`--field`/`--raw-field`/`--input` and no `-X` at all is an **implicit
  POST** (`gh api --help`: "adding request parameters will automatically switch the request method to
  POST"). The allowlist therefore allows `api` only on a **positive** read test — an explicit `-X
  GET`/`--method GET` (regardless of whether fields are also present, since fields on an explicit GET
  are gh's documented way to send a query string), **or** no field flag and no explicit non-GET method
  at all (the plain, bodyless form defaults to GET). Any other shape — an explicit non-GET method, or
  field flags with no explicit GET — is denied; getting this backwards (allowing on the mere *absence*
  of a known write verb, which is what a denylist does) would invert the guard's meaning for the
  single most dangerous subcommand it has to classify. Two details of that test are load-bearing, and
  both were tightened during this ticket's technical review:

  - **The method arm enumerates no HTTP verbs.** It denies on the *presence* of any explicit method
    that is not GET, rather than on a `POST|PUT|PATCH|DELETE` list — otherwise the guard would have
    smuggled a denylist back in through the one subcommand that most needed not to have one.
  - **The field arm matches every spelling `gh` actually parses.** `gh` is cobra/pflag, so a shorthand
    flag's value may be *attached* with no separator: `-ftitle=x` **is** `--raw-field title=x` (check
    it against the binary — `gh issue list -L0` fails with `invalid limit: 0`, i.e. the value parsed,
    while `-Z0` fails with `unknown shorthand flag`). The first cut of the allowlist required a space
    or `=` *after* `-f`, and so allowed `gh api repos/o/r/issues -ftitle=x -fbody=y` — a real,
    ordinary, issue-filing implicit POST under the user's identity. The old denylist allowed it too;
    it had simply never been probed. This is the whole ticket's central claim in miniature: the
    dangerous spelling is not the exotic one, it is the *documented* one nobody tested.

  **The escape hatch is the human, out of band — deliberately no bypass token, env var, or "just this
  once" flag an agent can invoke.** That would hand the whole guard back the moment an agent decided
  it needed it. If a legitimate read is denied, the correct behavior is: the agent surfaces it and
  stops; a human edits the allowlist. Same wording pattern as `lode-oii9`'s fail-closed deny reason
  above — name the remedy, tell the agent to surface and stop, never tell it to retry.

  **The accepted cost: some false denies early, by design, not a defect.** The read surface is small,
  stable, and enumerable (`view`/`list`/`status`/`checks`/`diff`); the write surface is none of those
  things. A `gh` read form nobody has used yet against this repo (e.g. `gh gist list`, `gh repo
  deploy-key list`) is denied until a human widens the allowlist — that is the design working exactly
  as intended, the mirror image of the old denylist's failure mode (a write form nobody had *listed*
  falling through unnoticed). The allowlist was seeded from the `ALLOWED` table that already existed
  in `tests/test_gh_write_guard.py`, plus a sweep of `gh`'s read subcommands, and is meant to widen
  from real denials rather than from speculative completeness up front.

  **What this does NOT close — honest residuals, unaffected by the inversion.** Composes with, and
  does not touch, `lode-oii9`'s fail-closed-without-`jq` probe (both guards keep failing closed when
  `jq` is missing, per the entry above). Three structural gaps remain, the same character as the
  `blocks:` guard's own residuals: **quoted indirection** (`sh -c "gh issue create …"`, or the command
  held in a shell variable — closing this would mean treating a quote as a command boundary, which
  would false-deny this repo's own prose about the rule); **non-`gh` routes** (a raw `curl` against
  a tracker's REST API, a different CLI, a non-GitHub tracker's own tool); and — the one it is easiest
  to overstate away — **`gh` reached from a command position the matcher does not recognize.** The
  inversion is default-deny on the *subcommand*, but the prior question of whether a line is examined
  at all still rests on an *enumeration*: a fixed wrapper list (`env`, `sudo`, `command`, `xargs`,
  `time`, `nohup`, `if`/`then`, `rtk`), a leading `VAR=x`, a path, and gh's global `-R`/`--repo`/
  `--hostname`. `timeout 5 gh issue create`, `nice gh …`, `exec gh …`, `\gh …` and `'gh' …` therefore
  still fall through — verified against the shipped hook, and **identical on the pre-inversion guard**,
  so this is inherited from `lode-o29m`, neither introduced nor widened here. It is left as a residual
  rather than patched, because the only non-enumerating generalization ("allow any leading tokens")
  false-denies the prose cases the `ALLOWED` table pins on purpose; moving that fence is a real trade,
  **resolved in `lode-bxow` (entry below) as a permanent residual**, not a regex tweak to slip into a
  security guard during review. None of the three is a route an *obedient* agent walks — that is the
  line the fence is drawn on. Neither a wider denylist nor a narrower allowlist can see through any of
  them; the inversion does not claim to close them, and saying otherwise would overstate what a
  command-string guard can ever do.

  **Regression and mutation testing (verified, not assumed).** `tests/test_gh_write_guard.py` pins
  every command the *old* denylist denied as still denied under the new allowlist (no dropped deny),
  adds the previously-falling-through verbs (`gh codespace create|delete`, `gh repo
  rename|archive|deploy-key add`) as newly-denied cases, and adds mutation tests that assert reverting
  the inversion turns those specific new denies **red** — not merely that the suite stays green.
  Executed live: reverting to the pre-`lode-9mbt` hook made exactly the expected 7 cases fail (the 5
  unenumerated-verb denies, the reason-text markers naming the new mechanism, and the
  mechanism-discriminating mutation test itself), confirming the tests exercise the allowlist's actual
  behavior rather than a copy of its regex.

- **The `gh` guard's command-position residual (`lode-bxow`) is accepted as a PERMANENT residual —
  the same standing as quoted indirection and non-`gh` routes, not a temporarily-tracked gap awaiting
  a fix.** `lode-9mbt`'s inversion (above) is default-deny on the *subcommand*; the separate, prior
  question of whether a line is examined at all still rests on an enumeration of command-position
  wrappers (`env`, `sudo`, `command`, `xargs`, `time`, `nohup`, `if`/`then`/`else`/`do`, `rtk`, a
  leading `VAR=x`, a path, `gh`'s global `-R`/`--repo`/`--hostname`). Probed against the shipped hook,
  an unrecognized wrapper (`timeout 5 gh …`, `nice gh …`, `stdbuf -o0 gh …`, `exec gh …`) and a
  shell-escaped or quoted binary name (`\gh …`, `'gh' …`) fall through unseen. This predates both
  `lode-o29m` and `lode-9mbt` — neither introduced nor widened it.

  **Why permanent, not a widened enumeration.** Adding `timeout`/`nice`/`stdbuf`/`exec` to the wrapper
  list is the exact treadmill `lode-9mbt` exists to get off — the next release, or the next wrapper
  nobody thought to name, reopens the identical gap. The only non-enumerating generalization —
  matching `gh` at *any* leading command position, dropping the wrapper list entirely — was
  considered and **rejected**: it false-denies the prose cases the allowlist's `ALLOWED` table exists
  to protect on purpose (a `rtk grep "gh issue create" docs/`, a commit message quoting the verb), the
  same trade `lode-9mbt` already declined for quoted indirection. The other considered alternative —
  match `gh` at a command position whenever no quote character precedes it on the segment — trades
  this false-deny class for a different one (paths such as `/home/gh`), with no clear net improvement
  in coverage against an evasion class that risk analysis (below) judges not worth the new false
  denies it would buy.

  **The asymmetry that decides it.** None of these shapes is a route an *obedient* agent walks — a
  builder following its ticket writes the plain form, or the plain form behind the `rtk` prefix, both
  of which are already denied. `timeout 5 gh …`, a backslash-escaped binary name, and the rest are
  deliberate-evasion shapes, the same class `lode-o29m` already accepted as structural residuals for
  quoted indirection (`sh -c "gh issue create …"`) and non-`gh` routes (`curl` against a tracker's
  REST API). Risk is judged **LOW** on that basis, and the fix's downside (new false denies on
  ordinary paths and prose) is judged to cost more than the residual it would close.

  **No code change.** `.claude/settings.json`'s guard is unmodified by this decision; the wrapper
  enumeration in `docs/agents-workflow.md`'s guard section is reworded to state permanence rather than
  imply a pending fix (`lode-bxow` acceptance criterion 2), and the prose `ALLOWED` cases it protects
  (`tests/test_gh_write_guard.py`) are untouched and still pass. If a future `gh` release, or a new
  observed evasion pattern, changes this risk calculus, reopen this entry rather than silently
  widening the wrapper list.
- **`bd-dolt-push.sh` suspicious-DB guard: a backstop, not a fix for a mechanism nobody could
  reproduce (lode-fzau).** A code-reviewer/coding launch worktree was observed, live, with a STRAY
  worktree-local bd DB — bootstrap-hydrated from that branch's committed, passively-lagging
  `.beads/issues.jsonl` (245 issues) instead of resolving to the ONE shared main-checkout DB (404
  issues, authoritative). Because the reviewed ticket happened to postdate the stale jsonl snapshot,
  the write against it failed *loudly* ("no issue found matching …") — the only reason the incident
  was caught. Had the ticket predated the snapshot (the common case), the write would have succeeded
  *silently* against the stray DB, and the reviewer's own next step, `bd-dolt-push.sh`, would have
  published that stale 245-issue DB over `refs/dolt/data`, reverting ~159 issues of real cross-machine
  state.

  A diagnostic dispatched specifically to pin down the mechanism **could not reproduce it**: 10 probes
  (9 live worktrees + 1 deliberate re-run of the ticket's own repro, `GIT_TRACE=1`-confirmed hook
  firing included) all resolved to the ONE shared DB, with `import.auto: false` correctly read from
  the main checkout's `config.yaml` every time — `bd`'s own binary strings confirm `--git-common-dir`-
  based worktree DB-sharing is a deliberate, documented feature (1.1.0 changelog: "Enhanced Git
  Worktree Support — Shared .beads database across worktrees"). **Human decision (recorded in
  lode-fzau's notes): build the backstop (option (c) from the ticket), not a fix for the DB-resolution
  mechanism (option (a)) or a doc mandate to always run bd writes from the main checkout (option
  (b))** — both of those target a failure mode that today looks already structurally prevented by bd
  itself; a fix for an unreproduced mechanism risks being no fix at all, while the backstop would have
  caught the real incident regardless of which mechanism eventually turns out to explain it.

  **What was built:** `scripts/bd-dolt-push-guard.sh`, called once at the top of
  `scripts/bd-dolt-push.sh` — the highest-value chokepoint, since it is the step that actually
  publishes cross-machine. Guarding *every* bd write was considered and rejected: a much larger
  surface for comparatively little extra safety, since a write that lands on a stray DB cannot reach
  another machine until something publishes it.

  **Two limits of that scope, both accepted, both on the record rather than papered over:**

  1. **`bd-dolt-push.sh` is the main publisher, not the only one.** `/challenge` calls `bd dolt push`
     directly, as a *deliberate* exemption from the wrapper (lode-bpl explicitly says not to "fix" it
     by wrapping it: it is human-invoked and interactive, so a failed push is observed in the
     transcript rather than silently stranding a hand-off). So the guard does not cover `/challenge`'s
     publishes. Accepted: that path is interactive and observed by a human, which is the same property
     that earned it the wrapper exemption in the first place. Revisit if `/challenge` ever becomes
     unattended.
  2. **The push guard does not cover the incident's *second* harm.** Publishing a stale DB is the
     larger blast radius, but the ticket describes a local one too: a label swap that silently
     succeeds against a stray DB strands the ticket at `ready-for-code-review` forever, invisible to
     `/land` — silent work loss that needs no push at all, and which this guard structurally cannot
     see. So "harmless until someone publishes" is true of *other machines*, not of the local
     workflow. Accepted deliberately: catching it would mean guarding every bd write (the rejected
     option above), and the /code producer loops already re-read ticket state after writing, so a
     stranded ticket surfaces as a stalled queue rather than as corrupted shared state. Filed as
     **lode-zz7x** to track rather than expand this branch's scope; an explicit "accepted, won't fix"
     is a valid outcome there.

  It refuses (loud stderr, non-zero
  exit, `bd dolt push` never invoked) when EITHER: (1) the resolved `.beads` directory (`bd where
  --json`) carries bd's own `.auto-import-issues.jsonl` marker — direct evidence of exactly the
  hydration-from-jsonl the incident showed; or (2) the current issue count (`bd count --json`) is below
  `BD_DOLT_PUSH_GUARD_MIN_RATIO_PCT` (default 90%) of a local, per-DB-path high-water-mark cache file
  that `bd-dolt-push.sh` itself writes immediately after every successful push. That cache is a
  **network-free proxy** for "wildly below the remote's count": our own last confirmed-pushed count is
  a hard floor, since the real remote's count can only have grown or matched it since — this avoids
  needing to contact the remote on top of what the push itself already requires, satisfying the
  ticket's explicit constraint against gating *every* bd write behind network reachability (the
  constraint is about ordinary bd writes, not about `bd-dolt-push.sh` itself, which already needs the
  network to do its job).

  **Deliberately does not false-positive on a fresh clone / `bd init`** (the other named failure mode):
  `bd init` never calls this script, restores state via `bd dolt pull` (never a jsonl import, so no
  marker is ever created by it), and a freshly-initialized DB has no high-water-mark cache file yet —
  the count check treats "no cache" as "no baseline", not "suspicious", and does not fire. Both checks
  also fail OPEN (do not block) if `bd where`/`bd count` themselves cannot be read, since the real `bd
  dolt push` will surface that failure on its own. `BD_DOLT_PUSH_GUARD_FORCE=1` bypasses both checks
  loudly, for the rare deliberate case (disaster recovery, an intentional bulk prune immediately
  followed by a push). Full mechanism and both env overrides (`BD_DOLT_PUSH_GUARD_MIN_RATIO_PCT`,
  `BD_DOLT_PUSH_GUARD_FORCE`) are in `scripts/bd-dolt-push-guard.sh`'s own header comment — this is
  dev-tooling/workflow config, not application config, so (matching `BD_DOLT_PUSH_MAX_ATTEMPTS` /
  `BD_DOLT_PUSH_BASE_DELAY` just above) it is not duplicated into
  [configuration.md](configuration.md), which is scoped to what `lode` itself reads at runtime.

  **Why the ratio floor is 90% and not 100%, given the count only ever grows.** `bd count` counts
  *every* issue, open and closed alike (verified: 412 total = 393 closed + 19 open), so a `bd close`
  spree — by far the most common bulk operation here — never lowers it. Under ordinary use the count
  is monotonically non-decreasing, which would argue for a 100% floor (refuse *any* decrease). The
  10% slack is deliberate: the only things that legitimately shrink the count are rare, deliberate
  deletions/prunes, and a 100% floor would turn every one of those into a `BD_DOLT_PUSH_GUARD_FORCE=1`
  ceremony — pushing a backstop that should fire ~never toward fail-*annoying*, which is the failure
  mode this guard most needs to avoid (it is defending against something that has happened exactly
  once). The real incident sat at 245/404 ≈ 61%, far under either floor, so the slack costs nothing
  against the case that actually motivated the guard. **Revisit if:** a real stale-DB drop ever lands
  between 90% and 100% (i.e. the slack is what let it through), or if deliberate prunes turn out to be
  common enough that the interactive `FORCE` ceremony is not the right shape.

  **Two things a future reader should not misread:**
  - **Check 2 is not what would have caught the incident.** It is keyed on the *resolved DB path*, and
    a stray worktree-local DB is by definition a path that has never been pushed from — so it carries
    no high-water cache, has no baseline, and check 2 fails open on it. **Check 1 (the marker) is the
    check that catches the documented incident** (the marker was present in the incident's own
    transcript). Check 2 covers the different scenario of one *established* DB path shrinking between
    pushes. Do not drop check 1 as redundant on the theory that check 2 covers the incident.
  - **A malformed `BD_DOLT_PUSH_GUARD_MIN_RATIO_PCT` fails CLOSED, on purpose.** The ratio feeds
    `$(( ))` inside an `if` condition, where `set -e` is suspended, so before this was validated a
    value like `90%` raised a bash syntax error, evaluated false, and let the push through — a guard
    reporting all-clear while doing no checking, from a one-character typo. It is now validated up
    front and refuses, mirroring the rule `bd-dolt-push.sh` already applies to a non-numeric
    `BD_DOLT_PUSH_MAX_ATTEMPTS` ("never succeed without having pushed"): a broken guard *config* must
    never be indistinguishable from a clean DB. Validation sits *after* the `FORCE` bypass, so the
    escape hatch still works with a typo'd ratio in the environment.

  **Known residual, accepted:** the `.auto-import-issues.jsonl` marker, once created, is treated as
  permanently disqualifying for that DB path unless `BD_DOLT_PUSH_GUARD_FORCE=1` is used — there is no
  mechanism to "clear" it short of the override. Given the backstop's rarity of firing at all and the
  override's availability, this was judged acceptable rather than adding logic to distinguish a stale
  marker from a fresh one. **Revisit if:** the marker check false-positives in practice on a DB that
  has since become legitimately caught-up via real `bd dolt pull`s.

  **Both of the guard's inputs are gitignored, and that is load-bearing, not hygiene** (added in
  review; the **root** `.gitignore` — NOT `.beads/.gitignore`, which `bd init` regenerates, so a rule
  placed there would be silently rewritten away; same hazard CLAUDE.md documents for the BEADS
  INTEGRATION markers). The guard reads two files to decide whether to BLOCK a push, and each
  is per-machine state that is actively harmful if it travels: `.bd-dolt-push-guard-highwater` is a
  baseline for one DB path on one machine — committed, it would land on other clones asserting a count
  they never pushed, and a *wrong* baseline in a blocking guard is worse than the *no* baseline the
  guard already handles safely. `.auto-import-issues.jsonl` is worse still: the guard treats it as
  permanently disqualifying, so a committed copy would block **every push on every clone, forever**,
  escapable only via `FORCE`. That file is bd's, not ours, and was *inert* before this guard existed —
  the guard is precisely what makes committing it costly, which is why ignoring it belongs to this
  change and not to bd. Neither was ignored by default (`git check-ignore` matched neither), and
  `.beads/` is exactly the directory CLAUDE.md warns a `git add -A` sweeps into.
- **The stray-DB label-swap stranding residual: accepted, won't fix (lode-zz7x).** `lode-fzau`'s guard
  (above) covers only the incident's *larger* harm — publishing a stale DB over `refs/dolt/data`. Its
  own description names a second harm the guard structurally cannot see: the reviewer's hand-off swap,
  `bd update <id> --remove-label ready-for-code-review --add-label ready-for-land`, succeeding
  *silently* against a stray, worktree-local DB. No push is involved at all, so the guard never runs;
  the ticket is simply stranded at `ready-for-code-review` forever — the label swap that would have
  promoted it never reached the authoritative DB, so `/land` never picks it up. This entry is
  `lode-zz7x`'s own decision record — the reasoning was previewed inside the `lode-fzau` entry above
  (point 2) as "an explicit accepted, won't fix is a valid outcome there"; this makes that outcome the
  actual, recorded decision rather than leaving it implied.

  **Decision: accepted, won't fix.** Not option (a) (a post-write read-back in the producer loops) and
  not option (b) (a dedicated staleness sweep over `ready-for-code-review`) — both from `lode-zz7x`'s
  own list of directions.

  **Why (a) doesn't actually work as stated.** A read-back that re-queries immediately after the write,
  from the same worktree cwd, resolves to the *same* DB the write just landed on. If that DB is the
  stray one, the read-back sees the label present — it confirms the write against the very DB that is
  wrong, not against the authoritative one. The only way a read-back could actually catch this is by
  querying from an *independent* vantage point (the main checkout, by a fixed path, ignoring whatever
  the worktree's own `cwd`-based resolution did) — on *every* producer hand-off, forever, to guard a
  mechanism *observed* exactly once (the original live incident) and *reproduced* zero times across 11
  probes: the 10 in `lode-fzau`'s diagnostic (9 live worktrees + 1 deliberate re-run of the repro), plus
  an 11th taken live from this ticket's own review worktree, where `bd where --json` resolved to the
  main checkout's `.beads` and `bd count` matched the main checkout exactly (421/421), with no
  worktree-local `embeddeddolt` and no `.auto-import-issues.jsonl` marker. That is a permanent tax on
  the hot path of every single build and review for a mechanism nobody can currently make happen on
  demand.

  **Why (b) is not worth building — but not for the reason it first looks like.** The residual has two
  variants, and they differ sharply in how visible they are. Do not collapse them:

  1. **The reviewer-side variant — the one both `lode-fzau` and `lode-zz7x` actually document — is
     already covered, so (b) is not unbuildable, it is *already built*.** When the reviewer's swap to
     `ready-for-land` lands on a stray DB, the authoritative DB is left holding exactly
     `status=in_progress` + label `ready-for-code-review` — an entirely *clean*, targeted signal, not an
     ambiguous one. And `/code`'s step-1 stranded-review sweep already runs precisely that query
     (`bd list --label ready-for-code-review --status in_progress --json`, `.claude/skills/code/SKILL.md`
     step 1), confirms `review_head` is non-empty, and re-dispatches a `code-reviewer` — which re-reviews
     and re-swaps, clearing the stranding. That sweep exists for a different reason (a human's exit-(a)
     re-entry, lode-t83), but it is label-and-status keyed, not cause-keyed, so it catches this variant
     for free on the next `/code` invocation. A dedicated detector would duplicate it.
  2. **The builder-side variant genuinely has no clean signal — which is why no *targeted* sweep is
     designable for it.** If a builder's own hand-off write (`--add-label ready-for-code-review`) is the
     one that lands on the stray copy, the authoritative DB never receives the label at all, and the
     ticket is indistinguishable from one legitimately still `in_progress`. There is nothing to key on
     beyond the generic "this ticket has sat `in_progress` a long time" — already visible to a human (or
     a future `/sweep` staleness check) without new machinery specific to this mechanism.

  So (b) is redundant where the signal is clean, and impossible to target where it is not. Neither half
  argues for building it.

  **Why accepting it is consistent with `lode-fzau`'s own risk posture, not a lower bar.** That entry
  already rejected guarding every `bd` write as too large a surface for too little benefit given the
  local, recoverable blast radius (a stalled ticket, not corrupted cross-machine state). Option (a),
  done correctly, is exactly that rejected shape: a cross-checkout read-back on every ordinary producer
  hand-off, forever, in service of a mechanism that remains unreproduced. Option (b) fails a different
  test, as above. Both land in the same place: the actual harm — a build sits claimed but silently makes
  no further progress — is a symptom an operator (or `/code`'s own fan-out bookkeeping) already has a
  fair chance of noticing on its own.

  **No code change.** No new guard, no new sweep, no change to `.claude/agents/coding.md` or
  `.claude/agents/code-reviewer.md`'s hand-off steps.

  **Revisit if:** the stray-DB mechanism itself is ever reproduced again (even once, on any machine) —
  at that point a real repro exists to design a targeted fix or detector against, rather than guarding
  speculatively; or if tickets are observed sitting `in_progress` with no visible builder/reviewer
  activity for an extended period and no other explanation surfaces, which would be the first empirical
  sign this residual is firing in practice rather than remaining purely theoretical.

- **Atlassian connectors (JIRA + Confluence Cloud, `lode-gpzn`) — locked scope + `/challenge`
  refinements, resolved (owner, 2026-07-17).** Extends the web draw-down connector so it recognizes
  Atlassian **Cloud** links and ingests them via authenticated REST APIs instead of
  trafilatura-scraping a login page. Full write-up: [externals.md](externals.md#atlassian-connectors-jira--confluence-cloud-lode-gpzn);
  knobs: [configuration.md](configuration.md#atlassian-connectors-jira--confluence-cloud-lode-gpzn).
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
    [externals.md](externals.md#backfill-per-connector-re-draw-down-lode-gpzn9).
  - **(E) Body representation: rendered HTML, the existing extractor.** Both connectors request
    the product's own server-rendered HTML (JIRA `expand=renderedFields`/`renderedBody`;
    Confluence `expand=body.view`) and reuse the existing `lode.webfetch._extract` (trafilatura)
    extractor, rather than writing a bespoke ADF walker or storage-format XHTML parser. Raw JSON is
    kept verbatim as `raw_payload` for anyone who later wants it.
  - **(F) Confluence routes only id-bearing URLs.** Only `/wiki/spaces/{SPACE}/pages/{id}/...`
    routes to the connector; a tiny-link (`/wiki/x/...`) or legacy `/display/{SPACE}/{Title}` form
    carries no page id and falls through to the generic web path, keeping link-detection
    synchronous and network-free. See the deferred-gap entry below for the tracked consequence.

- **Atlassian connectors — deferred, not built (three separate gaps, tracked here).**
  - **Data Center / Server support.** Locked decision 1 above scopes the connector to Atlassian
    **Cloud** only (`*.atlassian.net`-shaped hosts, Cloud REST APIs, Basic auth with an API token).
    JIRA/Confluence **Data Center or Server** (self-hosted, a different auth model — PATs or OAuth,
    not the same Basic-auth-with-API-token flow — and a different REST base path) is out of scope
    entirely; a Data Center link falls through to the generic web connector today, same as any other
    non-Cloud host. Revisit if self-hosted Atlassian becomes a real target.
  - **OS-keyring secret storage.** Credentials resolve env-var-primary with an optional
    `config.toml` fallback ([externals.md](externals.md#atlassian-connectors-jira--confluence-cloud-lode-gpzn),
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

- **`tui/` top-level reorg — target layout locked, move discipline + acceptance pinned
  (`lode-zlmz.1`, `/challenge`-resolved 2026-07-19).** Follows the one-Screen/Widget-per-module
  fiat (`lode-s5kp`, [conventions.md](conventions.md#textual-one-screen-or-custom-widget-per-module)),
  which left `tui/` top level a grab-bag of four different kinds of module. This is a
  **decision-only** entry — no code moves here; the move children (`lode-zlmz.3`, `lode-2zj0`)
  build against it.
  - **Target layout (4-way split).** `src/lode/tui/` top level holds **only** `app.py` +
    utilities (`dates.py`, `latency_probe.py`) + `__init__.py`. Custom Widgets — `lode_footer.py`
    (`LodeFooter`) and `related_notes_panel.py` (`RelatedNotesPanel`) — move to a new
    `tui/widgets/`, mirroring the existing `tui/screens/`. The 5 non-UI service modules — `ask.py`
    (`run_ask`), `capture.py` (`save_capture`), `reconcile.py` (`Conflict`/`reapply`), `edit.py`
    (`load_head`/`delete_note`/`save_edit`), `related.py` (`find_related_notes`) — move to a new
    `tui/services/`. **Decided: `tui/services/`, not `lode/services/`** — all 5 import zero
    Textual, so the split is structurally clean, but nothing outside `tui/` actually *imports* any
    of them today (the `cli.py`/`notes_read.py`/`repository.py`/`timestamps.py` references are
    Sphinx `:mod:`/`:func:` docstring xrefs, not real imports), so the minimal collision-killing
    move wins; a broader "`lode/services/` app-service-layer" claim is a bigger claim than the
    evidence supports and is explicitly **deferred, not taken**. This kills the 4 existing name
    collisions: `tui/{ask,capture,edit,reconcile}.py` vs. `tui/screens/{ask,capture,edit,reconcile}.py`
    (disambiguated only by import path today; the `edit` pair is the newest — `screens/edit.py`
    arrived with the `lode-s5kp` browse.py split this reorg follows).
  - **Grouping by kind, not a dependency hierarchy (`/challenge` finding on this ticket, resolved
    by `lode-zlmz.4`).** "`app/screens/widgets/services`" reads like a layered stack, but it isn't
    one, and the decision should say so explicitly rather than let a reader infer a layering that
    doesn't exist. The split above sorts modules into four directories by **what kind of thing each
    module is** (the app shell; a full-screen UI; a reusable UI component; a non-UI service
    function) — it says nothing about which directories may import which. As landed, the
    `widgets/`↔`screens/` edge is **bidirectional**: `widgets/related_notes_panel.py` imports
    `screens.related_note_modal` (widget → screen), while ten screen modules — `ask`, `browse`,
    `capture`, `config`, `edit`, `external_picker`, `reconcile`, `tags`, `version_history`,
    `version_view` — import `widgets.lode_footer` (screen → widget). The move only rewrote import
    paths (per the move discipline below) and introduced no new cycle — the same widget→screen import
    existed at `tui/related_notes_panel.py` before the reorg — but grouping-by-kind is exactly why
    it's unproblematic: nothing about this layout claims or requires widgets to sit "below" screens.
  - **Move discipline (with the challenge carve-out).** Move children relocate class/function
    bodies **byte-identical, except the module/symbol's own import lines and Sphinx**
    **`:mod:`/`:func:`/`:class:` xref path strings** — this is how `lode-s5kp` actually operated.
    A literal "byte-identical bodies, no diff at all" reading is self-contradictory: the moving
    modules carry `:func:`/`:mod:` xrefs to *sibling moving modules* inside their own docstrings
    (e.g. `edit.py::save_edit`'s docstring cites `:func:`lode.tui.reconcile.conflict_from_error``),
    so once `reconcile.py` moves to `tui/services/reconcile.py`, that xref must change too or it
    points at a dead path — a diff in the moved symbol's body that the naive reading would wrongly
    bounce.
  - **Acceptance for the move child `lode-zlmz.3` (replaces the old "~38 files" estimate).**
    Full `nox -s tests` green **and**
    `grep -rn 'lode\.tui\.\(ask\|capture\|reconcile\|edit\|related\|lode_footer\|related_notes_panel\)\b' src tests`
    returns **only** new-path (`services/`, `widgets/`) lines — zero old-path references, whether
    import or xref. The "~38 files carry path refs" figure was an estimate, not a testable
    boundary (the actual count is 54 files touching `lode.tui.*`, including non-moving
    `screens/`/`app.py` files); the grep gate is mechanical and writable as a test.
  - **Sequencing.** `lode-zlmz.3` (the pure move: widgets + services in one pass) lands **first**;
    `lode-2zj0` (dissolving the browse↔edit import cycle via a content-view leaf module) rebases
    onto the new `tui/services/` paths afterward — `lode-2zj0` touches `edit.py` (a mover) and
    `browse.py`, so building it first would force `lode-zlmz.3` to rebase onto a moving target
    instead. The content-view leaf module `lode-2zj0` introduces lives in **`tui/screens/`** (it
    is UI — a navigation-glue leaf imported by the browse/edit screens — not a service).
  - **Why `lode-zlmz.3` is one pass, not two.** The widgets move and the services move both
    rewrite import lines in the same shared screen files (`screens/{ask,capture,edit,reconcile}.py`
    each import both a moving service and the moving `LodeFooter` widget, often on adjacent
    lines). Splitting them into two tickets would be two overlapping import-rewrite passes over
    the same 38–54 files, landing in either order — a guaranteed conflict on the shared files.
    Bundling them into one move avoids that by construction.
- **`land-review` dispatches now MUST run `isolation: "worktree"` — enforce at dispatch, don't patch
  the merge classifier (lode-g387, 2026-07-19).** `/land` runs on `trunk`, in the **main checkout** —
  the same tree its Section 3 batch-merges the accepted set into. `land-review` (its semantic gate,
  first task per branch) used to be dispatched into that same tree with no isolation option at all
  (Agent tool, `subagent_type: "claude"`, nothing else) — so the reviewer ran wherever the lander
  happened to be running: the main checkout, on `trunk`.

  **Observed twice, not once** — a 2026-07-19 pass reproduced an earlier, deliberately-unticketed
  occurrence symptom-by-symptom, which is what promoted it from "plausible one-off" to "systematic."
  The incident and its forensics (why the dirtied tree read as an unretried conflict rather than as
  what it was) are recorded once, in
  [agents-workflow.md — Isolating `land-review` dispatches](agents-workflow.md#isolating-land-review-dispatches-lode-g387);
  what belongs here is the choice it forced.

  **Decision: fix the isolation gap at dispatch, not the symptom in `merge_one`.** The ticket's own
  reasoning is the deciding factor — the repeat across two independent occurrences is evidence the
  cause is *systematic* (a dispatch-time gap), not incidental to one branch's contents, and a
  defensive patch to `merge_one` that recognized "dirtied by something other than the passive
  export" as its own failure class would only make the *symptom* legible; it would not stop a
  reviewer from dirtying the tree in the first place, and the tree it dirties is the one about to be
  merged into. `land-review` is now dispatched exactly like the producer-side agents already are
  (`code/SKILL.md`'s `coding`/`code-reviewer` dispatches, precedent already established): Agent tool,
  `subagent_type: "claude"`, **`isolation: "worktree"` mandatory** — launched already cwd'd inside its
  own `.claude/worktrees/agent-<hash>`, branched from **`origin/trunk`** (`worktree.baseRef: "fresh"`,
  `lode-jzbz`; can lag local `trunk` by however long since `/land`'s last push — usually small, never
  measured), entirely separate from the lander's checkout. `merge_one` itself is untouched by this
  ticket.

  **Costs nothing in capability, needs no new cleanup mechanism.** `land-review` only ever `git
  fetch`es the branch(es) under review and diffs them by ref (never checks anything out —
  [`land-review.md`](../.claude/agents/land-review.md)), so isolation changes *where*
  that happens, never *what* it does. And because `land-review` never commits, its scratch worktree's
  HEAD never diverges from the `origin/trunk` HEAD it was branched from, so the existing worktree-GC
  backstop (lode-h1vn / lode-amif, above) reclaims it under its existing predicate with no dedicated
  code — that pass's own GC step normally, and the next pass that reaches it if this one aborts
  early (see the agents-workflow.md section above for the exact bound). **Enforcement is
  instruction-only, deliberately:** there is no `PreToolUse` guard on agent dispatch, matching how
  the identical `isolation: "worktree"` requirement for `coding`/`code-reviewer` has always been
  specified in `code/SKILL.md`. Whether that class of rule should be mechanically enforced the way
  `gh` writes are (lode-o29m) was **resolved by lode-kt6g** (below): `land-review` moved from a skill
  to a dedicated agent definition (`.claude/agents/land-review.md`) carrying `isolation: worktree` in
  its own frontmatter, so the requirement travels with the role rather than staying call-site prose.
  Documented in [`land/SKILL.md`](../.claude/skills/land/SKILL.md#2c-run-the-semantic-gate),
  [`land-review.md`](../.claude/agents/land-review.md#how-to-use-me), and
  [agents-workflow.md — Isolating `land-review` dispatches](agents-workflow.md#isolating-land-review-dispatches-lode-g387).
  **Update (`lode-nt98`, `lode-qv5t`, 2026-07-20):** the "HEAD never diverges" / "no dedicated code" claim
  above is falsified for the worktree-GC path. See the `lode-nt98`/`lode-qv5t` entry below.
- **`land-review` moves from a skill to a dedicated agent definition, carrying `isolation: worktree`
  in its own frontmatter (lode-kt6g / lode-c6ir, 2026-07-20).** lode-kt6g asked a narrow question left
  open by lode-g387 (above): every agent dispatch in the repo that needs `isolation: "worktree"` has
  enforced it as an **instruction at the call site** (an Agent-tool parameter the dispatcher remembers
  to pass) rather than mechanically — an asymmetry against the `gh`-write guard (lode-o29m), which
  *is* mechanically enforced (a committed `PreToolUse(Bash)` hook). lode-g387's own dispatch is the one
  instance that had already **failed twice** from exactly this gap, so the asymmetry was worth
  resolving rather than filing away as consistent-with-precedent.

  **Two options were on the table, and the human picked a third.** (a) a `PreToolUse` hook matching
  the agent-dispatch tool, shaped like the two existing `Bash` guards. (b) explicitly accept
  instruction-only enforcement for this class of rule and record why. **Rejected the hook (a):**
  `.claude/settings.json` grants a blanket `Agent(*)` allow (every subagent dispatch, of every type,
  needs to keep working), `subagent_type` arrives as unverified `tool_input` the hook would have to
  trust, and — the sharpest problem — a fail-tight guard denying a non-isolated dispatch of
  `land-review`/`coding`/`code-reviewer` would have to deny **all** `Agent` calls to stay fail-tight
  the way the `gh`-write guard does (lode-o29m's hook denies outright on a `jq` failure, e.g. missing
  `jq`), which would also deny the very dispatches that *fix* a broken guard — a hook that can brick
  agent dispatch entirely is a categorically worse failure mode than the one it's closing. **Rejected
  plain acceptance (b) too:** instruction-only had already cost two recoverable-but-manual incidents on
  this exact dispatch; recording "we accept the risk" without changing anything about *how easy it is
  to forget the option* would leave the same gap open for the next dispatch that needs it.

  **Why the gh-write default-deny posture doesn't transfer here (the asymmetry lode-kt6g named, now
  answered):** a `gh` write is **irreversible and public** — it files something under the user's real
  identity on a third party's server the moment it executes; no local undo reaches it. A non-isolated
  `land-review` dispatch is **local and recoverable** — the two observed incidents both resolved with
  a human `git reset --hard` and zero data loss, because everything a non-isolated dispatch can dirty
  lives in the lander's own working tree, never off-machine. Irreversibility earns a default-deny
  mechanical fence; a recoverable local mistake earns a structural fix that makes the mistake harder to
  make, which is what frontmatter isolation is.

  **The shape actually chosen:** move `land-review` out of `.claude/skills/land-review/` into a
  dedicated `.claude/agents/land-review.md`, with `isolation: worktree` **and** `model: opus` (a
  related, deliberate pin — land-review is a judgment call, and Opus tokens are worth spending on it,
  matching the peer `code-reviewer` agent) in its frontmatter. This makes the requirement a property of
  the **role** — anyone dispatching `subagent_type: "land-review"` gets isolation whether or not they
  remember to ask for it — rather than a boolean every call site must independently remember, which is
  the exact class of gap lode-g387 fell into twice. `/land`'s dispatch (`land/SKILL.md` §2c) initially
  kept passing the explicit `isolation: "worktree"` call-site option too, deliberately redundant: this
  was the **first** use of agent-definition `isolation` frontmatter anywhere in the repo, so dropping the
  known-working call-site mechanism before one full `/land` pass had confirmed frontmatter isolation
  alone actually launches the reviewer isolated would have risked silently reintroducing lode-g387's bug
  under a corrected-looking dispatch. A follow-up ticket (lode-p2vi) carried the confirmation and the
  drop — though *not* by the "one full `/land` pass" this plan originally anticipated: every real pass
  dispatched `land-review` **with** the call-site option, which can prove nothing either way about the
  frontmatter. It took a dedicated probe with the option deliberately absent.

  **Confirmed and dropped (lode-p2vi, 2026-07-20).** Two dedicated probe dispatches — both with no
  call-site `isolation` argument, differing only in `subagent_type` — isolated the variable cleanly:
  `subagent_type: "land-review"` landed in its own `.claude/worktrees/agent-<hash>`, while the control
  (`subagent_type: "claude"`, otherwise identical) ran in the main checkout on `trunk` — the exact
  lode-g387 hazard. Since the only variable between the two dispatches was the agent definition, the
  isolation is attributable to `.claude/agents/land-review.md`'s frontmatter alone. `land/SKILL.md`
  §2c no longer passes the call-site `isolation: "worktree"` option; frontmatter is the sole
  enforcement point for this dispatch.

  **Deliberately scoped to `land-review` alone — no consistency requirement across `coding` /
  `code-reviewer`.** Those two are *already* dedicated agent definitions (`.claude/agents/coding.md`,
  `.claude/agents/code-reviewer.md`, each pinning `model:`) — what they lack is the `isolation:`
  frontmatter key, so they have carried the identical instruction-only isolation requirement since they
  were written (`code/SKILL.md`) and have not produced this failure. Adding `isolation: worktree` to
  their frontmatter too is not ruled out, but nothing about this decision obligates it, and doing so
  speculatively would be scope this ticket never asked for. Revisit only if a comparable incident shows
  up on one of those dispatches. Documented in [`land-review.md`](../.claude/agents/land-review.md),
  [`land/SKILL.md`](../.claude/skills/land/SKILL.md#2c-run-the-semantic-gate), and
  [agents-workflow.md — Isolating `land-review` dispatches](agents-workflow.md#isolating-land-review-dispatches-lode-g387).

  **Update (lode-ojsr, 2026-07-27) — superseded, deliberately left as-written.** That branch added
  the `isolation:` key to both agent definitions, so "what they lack" above no longer describes
  `trunk`. The correction is the entry below, not an edit to this one; the identical claim in
  `land/SKILL.md` *was* fixed in place instead, because that file documents current operational
  behavior while this one is a dated record of a decision as it stood at the time.
- **The "revisit only if a comparable incident shows up" trigger above fired: `lode-ska2` (6-of-6
  `code-reviewer` dispatches with no worktree, in one fan-out) is exactly that incident, and every
  failure was on the call-site-only mechanism this entry left untouched.** `lode-ojsr` (2026-07-27)
  followed through: added `isolation: worktree` to both `coding.md` and `code-reviewer.md`'s
  frontmatter, matching `land-review.md`, and attempted to probe it the way `lode-p2vi` probed
  `land-review` above — dispatch with no call-site `isolation` option, confirm the frontmatter alone
  provisions the worktree.

  **The probe was structurally invalid, and why is itself the finding.** `lode-p2vi`'s probe dispatched
  from the **top-level orchestrating session** (main checkout, on `trunk`) — the same vantage point
  `/code`'s Phase 2 dispatches `code-reviewer` from, and where the real `lode-ska2` failures occurred.
  `lode-ojsr` is a `coding` producer, bound by this repo's own worktree-isolation rule to never leave
  its own launch worktree — so its probe dispatches were necessarily **nested** inside an
  already-isolated session, not top-level. Three nested dispatches were run, each with no call-site
  `isolation` option: `coding` (frontmatter now present), `code-reviewer` (frontmatter now present),
  and a negative control, `subagent_type: "claude"` (no `isolation` frontmatter key at all, mirroring
  `lode-p2vi`'s control). **All three landed in the identical worktree as the dispatching parent** —
  same `pwd`, same `git rev-parse --show-toplevel`, same branch — including the zero-mechanism control.
  A dispatch with no isolation-granting mechanism whatsoever produced the same outcome as the two
  frontmatter-bearing cases, so the observed isolation is attributable to **nested-dispatch cwd
  inheritance**, not to the frontmatter key — leaving the variable unobservable from a nested vantage
  point, and a genuinely top-level probe the only way to test it.

  **A second, independent reason the nested probe could not have been valid — and the precondition the
  top-level one must satisfy.** Whether a dispatched subagent's definition is resolved from the
  *dispatching session's cwd* or from the *main checkout* is unverified [Likely the latter: nothing
  documented suggests a branch checked out in one worktree can change what `.claude/agents/*.md` a
  dispatch elsewhere reads]. If it is the main checkout, then `lode-ojsr`'s two "frontmatter now
  present" test cases were **not actually frontmatter-bearing at all** — the key existed only on its
  unmerged branch — which invalidates the probe a second time over, independently of the nesting. It
  does not change the conclusion (still untested), but it does constrain `lode-09td`: a top-level probe
  runs from the main checkout on `trunk`, so **the frontmatter must already be merged to `trunk` before
  that probe can mean anything**, and `CLAUDE.md` forbids editing it there directly. That is the
  concrete reason the frontmatter belongs on *this* branch rather than deferred into `lode-09td` —
  deferring it would deadlock the follow-up.

  **The resolution rule does not rescue a nested probe either way.** If definitions resolve from the
  *dispatching cwd* instead of the main checkout, this second reason for the probe's invalidity
  dissolves — `lode-ojsr`'s two "frontmatter now present" dispatches genuinely had the key live — but
  that only reruns the primary finding above with a confirmed-live mechanism, and the outcome was
  still identical to the zero-mechanism control. That invalidates a nested probe *more* conclusively,
  not less. Live frontmatter producing no worktree admits two readings: nesting defeats the key, or
  the key never provisions for these two roles at all. A nested vantage point cannot separate them —
  the only contrast case, `lode-p2vi`, differs in *both* variables at once (top-level **and** a
  different agent). The precondition on `lode-09td` is untouched either way: a top-level probe reads
  definitions from the main checkout on `trunk` under both readings. So confirming the rule only tells
  you whether `lode-ojsr`'s specific probe was invalid once over or twice over, not whether some
  future nested probe could substitute for `lode-09td`.

  **What shipped anyway, and what didn't.** The frontmatter addition ships, and **not** on the strength
  of the probe: the trigger this entry itself recorded — "revisit only if a comparable incident shows up
  on one of those dispatches" — fired, and the change is that revisit. `code/SKILL.md`'s call-site
  `isolation: "worktree"` option for `coding`/`code-reviewer` is **left in place, deliberately** (unlike
  `land-review`'s, dropped above after `lode-p2vi`'s clean confirmation): no clean top-level
  confirmation exists yet for these two roles, so dropping the known-working call-site mechanism now
  would be an unjustified risk.

  **Running both mechanisms at once is safe, on this repo's own evidence — not an assumption.**
  `land-review` carried frontmatter `isolation: worktree` **and** the call-site option simultaneously
  for the whole window between `lode-kt6g` and `lode-p2vi`, deliberately redundant, across *every* real
  `/land` pass in that window (see this entry above: "every real pass dispatched `land-review` **with**
  the call-site option"). The only problem it ever caused was epistemic — it proved nothing about the
  frontmatter, which is why `lode-p2vi` needed a dedicated probe. No double provisioning, no orphaned
  worktree, no altered hand-off was ever observed. So the belt-and-braces posture for
  `coding`/`code-reviewer` is a configuration this repo has already run in anger, not a new risk.

  **This is the genuinely useful negative result the ticket asked to preserve if the confound went
  unconfirmed:** the frontmatter-vs-call-site hypothesis remains untested, not refuted and not
  confirmed, and the harness-side race/resource-pressure hypothesis in
  [agents-workflow.md — Isolation guard](agents-workflow.md#isolation-guard-lode-ska2--lode-jk44)'s
  "Root cause: not determinable" paragraph is unweakened by this probe. A follow-up, `lode-09td`, carries
  the top-level probe design forward — dispatch `coding`/`code-reviewer` and a `claude` control from the
  main/orchestrating session itself, exactly as `lode-p2vi` did for `land-review`. **It is labelled
  `human` deliberately:** no `coding` producer can execute it (a producer is always nested, which is the
  whole finding), so leaving it auto-selectable would have `/code` burn a build+review cycle
  rediscovering exactly that — the second failure mode `code/SKILL.md`'s `human`-label filter exists to
  prevent. Documented in
  [`coding.md`](../.claude/agents/coding.md), [`code-reviewer.md`](../.claude/agents/code-reviewer.md),
  and [agents-workflow.md — Isolation guard](agents-workflow.md#isolation-guard-lode-ska2--lode-jk44).
- **Confirmed and dropped for `coding` and `code-reviewer` (lode-09td, 2026-07-28/29) — the
  frontmatter-vs-call-site confound `lode-ojsr` could not reach is now resolved, the same way
  `lode-p2vi` resolved it for `land-review`.** Two dispatches, run on separate days, both from the
  **top-level orchestrating session** (main checkout, on `trunk`) — not nested inside any dispatched
  subagent's worktree, which is the vantage point `lode-ojsr`'s own probe could not achieve. Both
  dispatches in each run were issued in the same message (concurrent, identical conditions), neither
  carried a call-site `isolation` option, and the precondition (`isolation: worktree` live in the
  target agent's frontmatter on `trunk`) was re-verified with `git show` before each run rather than
  assumed.

  **Probe 1 (2026-07-28), `coding` vs a `claude` control:** `coding` landed in a linked worktree
  (`git rev-parse --show-toplevel` differed from the main checkout, `--git-common-dir` confirmed a
  linked worktree, branch `worktree-agent-<hash>`, `HEAD ==` the dispatching session's local `trunk`).
  The `claude` control —
  carrying **no** isolation frontmatter key at all — landed unisolated in the main checkout on
  `trunk`. **Probe 2 (2026-07-29), `code-reviewer` vs a `claude` control:** identical design, identical
  result — `code-reviewer` isolated, the control did not. `code-reviewer` is the role with the actual
  failure history (`lode-ska2` was 6-of-6 `code-reviewer` dispatches failing to isolate), so this
  closes the more consequential half of the question, not merely the cheaper one.

  **Conclusion:** since the only difference between control and test case in each run was the
  presence of the frontmatter key, the frontmatter key — not nested-dispatch inheritance of a parent
  cwd, which is what made `lode-ojsr`'s own probe invalid — is what provisions the worktree, for both
  roles. Three roles (`land-review` via `lode-p2vi`, `coding` and `code-reviewer` via `lode-09td`) now
  measure frontmatter alone as sufficient, against a keyless control that does not isolate.

  **What this does NOT establish — this entry owns the full text; a citing site must carry at least
  the gist of both limits, and link here rather than re-narrate the probes:**
  (1) each probe contrasts the target role's *whole* agent definition (system prompt, model, tools)
  against `claude`'s, not a single-variable ablation of the isolation key on one fixed definition —
  the key is the only isolation-*relevant* difference, but the probe design does not isolate it in the
  strict sense. (2) **each probe was a single two-dispatch run — one test role, one control, issued
  concurrently — never a fan-out.** They
  establish the mechanism works under light load; they say **nothing** about concurrency pressure, and
  do **not** refute the harness-side race/resource-pressure hypothesis in
  [agents-workflow.md — Isolation guard](agents-workflow.md#isolation-guard-lode-ska2--lode-jk44)'s
  root-cause section. The sharp edge cuts both ways: `lode-ska2`'s 6 failures happened *with* the
  call-site option present, so that option demonstrably did not prevent them either — dropping it is
  not claimed to reduce fan-out risk, only to remove a mechanism with no measured protective effect
  against the one incident it was added for.

  **Decision (human, 2026-07-29): drop `code/SKILL.md`'s call-site `isolation: "worktree"` option for
  `coding` and `code-reviewer`.** Frontmatter is now the sole enforcement point for all three roles —
  `land-review`, `coding`, `code-reviewer` — exactly the same rule everywhere. Reasoning: the call-site
  option was added *for* `lode-ska2` and had zero demonstrated protective value against it; frontmatter
  travels with the role, so every dispatch site benefits, not just `/code`'s; the call site only
  protects the sites that remember to ask for it. Every `code/SKILL.md` dispatch site was updated to
  match, as was `land/SKILL.md`'s then-stale "no top-level probe confirming frontmatter alone
  suffices for them" sentence. This does not touch the open fan-out question above — see limit (2).

  **What makes a single enforcement point acceptable here** (the question a reader should ask, since
  the failure mode — a builder or reviewer writing the main checkout on `trunk` — is unrecoverable):
  the surviving point is *gated* and the dropped one never was, so this removes the ungated mechanism
  and keeps the gated one — the reverse of how "belt and braces" is usually worth defending.
  `tests/test_isolation_guard.py::test_every_agent_definition_pins_isolation_in_frontmatter` fails if
  any `.claude/agents/*.md` loses the key (parsing the frontmatter block, not the whole file — see its
  helper's docstring for why a substring check is not enough), and `scripts/isolation-guard.sh` still
  hard-stops any dispatch that arrives unisolated regardless of *why*. Nothing ever failed on a
  deleted call-site option.
- **Update (lode-nt98, lode-qv5t, 2026-07-20) — the "qualifies by construction" / "no dedicated
  cleanup" claim above is falsified; lode-qv5t closes the gap it left open.** Everything above this
  entry reasoned about `land-review`'s scratch worktree correctly on the axis it was checking
  (correctness — a non-isolated dispatch could dirty the lander's tree) but rested the *worktree-GC*
  claim ("HEAD never diverges … qualifies by construction") on an assumption lode-nt98 falsified after
  this entry was written: the harness's `isolation: "worktree"` hand-off does not reliably start a
  dispatched agent at `origin/trunk` HEAD, and `land-review` shares that dispatch mechanism, so a
  recycled worktree handed to it starts already diverged before `land-review` ever runs and leaks past
  the existing worktree-GC backstop indefinitely — even though `land-review`'s **correctness** exposure
  stays nil throughout (it only ever fetches and diffs by ref; this is purely a worktree-leak fix, kept
  distinct from the correctness question in the canonical account).

  **Fix, mirroring lode-nt98 exactly:** `land-review.md`'s frontmatter role now carries the identical
  guard the builder and reviewer already carry, closing the **ancestry** axis only. Why lode-nt98 had
  not already covered it: it explicitly scoped `land-review` **out** — that same nil exposure read, at
  the time, as *no* exposure at all, and unpicking that conflation is what lode-qv5t was filed for.
  Left open on the
  **dirt** axis — a worktree recycled onto an already-landed `land/<other-id>` still slips past
  undetected — tracked separately as **lode-3v1p**, below.

  Guard predicate, remediation, and full mechanism are canonical in [agents-workflow.md —
  Recycled-worktree guard](agents-workflow.md#recycled-worktree-guard-lode-nt98) / [Isolating
  `land-review` dispatches](agents-workflow.md#isolating-land-review-dispatches-lode-g387); not
  re-derived here. Also documented in [`land-review.md`](../.claude/agents/land-review.md) and
  [`land/SKILL.md`](../.claude/skills/land/SKILL.md#2c-run-the-semantic-gate).
- **lode-3v1p (2026-07-20) closes the dirt-axis residual left open above: `git clean -fd` now runs
  unconditionally at every recycled-worktree guard site, not just inside the failed-ancestor-check
  branch.** The gap and why it's harmless on the ancestry axis but not the dirt axis are covered in the
  canonical account — [agents-workflow.md — Recycled-worktree
  guard](agents-workflow.md#recycled-worktree-guard-lode-nt98); not re-derived here.

  **Three options were on the table; picked the first as the simplest thing that actually closes the
  gap:**
  1. **Run the existing remediation's cleanup arm unconditionally** — move `git clean -fd` out of the
     `if ! merge-base --is-ancestor …` block so it runs every time the guard is reached, pass or fail,
     still gated by the same `.claude/worktrees/`-only `case` that already wraps the destructive branch.
     **Chosen.** It is a one-line move at each guard call site, touches nothing outside the guard
     itself, and needs no new precondition: `git clean -fd` (no `-x`) never removes `.gitignore`d build
     state (`venv/`, `.nox/`, `__pycache__/`), so on a genuinely fresh worktree — the overwhelming
     common case — it is a pure no-op; on an undetected recycle it removes exactly the leftover dirt.
     It also keeps the two concerns cleanly separated: the ancestor check stays a narrow, commit-graph-
     only predicate (never widened into a general clean-tree assertion, which would blur what it's
     actually testing), and cleanup becomes an unconditional, independent step run right after it.
  2. **Have `/land`'s Section 4 backstop sweep judge "recycling dirt" separately from ordinary dirt.**
     Rejected: the sweep has no way to distinguish, from outside, dirt left by a recycled prior
     occupant from dirt that is a live agent's genuine uncommitted work it must never destroy — that
     distinction is exactly why the lode-9hgu dirty-tree guard exists as a blanket "never reclaim a
     dirty worktree" rule in the first place (full account: the lode-9hgu entry, `land/SKILL.md`
     Section 4). Teaching the shared, heavily-audited sweep script a special case for "dirt I should
     actually be willing to nuke" reopens exactly the risk lode-9hgu closed, in the one place (a
     landing-critical, cross-ticket shared script) where a mistake is most expensive — versus a
     one-line, per-site fix that costs nothing shared.
  3. **Have each role assert a clean tree after the guard and escalate/report rather than silently
     clean.** Rejected as unnecessary caution: the worktree being asserted against, at this point in
     each cycle, is understood by construction to be either a genuinely fresh checkout or scratch left
     behind by a *previous*, already-superseded dispatch (the guard runs as the very first action, before
     any of this cycle's own real work begins) — there is no live human or in-flight agent whose work
     could be sitting in that dirt (the `case` precondition already rules out the one class of worktree
     where that could be true, the user's main checkout). The existing failed-ancestor-check branch
     already cleans silently rather than escalating; there is no reason for dirt discovered via the
     ancestor-check-*passed* path to be treated more cautiously than dirt discovered via the
     ancestor-check-*failed* path, since both are the identical class of pre-cycle scratch.

  Documented at every guard site and in [agents-workflow.md — Recycled-worktree
  guard](agents-workflow.md#recycled-worktree-guard-lode-nt98).

- **2026-07-21 (lode-ag7j) — CC 2.1.216 shipped three worktree fixes; recorded as a data point for
  this thread, guards KEPT unchanged.** Verified live on 2026-07-20 (main session on 2.1.216;
  `.claude/settings.json` still carried the undocumented `worktree.baseRef: "head"` at that point).
  None of the three changelog fixes is a confirmed fix for lode-nt98 — the tempting candidate ("land in
  another project's leftover worktree") is framed cross-project, whereas lode-nt98 is same-project,
  same-repo. **Verdict: keep every guard, unchanged** — cheap defensive assertions against a
  catastrophic and irreversible failure mode, and "probably fixed upstream" is not grounds to retire
  on. Sets up a falsification test: watch whether the guard ever fires again on `>= 2.1.216`; if it
  stops firing over a sustained window, file a follow-up to retire the lode-nt98 guard family and
  revisit `baseRef`.

  Full honest-mapping analysis (fix by fix), the verdict's reasoning, and the falsification test are
  canonical in [agents-workflow.md — Recycled-worktree
  guard](agents-workflow.md#recycled-worktree-guard-lode-nt98); not re-derived here.

- **Markdown editing — open items parked in [editing.md](editing.md).** `docs/editing.md`
  (`lode-ev5j`) records the shipped markdown-editing surface but leaves the following unresolved,
  pointered here so a decisions.md sweep surfaces them. Ownership differs per item — only the first
  has a ticket:
  1. **Lint linter choice** — hand-rolled rules vs. `pymarkdownlnt` vs. something else, plus the
     range-granularity question it forces. **Owned by `lode-o7pf`**, which makes this call before
     building anything. See
     [editing.md — Inline lint squiggles, deferred](editing.md#inline-lint-squiggles--deferred-not-built-see-lode-o7pf).

     **Update (lode-o7pf.1, 2026-11-27):** both halves of item 1 are decided — hand-rolled rules, and
     each rule returns explicit `[start, end)` character ranges on its line, which settles range
     granularity. They are rendered by a `TextArea.get_line` override; the design is recorded, not
     yet built. Four questions about how individual rules behave were raised at review and are open,
     owned by `lode-kgg0h`. See
     [editing.md — Inline lint squiggles](editing.md#inline-lint-squiggles--get_line-underlines-see-lode-o7pf).
  2. **Whether a custom `.scm` injection query ever ships** to reach inline colouring (emphasis,
     strong, inline code, inline links) — currently block-level only. **Unowned; leaning no** — it
     means hand-building an injection subsystem against Textual's private highlight path, the same
     fragility class this epic already refused. See
     [editing.md — Live syntax colouring](editing.md#live-syntax-colouring--block-level-only-on-four-screens).
  3. **Re-open condition for mouse-clickable links** — not a live question: the concession
     *stands*, and only the grounds for revisiting it are open. Unowned. Any reconsideration must
     start from a real-terminal OSC-8/click test rather than the original "provably inert" framing.
     See [editing.md — Mouse-clickable links: conceded](editing.md#mouse-clickable-links-conceded-in-favour-of-a-keyboard-binding).

- **Full embedder-revision pinning — deferred, not rejected (lode-crh8.1).** `lode-crh8.1` settled the
  embedder's model-provenance data shape and mismatch behavior as **DETECT** (a read-only
  `huggingface_hub.model_info(repo).sha` probe, recorded per passage vector) rather than **PIN** (lode
  pre-materializing weights at a chosen SHA via `huggingface_hub.snapshot_download(repo,
  revision=<sha>)` and handing `fastembed` `specific_model_path`, bypassing its own downloader) — full
  write-up: [storage.md](storage.md#model-provenance-the-embedder-revision-manifest-decided-lode-crh81).
  Pinning is real and achievable (`lode-g274.4`'s FINDING note verified the `specific_model_path`
  lever against the installed `fastembed` source), and is strictly *stronger* than DETECT — it would
  guarantee a fresh install resolves the exact same weights a prior one did, not just warn after the
  fact when it doesn't. **Deferred because the cost is real and ongoing, not one-time:** owning the
  download path means lode also owns bootstrap (what happens before any SHA is pinned), the
  offline/air-gapped fallback story, partial-download recovery, and a deliberate re-pin workflow for
  when the model is intentionally upgraded — none of which `fastembed`'s own downloader currently
  costs lode anything to get. DETECT ships the whole reproducibility/audit story (a per-vector
  manifest, `lode status` drift warning, and a regeneration path via `lode-g274.7`) without taking on
  any of that surface. **Revisit if:** a real, observed silent-drift incident occurs in practice (the
  live cache resolves a different revision than a prior embed used, undetected until well after the
  fact — the failure mode the whole epic exists to close) — DETECT can only warn *after* the drift has
  already happened, whereas PIN prevents it outright; if that gap is ever shown to bite, upgrading
  DETECT to PIN is additive (the manifest/mismatch mechanism is unchanged, only the download path
  gains an explicit pinned-SHA source of truth, which — unlike the runtime-only DETECT manifest —
  *would* become a genuine git-committed build constant, parallel to `_MODEL_CACHE_IDENTITY`).

- **Enrichment LLM: does its default having a dated-snapshot form reopen PIN-vs-DETECT?
  (lode-sdjb).** `lode-g274.5`'s enrichment-LLM decision ([configuration.md](configuration.md#model-provenance-the-enrichment-llm-decided-lode-g2745))
  assumed no PIN axis existed here, because no current-generation Anthropic ID had a dated-snapshot
  form to pin against. That premise is false for `enrichment_llm`'s own default:
  `claude-haiku-4-5-20251001` exists (verified against the `claude-api` skill's model catalog),
  unlike the Q&A tiers' current defaults, which have none. So a pinnable identifier does exist for
  the model whose output actually persists into the DB. Corrected at the source; **unowned, not
  decided here.** Whether to adopt PIN for `enrichment_llm` (recording and verifying the dated
  snapshot rather than just the bare id) is a real design question now that a lever demonstrably
  exists. Note the embedder-pinning entry above defers for a cost that does **not** transfer — lode
  never downloads an Anthropic model, so there is no download path to take ownership of — but a
  nearer one does: a dated snapshot is retired on the vendor's schedule, so pinning one means owning
  that migration, and dated-snapshot availability is not itself stable enough to build a permanent
  mechanism on (a future model swap could remove the option again).
  **Revisit if:** enrichment silent-drift is ever observed in practice (mirrors the embedder entry's
  own revisit trigger), or when `enrichment_llm`'s default model next changes.
  **Update (lode-tmyq, 2026-11-16) — the revisit trigger fired and the question is moot for the
  default tier.** `lode-ugj5` moved the `enrichment_llm` default to `claude-haiku-5-5`, which has
  **no dated-snapshot form**: `GET /v1/models/claude-haiku-5-5` returns the id `claude-haiku-5-5`
  itself (display name "Claude Haiku 5.5"), with no date suffix and no separate alias (confirmed
  2026-11-16). So the premise above — a pinnable `claude-haiku-4-5-20251001` exists for the model
  whose output persists — no longer holds for the default; the "unowned" PIN-vs-DETECT question
  has nothing to adopt there, and record + detect (`annotations.model`, `lode status`'s
  stale-vs-current-config hint) stays the whole mechanism. The question still applies to a user who
  sets `enrichment_llm` to `claude-haiku-4-5` (or to any model with a dated form); no work is owed
  for that case until the entry's other revisit trigger (observed silent drift) fires. The text
  above is left as written at decision time.

- **2026-07-23 (lode-568v.1) — LLMProvider vendor-neutral seam pinned; design-first ahead of any
  provider code.** Full write-up: [stack.md — LLM provider seam](stack.md#llm-provider-seam-decided-lode-568v1).
  Settled so `lode-568v.2` (Anthropic behind the seam) and `lode-568v.3` (OpenAI-via-Azure) build
  against one decided contract rather than inventing it mid-implementation:
  - **Module home:** new `src/lode/llm_provider.py`, not `auth.py` — preserves `auth.py`'s
    deliberately-cheap-to-import property (`lode-4q97`) rather than re-litigating it.
  - **Protocol, not ABC** — matches the existing `Embedder` Protocol precedent the epic body itself
    names.
  - **One generic `structured_call` method** serves both the enrichment (forced tool-use) and Q&A
    (`messages.parse`) immediate surfaces — normalizing *across providers*, not *across call
    surfaces*: `AnthropicProvider` keeps the two existing wire mechanisms **literally distinct**,
    selected by an optional `tool_name` param, rather than asserting the two mechanisms are
    wire-equivalent (a claim this docs-only ticket can't verify, and `lode-568v.2`'s acceptance bar
    is explicitly "byte-for-byte equivalent").
  - **Batch stays two-phase** (`submit_batch`/`collect_batch`); a provider without a batch API
    satisfies it by running every request synchronously inside `submit_batch` and self-encoding the
    already-computed results into the returned handle string — `collect_batch` just decodes it,
    always `"ended"`. No schema/mechanism the caller (`enrich.py`) needs to know about.
  - **Provenance:** a new nullable `annotations.provider` column (not a composite string encoded into
    `annotations.model`) — `NULL` means "anthropic" by convention, no backfill needed. Same treatment
    for `egress_log.provider` (an audit trail's whole point is which vendor content went to). Schema
    migration + write path is `lode-568v.4`'s scope; the read-side staleness-comparison consequence
    (`lode-o9k3`'s `_enrichment_model_stale`) is already split out and tracked as `lode-568v.6`, not
    re-opened here.
  - **Challenge item (a) resolved:** each per-surface tier (`enrichment_llm`/`qa_llm`/
    `qa_think_harder_llm`) becomes a `ModelTier(model, reasoning_effort)` pair rather than a bare
    string, with back-compat coercion from a plain TOML string — this alone (no new abstraction)
    lets "think harder" be a deployment swap, an effort bump on one deployment, or both, per config.
  - **Challenge item (b) resolved:** `anthropic_call_timeout_s` renamed vendor-neutral to
    `llm_call_timeout_s` (same default, same meaning); `load_settings()` gains a back-compat key
    remap so an un-migrated `config.toml` keeps working under `extra="forbid"`.
  - **Error contract:** every provider's failure paths raise `LLMProviderError`/`LLMAuthError`
    (`.provider`, `.status_code`, `.request_id`, chained `__cause__`) rather than a raw SDK exception
    or a generic lode error — addresses the challenge addendum's diagnosability concern for failures
    only observable in a real Azure environment (api-version skew, content-filtering). The concrete
    OpenAI/Azure field mapping is deferred to `lode-568v.3`; only the shape is pinned here.
  - **No code changed by this ticket** — `src/lode/auth.py`, `enrich.py`, `qa.py`, `config.py`, and
    `schema.sql` are all unmodified; every reference above is a *pinned design* for the tickets that
    build it.

- **2026-07-23 (lode-568v.2) — implementation details resolved while building the seam against T1's
  pinned contract; recorded here since they're load-bearing for `lode-568v.3` (OpenAI/Azure) and not
  yet written down anywhere else:**
  - **`structured_call` gained a `tool_description` keyword beyond T1's pinned signature.** Required
    for `AnthropicProvider`'s forced tool-use branch to send the *exact* tool description text
    `enrich._call_haiku` sent pre-seam — byte-for-byte wire equivalence is this ticket's own acceptance
    bar, and the pinned signature had no way to carry it. Same addition on `BatchRequest` for the batch
    path. `lode-568v.3`'s `OpenAIProvider` can ignore it (its Responses-API structured output has no
    per-request description field) or use it as a hint; the field is optional either way.
  - **`BatchResult.parsed` holds the provider's raw decoded wire payload, never a schema-validated
    domain object.** Wrapped in a `pydantic.RootModel[dict]` — literally satisfies T1's pinned
    `BaseModel | None` type — rather than `EnrichmentResult` or any other caller-specific schema. This
    is what keeps `AnthropicProvider` generic (it never needs to import or know about
    `lode.enrich.EnrichmentResult`) while preserving the resume-on-restart durability
    `collect_enrich_batch` depends on (`lode-i05.5`): the Anthropic batch handle stays the bare
    `batch.id` string exactly as before, with no schema information encoded into it, because a fresh
    process's freshly-built `AnthropicProvider` has no in-memory state to lose across a restart in the
    first place. The caller (`enrich.py`) does its own `EnrichmentResult.model_validate(result.parsed.root)`
    — exactly what it did pre-seam, just fed from the provider's raw payload instead of
    `tool_block.input` directly.
  - **`build_provider`'s Anthropic branch does NOT wrap a missing-credential failure into
    `LLMAuthError`** — `lode.auth.build_client`'s `AuthError` propagates unchanged. T1's pinned
    docstring for `build_provider` says it "raises `LLMAuthError`"; this ticket deliberately does not
    implement that for the Anthropic branch, because `lode.worker`'s permanent-failure handling
    (`lode-9yy`, `except AuthError`, dozens of pinning tests) is untouched by this ticket and stays
    correct only as long as the exception type it catches is still what gets raised. Wrapping it would
    have meant either (a) widening every `except AuthError` in `worker.py` to also catch
    `LLMAuthError`, a change with no behavioral upside for an Anthropic-only build, or (b) making
    `LLMAuthError` subclass the Anthropic-specific `AuthError`, which inverts the vendor-neutral seam's
    whole point. Neither was worth doing for a zero-behavior-change ticket. **Follow-up, not resolved
    here:** when `lode-568v.3` (OpenAI/Azure) lands, its own credential failures have no existing
    exception type to preserve, so they should raise `LLMAuthError` for real — at that point
    `worker.py`'s exception handling needs widening (catch both, or retire `AuthError` in favor of
    `LLMAuthError` everywhere). `LLMAuthError`/`LLMProviderError` are still defined now, per the pinned
    shape, ready for that provider to use.

- **2026-07-23 (lode-568v.3) — `OpenAIProvider` implemented; the named acceptance risk from the
  original challenge review, and how it was mitigated as far as this repo can:**
  - **Acceptance is mock-only — named explicitly, as the challenge review required.** No live
    Azure/OpenAI endpoint was reachable from this build. What *was* verified directly: the installed
    `openai==2.47.0` SDK's actual `responses.create()` signature, and the real field shapes of
    `Response`, `Response.incomplete_details` (`IncompleteDetails.reason` is genuinely
    `Literal["max_output_tokens", "content_filter"] | None` — confirmed by introspecting the installed
    package, not assumed), `ResponseOutputRefusal` (`.refusal`, `.type`), and `openai.APIStatusError`
    (`.status_code`, `.request_id`, `.body` all populate as expected from a constructed instance). What
    remains **unverified**: the actual runtime *content* of a real Responses API call/response against
    a live Azure deployment — whether `text.format` `json_schema` with `strict=False` behaves as
    documented, whether a real content-filter rejection actually surfaces via
    `incomplete_details.reason == "content_filter"` vs. a raised `APIStatusError` vs. something else
    Azure-specific, and whether `reasoning={"effort": ...}` is accepted by every deployment this ticket
    might be pointed at. The diagnostic-logging compensating control (`docs/stack.md` "Error contract")
    is the mitigation the challenge addendum asked for: the first real run's failure is diagnosable
    from logs (model/endpoint/api-version, raw payload, content-filter category) even though this repo
    could not exercise the real wire to find failures itself.
  - **`strict=False`, not `True`, for the Structured Outputs `json_schema` format** — a deliberate
    choice, not an oversight. `pydantic`'s `model_json_schema()` does not produce a
    strict-mode-compliant schema (would need `additionalProperties: false` + all-properties-required
    recursively), and transforming it to be so was assessed as its own unverified-against-the-wire risk
    — exactly the class of assumption the challenge review flagged. Non-strict mode is a smaller,
    better-understood risk, and `OpenAIProvider.structured_call`'s own `model_validate` against
    `output_schema` is the real conformance check either way once a typed result is needed.
  - **One wire mechanism for both call surfaces, per the pinned design** — `tool_name`/`tool_description`
    are honored as the Responses API json_schema format's `name`/`description` fields (not ignored),
    but there is no separate function-calling code path; `docs/stack.md` "2 & 3." already pinned this.
  - **Worker exception-handling widened, closing lode-568v.2's tracked follow-up**: `lode.worker`'s
    three `except AuthError` sites (`run_one`, `_batch_submit_enrich`, `drain`) now read
    `except (AuthError, LLMAuthError)` — a missing OpenAI/Azure credential now gets the identical
    permanent, no-retry, no-dead-letter treatment `lode-9yy` already gives a missing Anthropic
    credential. `AuthError` itself is untouched (Anthropic's own credential failures still raise it,
    unwrapped, exactly as `lode-568v.2` left it) — this is purely an addition to the `except` tuple,
    not a change to what Anthropic raises.
  - **Batch handle is a self-encoded JSON blob**, exactly as `lode-568v.1` pinned: `submit_batch` runs
    every request through the same Responses-API call synchronously and encodes the resulting
    `BatchResult`s (success payload or a serialized `LLMProviderError`) into the string returned as the
    handle; `collect_batch` decodes it with no network call, always `("ended", …)`. Note this handle is
    duplicated verbatim across every job row in the submitted set (`enrich.py`'s existing
    `UPDATE jobs SET batch_handle = ?` loop writes the identical string to each row, the same way it
    writes Anthropic's single server-side `batch.id` to each row today) — an accepted, unoptimized cost
    of the degenerate "serialize" strategy, not a bug.
  - **`azure_openai_api_version` required whenever `azure_openai_endpoint` is set**, enforced by a
    `Settings` `model_validator(mode="after")` — fails at config-load time rather than as an opaque
    request failure from the SDK/HTTP layer at the first real call.
  - **`openai` added as a runtime dependency**, `requirements.lock` regenerated via `uv pip compile`
    per `docs/stack.md`'s dependency-locking split. That regeneration also picked up an unrelated
    `numpy` version drift (`2.5.1` → `2.4.6`, confirmed via a side-by-side regeneration against the
    *unmodified* `pyproject.toml` — the same drift happens with no `openai` dependency added at all, so
    it is pre-existing PyPI/resolver drift since the lock was last regenerated, not something this
    ticket's dependency addition caused) — left as-is; hand-editing a generated lock file to avoid it
    would violate the lock's own "regenerated, never hand-edited" rule.
- **2026-07-23 (lode-568v.4) — implementation details resolved while building the provenance write
  path against T1's pinned `annotations.provider` / `egress_log.provider` shape:**
  - **Migration mechanism:** both columns are added the same way every other post-deployment column in
    this schema is (`storage.py`'s `_apply_migrations` forward-only `ALTER TABLE ... ADD COLUMN`,
    guarded against the existing-column `OperationalError`) — no new migration mechanism, and per T1's
    pinned "NULL means anthropic" convention, no backfill `UPDATE` either; every pre-existing row reads
    back `NULL`, which already means anthropic.
  - **`provider_identity(settings)` (new, `lode.llm_provider`)** is the one place the "write `NULL`
    while the active provider is anthropic, else the literal provider string" rule lives — both
    `_write_enrichment` call sites and both `enrich.py` `log_egress` call sites compute it from this
    single function rather than re-deriving `settings.llm_provider == "anthropic"` at each site.
  - **Local variable named `provider_name`, never `provider`, at every enrichment call site.** All four
    functions that needed this value (`enrich_version`, `submit_enrich_batch`, `collect_enrich_batch`,
    and `_write_enrichment`'s caller-side computation) already bind `provider` to the
    :class:`~lode.llm_provider.LLMProvider` *instance* (the seam object T2 introduced) — reusing that
    name for the provenance string would shadow it. `provider_name` is the identity string;
    `_write_enrichment`'s own parameter is still named `provider` since that function has no seam
    object to collide with.
  - **`egress.log_egress` gained an optional keyword-only `provider: str | None = None`,** not a
    required positional — the Q&A send (`gate_qa_egress` → `log_egress`) is explicitly out of this
    ticket's scope (see T1's note above: "the read-side staleness-comparison consequence is already
    split out ... not re-opened here" applies symmetrically to the write side for Q&A, which this
    ticket's own scope text never named). Leaving Q&A's call site unchanged and defaulting to `None` is
    also the *correct* value today, not just a scope dodge: Q&A is Anthropic-only regardless, and `NULL`
    is exactly what `provider_identity` would have computed for it.
  - **Not done here (deliberately deferred to `lode-568v.6`):** no read-side consumer — `lode status`,
    `lode reenrich`, or `_enrichment_model_stale` (`lode-o9k3`) — was touched. This ticket is schema +
    write path + migration only, per its own acceptance criteria; a provider switch on an unchanged
    model string does not yet mark the corpus stale.

- **2026-07-23 (lode-568v.6) — read-side provider-aware staleness implemented, closing the gap
  `lode-568v.4` left open:**
  - **`_STALE_ENRICHMENT_LIVE_HEADS_SQL`'s per-branch mismatch predicate becomes `(a.model != ? OR
    a.provider IS NOT ?)`**, not two independently-OR'd checks — `IS NOT`, not `!=`, for the provider
    leg, and deliberately in both directions: a stored `NULL` means "anthropic" by convention
    (`lode-568v.4`), and the current provider passed in is itself `NULL` while the active provider is
    anthropic. A plain `!=` against a NULL operand in SQLite is never true, which would silently
    exempt the anthropic-vs-anthropic comparison — the common case today, before a second provider
    ships — from ever resolving correctly either way.
  - **Both `_stale_enrichment_heads` and `_enrichment_model_stale` gained a required
    `current_provider: str | None` parameter** — no default — so every call site names its intent
    explicitly rather than silently falling back to "anthropic." Both `lode status` and `lode
    reenrich` pass `lode.llm_provider.provider_identity(settings)`, never `settings.llm_provider`
    directly, keeping the write-side and read-side convention identical by construction rather than by
    two independently-maintained call sites agreeing to use the same string.
  - **No user-facing wording change.** `lode status`'s hint text and `lode reenrich`'s summary line
    still read "disagree with the currently configured enrichment_llm" — accurate as shorthand for
    "enrichment identity," and changing it risked nothing but test churn for no behavioral gain; the
    docstrings on both functions spell out the provider leg for anyone reading the code.

- **2026-07-29 (lode-sx17) — the test network guard stopped depending on luck; `HF_HUB_OFFLINE`
  declined, `HF_HUB_DISABLE_TELEMETRY` adopted.** `tests/conftest.py`'s autouse guard (lode-85q)
  failed a test that touched the network by raising `pytest.fail()`, whose `_pytest.outcomes.Failed`
  is a `BaseException`. That choice was made deliberately, to clear `lode.worker.run_one`'s
  `except Exception` — but it was *also* doing unplanned work: clearing third-party best-effort
  swallows it was never designed for. `huggingface_hub`'s `utils/_detect_agent.py` fetches an
  agent-harness registry from the Hub while building the headers for **every** Hub request, and
  wraps the load in `except Exception` (with a second one inside the fetch), on the stated contract
  that "detection must never make a process fail". A `BaseException` clears both today; nothing
  obliges them to keep it that way, and one `except BaseException` on their side would have made
  that egress permanently **invisible** rather than merely non-failing.
  - **Decided: two independent layers, not one.** Cutting the known egress site and hardening the
    guard are different jobs — the first removes an egress, the second removes the *class* of
    silent failure — and doing only the first would have left the next such library site to be
    discovered the same way this one was (by reading an installed package, off the back of an
    unrelated review).
  - **Layer 1, source cut — `HF_HUB_DISABLE_TELEMETRY=1`, adopted.** Set **process-wide**, at
    `tests/conftest.py` module level, so it lands before anything imports the hub.
    `@pytest.mark.network` deliberately does **not** lift it, for two reasons: it *cannot* (the hub
    freezes the env into a module constant at import, so a per-test `monkeypatch.setenv` is a no-op
    against an already-imported hub — the same import-time-freeze trap as rich's `Console`,
    lode-kq4v), and it need not — the var suppresses telemetry, not Hub access, so a `network`-marked
    test that genuinely needs a Hub call still works with it set.
  - **`HF_HUB_OFFLINE=1` — declined.** It would also stop the registry fetch, but it disables the
    Hub outright, breaking two things that reach it legitimately: the `@pytest.mark.slow` reranker
    tier's one-time cold-cache weights download (the deliberate exception `tests/conftest.py`'s
    module docstring records, lode-gmo/lode-pql) and any `@pytest.mark.network` test needing a real
    Hub call. `HF_HUB_DISABLE_TELEMETRY` costs nothing functional by comparison: verified against
    the installed huggingface_hub 1.24.0, it is read in three places, of which two are functional —
    the user-agent enrichment and a fire-and-forget telemetry ping — the third being
    `_runtime.py`'s `dump_environment_info`, which only prints it in the `huggingface-cli env`
    bug-report dump. (Stated exactly so re-running the grep matches the claim: an earlier draft
    said "exactly two", which would have sent a future auditor re-deriving the whole
    justification to find out the claim was merely imprecise rather than stale.)
  - **Layer 2, the actual fix — record, then raise.** Both guards now append the violation (plus the
    stack captured at interception) to a process-global list *before* calling `pytest.fail`, and the
    autouse fixture's teardown fails the test on anything left unconsumed. The raise still gives the
    immediate, well-placed traceback; the record is what survives a caller that swallows it. This is
    strictly a *reporting* fix — the connect was always blocked either way.
  - **It also closes a limit this file's predecessor prose called permanent.** `tests/conftest.py`
    claimed a connect made off the main thread "prevents the call but cannot itself fail the test",
    and that "lode makes no such calls today". The second half was already false when written
    (lode-fr3p/lode-7ypf: a Textual worker reaching `asyncio.to_thread` in the related-notes panel),
    and the first is no longer true — the teardown check reads the record regardless of which thread
    appended it. Corrected in place there and in [`onboarding.md`](onboarding.md). A **subprocess**
    connect remains out of reach, and is now the only stated limit.
  - **Residual, accepted: attribution, not detection.** A record appended after its own test's
    teardown — a straggler worker outliving the test that started it — is blamed on whichever test
    is running when it is next checked. Every message therefore carries the interception-time stack,
    and says in as many words to trust that stack over the test name. Detection is not affected;
    only the label on it is.
  - **`@pytest.mark.trips_network_guard`** (new) is how a test that trips a guard *on purpose*
    consumes its own record. It is checked in **both** directions — a marked test that trips nothing
    fails too, because a marker that has stopped being needed silently disables the backstop for
    that test.

- **2026-07-29 (lode-7ypf) — the unstubbed-`FastEmbedEmbedder` leak class closed with ONE autouse
  stub, scoped by the socket guard's own predicate.** Not planned for this branch: it was forced by
  the lode-sx17 entry above. The moment the network guard stopped depending on nobody swallowing its
  raise, this leak stopped being stderr noise and became an intermittent gate failure — 3 of 3
  full-suite runs under artificial CPU load went red, and 1 of 2 on an idle machine, in
  `test_tui_browse_screen.py`, `test_tui_quit.py`, `test_tui_capture_save_and_new.py` and
  `test_tui_reconcile_screen.py`. The captured interception stack named the path every time:
  `RelatedNotesPanel._search_related` → `asyncio.to_thread` → `find_related_notes` → `embed_query`
  → `_load` → `resolve_model_revision` → `huggingface_hub.model_info` → httpx → `socket.connect`,
  from a `concurrent.futures` worker thread. So lode-sx17 could not land without it.
  - **Decided: an autouse stub, not ~40 hand-patched call sites.** lode-7ypf's own acceptance left
    the choice open and asked for one or the other, deliberately, not both. Six test modules had
    already written the same `_StubEmbedder` for themselves and ~35 more call sites had not; a
    convention that must be remembered at every new `TextArea` test is the thing that failed here.
    The local stubs are **left in place** — several count constructions or record calls, which is
    the point of the test they belong to, and a test's own `monkeypatch.setattr` runs after the
    fixture's and so still wins.
  - **Scope = `_egress_guard_applies`, a predicate now shared with guard 2**, rather than a second
    marker list that could drift. The stub exists only to remove egress the socket guard would
    otherwise block, so the set of tests it covers *must* be the set that guard polices: a test
    allowed to reach the network (`network`) or to load a real model (`slow`) gets the real class.
    One predicate is what makes that true by construction instead of by two lists agreeing.
  - **Both call-time bindings are patched**, `lode.embedding` (what the deferred imports in
    `RelatedNotesPanel._ensure_embedder` and `lode.cli` resolve against) and
    `lode.tui.services.related` (its own import-time binding, used by `find_related_notes`'s
    `embedder or FastEmbedEmbedder(settings)` fallback). No test reaches the second today; it is a
    live production path one test away from leaking the same way, and patching one binding but not
    the other is the half-fix that gets rediscovered.
  - **`@pytest.mark.real_embedder` (new) is the opt-out, with exactly one user:** the canary that
    pins the *installed* fastembed's exhausted-sources error string (`tests/test_cli.py`). It
    deliberately does **not** reach for `slow`/`network` — it is hermetic via `HF_HUB_OFFLINE=1`
    against a cold `$LODE_HOME`, and the socket guard staying on is part of what it asserts.
  - **The stub mirrors the whole duck-typed surface, not just the two `Embedder` protocol methods.**
    lode probes `warm()` (`lode models pull`) and `model_revision()` (`_embedder_model_revision`,
    for vector provenance) by `hasattr`. Omitting either does not fail loudly — it silently routes
    the code under test down the *absent-method* branch, which production never takes.
  - **Verified:** 5 consecutive full-suite runs under the same 20-spinner CPU load that had produced
    3 of 3 failures, all green, no "Task exception was never retrieved". Pinned by four tests in
    `tests/test_network_guard.py` (kept there because the stub's scope is *defined by* the guard's),
    each proven against a sabotage. Two of those tests were themselves caught being order-dependent
    by their own sabotage — a module first imported *inside* a test body binds the already-patched
    value and asserts nothing — and now import at module scope so collection binds them first.
  - **Not fixed here: lode-dj6m**, the product-side defect underneath
    (`FastEmbedEmbedder._load` resolves the HF revision eagerly even on query-only paths). This
    entry removed the *test*-side exposure only. **Since fixed by lode-dj6m**, which moved the probe
    out of `_load` into `model_revision()` behind an idempotent flag under the same lock: the
    query-only path (`embed_query` — related-notes, `ask`/`retrieve`) now makes no HF probe at all,
    pinned by `tests/test_embedding.py::test_embed_query_never_probes_the_revision_even_with_a_warm_cache`.
    The autouse stub above stays necessary regardless — the real embedder still loads hundreds of MB
    of ONNX weights on first use. Left open after lode-dj6m, and deliberately not folded into it:
    the *write* path re-probes per indexed version, so `lode models pull`'s "every subsequent run is
    fully offline for indexing and retrieval" remained false for indexing. **Resolved by lode-r4r2**
    — see that entry below for the resolution (docstring corrected to promise offline retrieval
    only; the probe now short-circuits under `HF_HUB_OFFLINE`; persisting the revision to make the
    write path genuinely offline was considered and rejected).

- **2026-07-30 (lode-r4r2) — `lode models pull`'s "fully offline" promise, resolved via docstring +
  offline short-circuit, not by persisting the revision.** Filed during lode-dj6m's review: after
  that fix, retrieval (`embed_query`) makes no HF probe on a warm cache, but indexing (`embed`) still
  makes one live `huggingface_hub.model_info` call **per indexed version** to stamp per-vector
  provenance (`model_revision`), because the resolved value is per-instance in-memory state that
  `FastEmbedEmbedder.warm()` cannot usefully prepay — a *later*, separate process's embedder starts
  with `_revision_probed = False` regardless of an earlier `models pull`. (The ticket said "per
  process"; this review measured it as worse than that — `lode work`'s drain builds a fresh embedder
  per queued job, so a drain of N versions pays N probes and N ONNX reloads. That behaviour is
  `lode-j5r2`, filed rather than fixed here: changing it is a behaviour change, and this ticket's
  whole deliverable was making the docs agree with the behaviour that exists. The wording everywhere
  says "per indexed version" for that reason; `lode-j5r2` landing should make the original "per
  process" wording true and is the trigger to revisit those sites together.)
  **Update (lode-j5r2) — that landing happened; those sites say "per process" again. See the marker
  at the end of this entry.**
  The ticket named three options and left the choice
  open, deliberately, as a design call rather than a mechanical fix:
  - **(a) Persist the resolved revision** next to the weights cache so a warm genuinely prepays it.
  - **(b) Correct the docstring** to promise offline retrieval only.
  - **(c) Make the probe respect `HF_HUB_OFFLINE`** so it short-circuits instead of blocking on a TCP
    timeout with no network — *as the ticket framed it; that framing turned out to be wrong, below.*
  - **Decided: (b) + (c), not (a).** (a) is the only option that makes the original sentence
    literally true, but it changes what the recorded `model_revision` *means*: `docs/storage.md`'s
    DETECT-not-PIN decision (`lode-crh8.1`) frames the per-vector field as the **live, currently-resolved**
    revision at embed time — "a fact about a given installation's pull history" that two installs
    embedding on different days can legitimately disagree about — not a value read back from a prior
    `models pull` that can go stale between pulls. Making indexing read a cached local value instead
    of probing live would quietly redefine that field toward PIN semantics, which is exactly the
    revisit-only-deliberately territory `docs/storage.md` already reserves for a separate decision,
    not something to fold into a docstring-accuracy ticket. (b) and (c) are cheap, compatible, and
    leave that architecture untouched: the write path still makes one live probe per indexed version
    (this is a real, accepted cost — not eliminated), but the promise made about it is now accurate.
  - **(c) turned out to be a no-op in behaviour, and is kept anyway — knowingly.** The ticket's
    premise for (c) was that `HF_HUB_OFFLINE=1` on a black-holed network still stalls on a TCP
    timeout. **That premise is false**, measured during this review on the pinned `huggingface_hub`
    1.24.0 with `socket.socket.connect` patched to record attempts: with the guard removed and
    `HF_HUB_OFFLINE=1` set, `model_info` returned control in 0.2s with **zero** connect attempts —
    `utils/_http.py`'s `hf_request_event_hook` raises `OfflineModeIsEnabled` (a `ConnectionError`)
    before any socket work, and `resolve_model_revision`'s existing `except Exception` already folded
    that into the same `None`. (The repo knew this: `tests/conftest.py` says so in passing, in its
    "why `HF_HUB_DISABLE_TELEMETRY` and not `HF_HUB_OFFLINE`" note.) The guard is kept because lode
    now *promises* this behaviour to users in four places, and a promise worth making is worth
    enforcing and testing locally rather than inheriting from a transitive dependency — and because
    lode's check is read live, where `huggingface_hub` freezes `HF_HUB_OFFLINE` into a module
    constant at import (the same import-time-freeze trap `tests/conftest.py` documents). It is
    recorded as belt-and-suspenders, **not** as a stall that was fixed.
  - **The stall the premise described is real, just elsewhere: `lode-w5nr`.** With `HF_HUB_OFFLINE`
    *unset* and no network, the probe is genuinely unbounded — `huggingface_hub`'s
    `default_client_factory` builds its `httpx.Client` with `timeout=None`. No offline-flag check can
    see that case; it needs a bound of its own.
    **Update (lode-w5nr, 2026-08-02) — bounded; see the `lode-w5nr` entry at the end of this file.**
  - **What changed:** `lode models pull`'s docstring (`src/lode/cli.py`) now says retrieval is fully
    offline after a warm and indexing makes one metadata call per indexed version, rather than
    claiming both are offline. `resolve_model_revision` (`src/lode/embedding.py`) now checks
    `lode.config.hf_hub_offline()` before attempting the HTTP call and returns `None` immediately if
    set. The private `_hf_hub_offline()` helper that
    used to live only in `cli.py` moved to `lode.config.hf_hub_offline()` (public) once a second
    module needed the identical check, rather than duplicating it. `README.md`, `docs/onboarding.md`,
    and `docs/configuration.md`'s "Models" section, which all repeated the same "fully offline for
    indexing and retrieval" claim, are corrected to match.
  - **Test trap, hit for the second time in this one function.** The acceptance test as first written
    stubbed `huggingface_hub.model_info` to *raise*, which `except Exception: return None` silently
    swallows — it stayed green with the short-circuit deleted. Now counts calls instead (see the
    docstring on `test_resolve_model_revision_short_circuits_under_hf_hub_offline`). **Anything
    testing this function must count or time, never raise** — lode-dj6m's review caught the identical
    vacuity in the sibling test.
  - **If a future ticket wants (a) anyway** (e.g. because the live-probe network cost on every
    indexing run turns out to matter more than the DETECT-semantics purity), it needs to re-open and
    explicitly resolve the tension with `docs/storage.md`'s DETECT-not-PIN framing first — this entry
    is that trigger, not a blanket "don't."
  - **Update (lode-j5r2):** landed — the probe is once per **process** again, so the four doc sites
    this entry names above are corrected back to "per process". This entry's own "per indexed
    version" wording stays as written (this file is a dated log — an entry narrates history, it is
    not rewritten); the fix itself is the next entry below.

- **2026-08-02 (lode-j5r2) — `worker.drain` hoists ONE embedder across its main loop; `lode work`
  shares one further still across every poll pass of its run.** Filed during `lode-r4r2`'s review: that
  ticket corrected `lode models pull`'s docstring (and three sibling docs) to say indexing makes one
  HuggingFace metadata call **per indexed version**, because that was what `_embed_handler` actually
  did — `lode.embedding.embed`'s `embedder or FastEmbedEmbedder(settings)` fallback built a brand-new
  instance every job, so a drain of N queued versions paid N full ONNX model loads (measured ~1.5s
  each) *and* N live `model_info` probes, not one.
  - **The fix:** `drain()`'s main claim/run loop now constructs (or reuses, if the caller supplies
    one via the new `embedder=` parameter) exactly ONE `FastEmbedEmbedder` and threads it into every
    `embed` job via `_embed_handler`'s own new `embedder=` parameter — the same seam `embed()` already
    exposed and the TUI's capture screen already uses for the identical reason (module docstring,
    `lode-0wj.4`). The swap is guarded on handler *identity*
    (`registry.get("embed") is _embed_handler`), not job-type membership, so a test that injects its
    own stub "embed" handler is completely unaffected — no `functools.partial` wrapper is ever applied
    over a caller-supplied handler, only over the real one, and the module-level `_REGISTRY` singleton
    is never mutated (the swap builds a shallow per-call copy). `lode work`'s CLI command (`cli.py`)
    goes one step further: it constructs the shared embedder itself, once, *before* the polling
    `while True:` loop, and passes it into every `drain()` call that loop makes — every pass of
    `--loop` *and* of `--wait`, which share that loop — so the amortization holds for the whole
    process, not just a single drain pass with several jobs queued at once.
  - **Why not cache across `drain()` calls by default:** `drain()`'s own default (`embedder` omitted)
    still constructs a fresh instance per *call* — correct for a caller with no reason to keep one
    around (e.g. a test, or a future one-off caller). Sharing across an entire process's lifetime is a
    decision the *caller* makes by holding one instance and passing it in every time, which is exactly
    what `cli.py`'s `work` command now does; `drain()` itself stays a plain, stateless function with no
    module-level embedder cache of its own.
  - **Docs corrected back to "per process":** `lode models pull`'s docstring (`src/lode/cli.py`),
    `README.md`, `docs/onboarding.md`, and `docs/configuration.md`'s "Models" section — the same four
    sites `lode-r4r2` corrected to "per indexed version" — now say "per process" again, since it is
    true again. `FastEmbedEmbedder.warm()`'s own docstring (`src/lode/embedding.py`), which had named
    this exact gap ("worse than once per process ... that is lode-j5r2, filed rather than fixed
    here"), is corrected in place. The *live* home for the fact itself is `docs/storage.md`'s async
    work queue section, per CLAUDE.md's routing rule — this entry is the dated log, not the record a
    reader should have to find.
  - **Test proven non-vacuous the way this function's own history demands** (`lode-dj6m` and
    `lode-r4r2` each caught a raising-stub trap here once already): a new `drain()`-level test counts
    both `FastEmbedEmbedder` constructions and `model_revision()` probes across a 3-job drain using a
    counting stub — never a stub that raises, which `_embedder_model_revision`'s own
    `except Exception: return None` would silently swallow into a false pass. The stub mirrors the
    real class's own one-time-probe caching (`lode-dj6m`) because without it even a correctly *shared*
    instance would probe once per `embed()` call and the probe assertion would fail for the wrong
    reason; asserts exactly 1 construction and exactly 1 probe across 3 queued jobs, and that all 3
    land `done`. Re-proven under sabotage during review: with the identity guard forced false the test
    fails `3 == 1`. A **second** test (`tests/test_cli.py`) pins the *process*-level half separately —
    two poll passes of `lode work --loop`, one construction — because nothing else does: the obvious
    future tidy-up (moving `cli.py`'s construction inside the polling loop) would otherwise revert it
    with every gate green and six doc sites left lying.
  - **The trade this makes, named because half of it was a surprise (found in review).** A long-lived
    embedder keeping the ONNX model resident is the expected, intended cost. The unintended half is
    that `FastEmbedEmbedder.model_revision()` latches its first result for the instance's lifetime and
    **deliberately caches a FAILED probe too** (`embedding.py`'s own comment: keying off the value
    would re-probe on every call for exactly the offline case that can least afford it). That latch
    was written when instances were per-job; it now spans a process. Measured during review, first
    probe failing and every later one succeeding: a shared instance returns `None` five times for one
    `resolve_model_revision` call, where five per-job instances return `None` once and then the real
    SHA. So a single transient probe failure at the head of an hours-long `lode work --loop` stamps
    `model_revision = NULL` on **every** version indexed for the rest of that process — degrading
    `lode status`'s drift check to "mixed" for the whole session, with no self-heal short of a
    restart, where before it cost exactly one version. Accepted, not fixed here: re-probing per
    `drain()` call is a behaviour change of its own and is filed as `lode-fxse`. Note this makes
    `lode-w5nr` (bounding the probe) matter *more*, not less: post-fix the unbounded no-network stall
    is paid once per process rather than once per version, but its NULL result now sticks for the run.
  - **This is not the `lru_cache` alternative the ticket rejected, and not a drift toward PIN.** The
    ticket rejected memoizing `resolve_model_revision` partly because a long-running process would
    then read a cached rather than live revision. Per-*process* caching is not that concession: it is
    the semantics `lode-r4r2`'s entry above already describes as intended ("one metadata call per
    process"), and the per-*job* probing this fixes was the accident. `lode status`'s drift check is
    untouched — it calls `resolve_model_revision` directly, never through an embedder, so it still
    reads live. The `DETECT, not PIN` decision (`storage.md`, `lode-crh8.1`) is unaffected.
  - **Update (lode-fxse) — fixed: option (b), a bounded per-`drain()`-call retry, not left as
    documentation-only.** Of the three options this entry's own ticket named — (a) leave it,
    documented only; (b) retry the probe once per `drain()` call; (c) have
    `resolve_model_revision` distinguish "deterministically unavailable" from "transiently failed"
    so the latch means what its comment claims — **(b)** landed.
    `FastEmbedEmbedder.reset_revision_probe()` (`embedding.py`) is a new seam `drain()` calls once
    per call, before that call's jobs run — never once per job, and `worker.py` never reaches into
    `_revision_probed` itself, exactly as this ticket demanded. **It is conditional, not an
    unconditional cache-bust**: it re-arms the latch only when the cached result is already `None`
    (a prior probe failed) and is a no-op once a probe has *resolved* a real revision — so a
    successfully-resolved installation keeps paying the probe exactly once per process, same as
    `lode-j5r2` intended, and only a probe that would otherwise stay stuck at `NULL` pays for a
    retry, at most once per poll tick, never once per job. Option (c) was **not** taken — a bigger
    change than this ticket's fix needed, since (b) alone already makes the retry safe for the
    deliberately-offline case without that distinction (next paragraph).
  - **Why (b) is safe for exactly the case its own comment worried about.** The rejected concern
    was "keying off the value would re-probe on every call for exactly the offline/unpinned-model
    case that can least afford it" — true if checked on *every* `model_revision()` call (which
    `reset_revision_probe()` never does), false at the *once-per-`drain()`-call* granularity this
    fix actually uses: `resolve_model_revision` short-circuits under `HF_HUB_OFFLINE` or an
    out-of-pinned-set `model_cache_identity` *before* touching `huggingface_hub` at all (`lode-r4r2`),
    so re-arming the latch for that case costs a cheap local check, never a live network round trip
    — retrying it once per poll tick is free. The only case a retry genuinely costs anything is a
    real, unreachable-network failure without `HF_HUB_OFFLINE` set, and there the cost is exactly
    what `lode-w5nr` already bounds it to (`settings.hf_probe_timeout_s`, 5.0s default) — once per
    poll tick with pending embed work, not once per job, self-healing within one
    `--loop`/`--wait` interval instead of needing a restart.
  - **Known and accepted: a SUSTAINED real outage has no backoff of its own** (review finding). The
    retry cadence is whatever `--interval` happens to be (`work_poll_interval_s`, 5.0s default) —
    a job-polling knob, now doubling as a network-retry cadence nothing explicitly owns. Through a
    multi-hour HF outage with embed work continuously pending, each tick adds up to
    `hf_probe_timeout_s` (5.0s) of blocking probe. Accepted rather than fixed: it is bounded per
    tick by `lode-w5nr`, costs nothing on an idle queue or a `HF_HUB_OFFLINE` install, and the
    obvious remedy (exponential backoff on consecutive failures) is state this seam deliberately
    does not carry — the whole point of (b) over (c) was that `drain()` owns *when* to retry and
    `FastEmbedEmbedder` owns *whether*, with neither modelling failure history. Revisit only with a
    real report; a user hitting it can set `HF_HUB_OFFLINE` and pay nothing.
  - **Test proven non-vacuous the way this area's own history demands** (lode-dj6m, lode-r4r2,
    and this ticket's own description each name the same trap): a stub that *raises* is swallowed
    by `_embedder_model_revision`'s `except Exception: return None`, so every new test here counts
    calls instead. `tests/test_embedding.py` pins `reset_revision_probe()` in isolation — one test
    proves a failed probe is retried and the healed result then latches again, a second proves a
    successful probe is untouched by a reset (probe count stays 1). `tests/test_worker.py` pins the
    `drain()`-level integration — two `drain()` calls against the *same* embedder (mirroring
    `cli.py`'s `work` command holding one embedder across every poll pass) prove a first-call
    failure is retried on the second call.
  - **Counting calls is necessary but not sufficient — the seam needed its own test (review
    finding).** `drain()` reaches the retry through `getattr(embedder, "reset_revision_probe",
    None)`, a string literal that no rename refactor and no type checker follows, and every
    `drain()`-level test above substitutes a stub defining whichever name that literal happens to
    say. So the literal agreeing with the real class was pinned by nothing: renaming
    `FastEmbedEmbedder.reset_revision_probe` (updating its real call sites, as a rename does
    automatically) left the `getattr` resolving to `None`, `drain()` silently no-opping, this whole
    fix dead — and the suite green, 135/135, measured. The branch's original stub-based mirror test
    for the *success* half was vacuous for the same family of reason, one step removed from the
    raising-stub trap: it hard-coded the "no-op on success" contract into its own stub's
    `reset_revision_probe`, so it asserted on itself and passed against the pre-fix code unchanged.
    Both are now replaced by one test driving the **genuine** `FastEmbedEmbedder` through three
    `drain()` passes (`@pytest.mark.real_embedder`, with only the ONNX load and
    `huggingface_hub.model_info` faked), asserting on the `model_revision` actually written to the
    vector rows: NULL on the blip's own pass, healed on the next, and still cached on the third. It
    is the only test that can pin the success half honestly, and it fails under all three sabotages
    (method renamed, `drain()`'s call removed, the reset made unconditional).
  - **The live record moved.** `docs/storage.md`'s async work-queue section (not this dated log)
    now describes the fixed, self-healing behavior instead of the unfixed latch — per this file's
    own preamble routing rule. `FastEmbedEmbedder.model_revision()`'s and `warm()`'s docstrings
    (`embedding.py`) and `drain()`'s own docstring (`worker.py`) are corrected in place; the module
    docstring narrative is not duplicated a further time here.

- **2026-07-28/29 (lode-yrtu) — HUMAN DECISION: who owns machine-local worktree-leak detection —
  widen `/land`'s existing Section 4 sweep, not a new entry point and not `/sweep`.** Discovered
  while landing lode-25xp: `/land`'s backstop sweep reported `not-merged=8` out of 14–18 worktree
  directories under `.claude/worktrees/`, and none of them were the single dirty-worktree residual
  lode-9hgu already accepted.
  - **The size motivation was inflated ~3x and re-measured.** Per-worktree `du -sh` counts `venv/`
    bytes that are hardlinked across every worktree, the main venv, and the uv cache — removing one
    worktree frees none of them. The only honest number is the sum of files with link count == 1
    (bytes that actually disappear on `rm`): **~940MB** across the target class (clean, not-merged,
    unlocked `worktree-agent-*`), not "the bulk of 2.2GB" as first measured. **Any future size claim
    in this area must use the unshared-bytes method**, not per-dir `du -sh` (which overstated by
    ~7x here) or even `du -sh --count-links` (which overstates the opposite direction by counting
    shared bytes as if every worktree owned them outright). The real disk hog on this machine is
    `~/.cache/uv` (3.1GB) and `~/.cache/pip` (1.0GB), which no worktree GC touches and which stayed
    explicitly out of this ticket's scope.
  - **Item-4 check, done FIRST as the note demanded, before widening anything:** three
    clean+merged+unlocked worktrees flagged on 2026-07-28 as "the existing sweep should already
    reclaim these" (`agent-a4b712b9130603520`/`land/lode-s1ia`, `agent-aa13e76dcfffb28f6`/
    `land/lode-sdjb`, `agent-aa5d13f2d86731578`/`land/lode-rfon`) were **re-checked on 2026-07-29 and
    are gone** — `git worktree list --porcelain` no longer lists any of them. Confirms this was a
    timing gap (the sweep simply hadn't run since they merged), **not a live predicate bug** in the
    existing merged-into-trunk reclaim path. Widening was safe to proceed with.
  - **Three options were on the table; (a) was chosen:**
    (a) widen `/land`'s existing Section 4 sweep to also reclaim clean, not-merged
    `worktree-agent-*` worktrees; (b) a separate machine-local `/gc` entry point; (c) `/sweep`
    surfaces the leak with a charter amendment. **(c) rejected**: `/sweep`'s own charter says
    "surface only, never act" and its dedup is a durable **cross-machine** digest issue — but a
    worktree leak is **machine-local**, a genuine design mismatch (a leak on machine A would surface
    as a phantom item on every other machine's digest), not merely a scope question. **(b)
    rejected**: a new entry point nobody runs automatically costs more than it buys when (a) is
    available at near-zero marginal cost — `/land`'s Section 4 already enumerates every worktree and
    already computes the bucket counts every pass, on the one machine that's the right machine to
    run this. **(a) chosen**: smallest change, no new skill, no charter conflict, and the sweep
    already runs unattended via `/loop 5m /land`.
  - **Mechanism: reclaim the DIRECTORY, keep the branch REF.** `/land`'s existing sweep coupled
    `git worktree remove --force` with `git branch -D` unconditionally; for a clean worktree those
    are separable — any commits the build made stay reachable via the surviving
    `worktree-agent-*` ref. Scoped via a `case "$BR" in worktree-agent-*)` guard in the loop's
    not-merged branch (`.claude/skills/land/SKILL.md` Section 4) — every other not-merged shape (a
    `land/<id>`-branched reviewer/rebase-pickup worktree, a detached worktree, anything else) is
    completely unaffected.
  - **Verified before shipping (acceptance criterion 3): removing the directory while keeping the
    ref loses no reachable commits, INCLUDING the detached-HEAD case — by construction, not by
    testing luck.** A detached worktree's porcelain `branch` field is always empty, and the `case`
    pattern `worktree-agent-*)` can never match an empty string — so a detached worktree structurally
    cannot enter this reclaim path at all; it always falls to the unchanged default arm (kept, dir
    and all). The new path is therefore only ever reachable for a worktree that DOES have an
    attached branch, which is exactly the case the "keep the ref" argument covers. No rescue-ref
    dance is needed because the case that would need one is provably unreachable here.
  - **Accepted residual: a dir-only-reclaimed branch ref persists indefinitely.** Nothing in this
    design ever deletes it — an abandoned/bounced branch, by definition, never merges into `trunk`,
    so the third bare-ref backstop's own `merged`-into-`trunk` guard (below) never fires for it
    either. A lightweight ref costs near-nothing next to the ~100MB directory it used to anchor;
    if the accumulation of such refs is ever material, a future ticket can add an explicit
    age-based ref sweep for this specific case. Out of scope here.
  - **Corollary for an INTERRUPTED build whose commits were never pushed** (the shape this very
    ticket's own build hit — a producer killed by three API 500s, `origin/land/<id>` nonexistent, bd
    notes saying "DO NOT DELETE"): its worktree is a clean-or-dirty `worktree-agent-*` like any other,
    so if it is clean and ages past the floor, the sweep reclaims the DIRECTORY out from under a
    resume that was told to reuse it. Nothing is lost — the commits are on the kept ref — but the
    recovery is not automatic and is worth stating once: re-materialize with
    `git worktree add .claude/worktrees/<name> worktree-agent-<name>`, then resume in it. A build with
    UNCOMMITTED work is never in this position at all; the dirty-tree guard keeps it (lode-9hgu).
  - **Guard against eating an in-flight build: an AGE FLOOR on the worktree's last commit
    (`LAND_WORKTREE_DIRONLY_MIN_AGE_SECONDS`, default 21600s/6h), not the lock start-token check.**
    The ticket's own text suggested preferring the token check as "a stronger liveness signal than
    age alone" — it is, but it is unavailable for exactly the case that matters here.
    `.claude/agents/coding.md` unlocks its build worktree immediately after its FIRST commit
    (lode-oqr), and the entire rest of a build's cycle — more edits, gates, more commits, push,
    hand-off — runs UNLOCKED and NOT-MERGED from that point on. A `git worktree lock` reason (and
    the pid/start token in it) exists ONLY while the worktree is actually locked; once unlocked,
    that information is simply gone, so there is nothing left to compare a token against for the
    entire window this widening targets. A worktree that is unlocked, not-merged, and momentarily
    CLEAN (the instant between one commit and the build's next edit) is otherwise indistinguishable
    from a genuinely abandoned one using anything `git worktree list --porcelain` exposes. Age of
    the last commit is the only signal that remains, and it fails SAFE in the direction that
    matters: a build still actively cycling has a recent `HEAD` commit almost by construction, so a
    generous floor skips it every time — at the cost of a genuinely idle worktree waiting a few
    extra hours to be reclaimed, which costs nothing since the branch ref (see above) is never lost
    either way. 6 hours was chosen as comfortably longer than any single producer build-to-hand-off
    cycle (typically well under an hour per `.claude/agents/coding.md`'s own cycle), while still
    reclaiming space same-day. **The age floor is a stopgap, not the ceiling of what is possible** —
    recorded so a future reader does not have to rediscover it. The deeper fix is a liveness marker
    that outlives the lock: an agent (or the harness) touching a per-worktree heartbeat file for as
    long as a session still holds it would let the sweep separate "idle 6h because abandoned" from
    "idle 6h because between commits" exactly, instead of guessing from commit age. Not built here —
    it touches the producer/harness session lifecycle, well outside `/land`.
    **Update (lode-t76f, 2026-11-17): the builder no longer unlocks, so a live build does not run
    unlocked.** The age floor stays, for a different reason: every candidate that reaches the
    dir-only arm is unlocked by then (released when its agent exited, or its stale lock cleared), so
    there is still no token to compare. See the `lode-t76f` entry below.
  - **Criterion 6 answered: the lock IS per-session, not per-agent, and the resulting leak class is
    fixed here, folded in per the human note (not split into a separate ticket).** Confirmed live:
    raw `.git/worktrees/<name>/locked` reasons showed 3 of 4 (and, in the original 2026-07-28
    measurement, 4 of 5) locked worktrees sharing ONE pid — the harness/session process, not a
    per-agent one. Since `locked` is tested first, ahead of every other predicate, a dead session
    leaked every worktree it had ever locked, forever. Fixed by `scripts/worktree-lock-stale.sh`
    (tested: `tests/test_worktree_lock_stale.py`, 9 cases against real processes and real
    `/proc/<pid>/stat` files, no mocking): a lock is treated as stale iff `kill -0 <pid>` fails, OR
    the pid is alive but `/proc/<pid>/stat`'s own `starttime` (field 22, robustly extracted via the
    LAST `)` in the line — `comm` can itself contain parens/spaces) no longer matches the `start
    <token>` the harness recorded at lock time (pid reuse). This closes the reuse hazard that makes
    plain `kill -0` alone unsafe, without resorting to a wall-clock window — unlike
    `scripts/land-lock.sh`'s OWN staleness window, which exists because ITS recorded pid is a single
    Bash tool sub-invocation, structurally always-dead by the time a later invocation reads it (pid
    liveness is meaningless there); the pid recorded in a `git worktree lock` reason is the long-lived
    session process, so liveness IS a meaningful signal once the reuse hole is closed. A lock this
    script cannot positively prove dead is left alone (fail closed) — getting this wrong in the other
    direction risks exactly what lode-oqr already cost once: destroying a live build's worktree. NOTE
    on drift: the original 2026-07-28 measurement said "4 of 5 share one pid (1105248)"; that pid was
    gone by 2026-07-29 (a different session), and the sharing was then 3-of-4 under a different pid.
    The PATTERN held, the specific numbers did not — do not hard-code any pid or count.
  - **Adjacent observability defect, also fixed here (folded into the same ticket per its own
    scope): the two bare-ref backstops (`land/*` orphans and `worktree-agent-*` orphans) now report
    only deletions that ACTUALLY happened.** OBSERVED live: a prior pass printed "backstop2: deleting
    stale local ref land/lode-rlyx--agent-aad6b30a923856fb7" while the ref still existed afterward —
    `git branch -D` had refused it (still checked out in a locked worktree) and the trailing `|| true`
    swallowed that failure silently. Same class of bug lode-bns3 already fixed for the main worktree
    loop (counting an attempt rather than the remove's real exit status), now applied to the two
    backstops that had missed it. Fixing this also required switching both loops from a trailing pipe
    (`git for-each-ref ... | while read -r BR; do ...; done`) to process substitution
    (`< <(...)`) — a counter assigned on the right side of a pipe runs in a subshell and is lost the
    moment the loop ends, so the old shape could never have reported real counts even with the exit-
    status check added; the new shape (matching the main worktree loop's own already-correct
    convention) makes the counters actually survive to the summary echo.
  - **Full mechanism lives in code + tests, not restated at length here:**
    `.claude/skills/land/SKILL.md` Section 4 (the widened loop + both backstop fixes),
    `scripts/worktree-lock-stale.sh` (the stale-lock detector), `tests/test_worktree_lock_stale.py`
    (its tests), and [docs/agents-workflow.md](agents-workflow.md#worktree-gc-widened-to-reclaim-clean-not-yet-merged-builder-worktrees-lode-yrtu)
    (the summary + the `LAND_WORKTREE_DIRONLY_MIN_AGE_SECONDS` tunable's home).

- **2026-07-28 (lode-ysr6) — `scripts/gate-lib.sh`'s `GATE_ADVISORY` contract made structural, not
  an ordering convention.** `GATE_ADVISORY` used to be set by a separate `GATE_ADVISORY=(...)`
  statement each consumer wrote below its own source line, so a `gate_could_not_run` call site placed
  above that statement still exited 2 with a correct banner while silently emitting only half the
  contract — and nothing mechanical caught it: not `set -u`, not shellcheck, not the library's own
  tests. **Decided: bind `GATE_ADVISORY` at source time instead**, from positional arguments on the
  source line itself (`. gate-lib.sh "advisory line 1" "advisory line 2"`) — the assignment becomes
  part of the `source` command, so there is no longer a separate statement for a call site to sit
  above.
  - **Correction the original proposal did not anticipate, verified empirically on bash 5.2:** `source
    file` with ZERO trailing tokens does not clear `$@` inside `file` — it inherits the calling
    script's own positional parameters unchanged. A naive, unconditional `GATE_ADVISORY=("$@")` would
    therefore have leaked a no-advisory consumer's own CLI argv (e.g. `release-bump.sh`'s range
    argument) into the advisory trailer. Closed by requiring an explicit `--no-advisory` sentinel:
    every consumer now passes either its advisory strings or that literal sentinel, never nothing — a
    narrower discipline than the old ordering convention, and swept once per consumer file by
    `tests/test_gate_lib.py`.
  - **Weighed and rejected: keeping the separate assignment because it reads better.** The ticket
    raised this explicitly — a plain `GATE_ADVISORY=(...)` near the top of a consumer is arguably
    easier to read than threading two strings through a source line. Overruled because the two are
    not comparable: the readability cost is paid once, visibly, by whoever writes the source line,
    while the ordering hazard was silent and unpoliceable by any of the three mechanisms above. The
    ticket also predicted the positional-parameter restore behaviour would need its own comment to be
    safe; it does, and the header carries it. Recorded here so the trade is not rediscovered a third
    time: the header states the outcome, not the alternative that lost.
  - **`scripts/gate-lib.sh`'s header comment (its `GATE_ADVISORY` section) is the OPERATIVE copy** —
    the full usage contract, the bash-5.2 verification and the enforcement story live there, and are
    corrected in place as the mechanism changes. The prose above is this log's dated snapshot of what
    was decided and why; if the contract later changes, it changes in the header, and this entry gets
    a dated supersession marker rather than a rewrite (see this file's preamble). (Recorded late:
    `lode-ur6o` was normalizing this file when `lode-ysr6` landed, so `lode-ysr6` left the record in
    the header and `lode-szgb` folded it in here afterwards.)
- **2026-08-05 (lode-nwqb) — REJECTED: replacing `gate-lib.sh`'s `--no-advisory` sentinel with an
  assignment-prefix binding (`GATE_ADVISORY_LINES=... . gate-lib.sh`).** Filed while reviewing
  `lode-ysr6`, which adopted the source-positional-args shape (see the entry immediately above) plus
  the `--no-advisory` sentinel. The alternative: bind the advisory through a variable-assignment
  *prefix* on the source command instead of positional args — `gate-lib.sh` reads
  `GATE_ADVISORY_LINES` and `mapfile`s it into `GATE_ADVISORY`; "no advisory" becomes the natural
  unset default, so the sentinel, its enumerate-and-assert sweep, that sweep's non-vacuity proof, and
  the per-consumer sentinel comments all disappear.
  - **Re-measured empirically on bash 5.2.21 (not taken on the ticket's word, per its own AC):** a
    prefix assignment on a `source`/`.` command does **not** persist into the calling shell in
    default mode (`GATE_ADVISORY_LINES` reads unset immediately after the source returns) but **does**
    persist under `set -o posix` (confirmed: it survives with the exact value intact). `.` is a POSIX
    special builtin, and the persistence of assignment prefixes on special builtins is specified
    behaviour, not an accident of this bash build.
  - **Decided: keep the `--no-advisory` sentinel.** Three reasons, weighed together rather than any one
    being decisive:
    1. This is a redesign of finished, gated, behaviour-verified shared gate infrastructure, not a
       review cleanup — `lode-ysr6`'s own ticket text said "decide before building," and a reviewer
       swapping the already-decided mechanism wholesale is out of remit for a follow-up ticket to do
       unilaterally without a fresh, deliberate decision. This entry is that decision, and it declines.
    2. The measured mode-dependent persistence trades one *documented, already-tested* subtlety (the
       positional-parameter restore behaviour `lode-ysr6` already covers) for a *less-known,
       mode-dependent* one. No consumer runs POSIX mode today, but this is the same class of
       bash-vs-sh divergence `lode-zlg8` exists to guard against — swapping a known hazard for a
       differently-shaped one is not a demonstrated improvement.
    3. It loses the bash array at the point the value is built: advisory lines become a
       newline-joined string that must be reconstituted with `mapfile`, which is more machinery, not
       less, exactly where `lode-ysr6` was trying to remove machinery.
  - Honest assessment carried over from the ticket that raised this: the prefix-binding shape is
    arguably cleaner at consumer call sites (no sentinel token to remember), but "arguably cleaner
    at the call site" was not enough to outweigh points 1–3 above. Recorded here, and in
    `scripts/gate-lib.sh`'s own header, so this is not rediscovered a third time.
- **2026-08-02 (lode-w5nr) — `resolve_model_revision`'s HF probe is now bounded by an explicit
  per-call timeout, closing the stall `lode-r4r2` named but could not cover.** Filed during
  `lode-r4r2`'s review: with `HF_HUB_OFFLINE` *unset* and the network black-holed (captive portal, VPN
  down, air-gapped host that never set the flag), `huggingface_hub.model_info()` blocked for the OS TCP
  connect timeout (~130s on Linux) before `resolve_model_revision`'s own `except Exception: return
  None` recorded `model_revision = NULL` anyway — no offline-flag short-circuit can see this case, since
  it fires only when the flag is set.
  - **Root cause, measured:** `huggingface_hub`'s `default_client_factory`
    (`utils/_http.py`) builds its shared `httpx.Client` with `timeout=None` — deliberately disabling
    `httpx`'s own 5s default. `HfApi.model_info()` does, however, accept a `timeout: float | None`
    keyword and forwards it straight to the per-request `get_session().get(..., timeout=timeout)` call.
    Verified empirically against a real black hole (a TEST-NET-1 address, `HF_ENDPOINT` pointed at it):
    with no `timeout` kwarg, a request to that address must be killed rather than waited out; passing
    `timeout=3.0` raised `httpx.ConnectTimeout` in ~3.02s. `httpx` honors a per-request timeout override
    even though the client itself was constructed with none. Note what a float `timeout` means to
    `httpx`: `Timeout(5.0)` sets `connect`/`read`/`write`/`pool` to 5.0 **each** — a per-phase bound, not
    a total-call one, and applied per hop under the client's `follow_redirects=True`. So `5.0` does not
    cap a slow-but-alive HF at 5s total; it caps each phase, which is why a black hole (connect only)
    returns in ~5s while a legitimately slow metadata GET is not cut short.
  - **This is option (a) of the ticket's three sketched directions.** Not (b), a lode-owned client
    factory via `set_client_factory()` — but **not for the reason first recorded here.** "It would also
    bound `fastembed`'s downloads" is refutable: `httpx.Timeout(connect=5.0, read=None, write=None,
    pool=None)` bounds exactly the black-hole phase and leaves a multi-hundred-MB read unbounded. The
    real reasons: (i) it would not be a complete bound anyway — `fastembed` fetches from its GCS mirror
    with a bare, untimed `requests.get(url, stream=True)`
    (`fastembed/common/model_management.py`), outside `huggingface_hub` entirely, so no client factory
    reaches it; and (ii) `get_session()` memoizes `_GLOBAL_CLIENT` on first use, so a factory must be
    installed before *any* hf call anywhere in the process — an import-time mutation of third-party
    global state from a library module, a worse altitude than a threaded kwarg, not a better one. lode
    owns exactly two hf call sites, so threading scales fine at n=2. Not (c) (a bounded wait wrapped
    around the call in lode's own code) either — unnecessary once (a) works.
  - **Scope: this bounds the probe, not the weights load.** It is the last unbounded hf call on a
    *warm*-cache `lode work`, which is what makes it the right fix — `fastembed`'s `download_model`
    tries `local_files_only=True` first, so a warm cache makes no network call of its own. But that
    attempt is wrapped in `except Exception: pass`, and a cold, partial, or unverifiable cache falls
    through to untimed `model_info` + `list_repo_tree` + `snapshot_download` under a retry loop. Those
    are `fastembed`'s call sites, not lode's; `HF_HUB_OFFLINE=1` (which flips `local_files_only` on) is
    still the only thing that bounds them, and `lode models pull` is where that cost belongs.
  - **What changed:** `resolve_model_revision(model_name, *, timeout_s)` (`src/lode/embedding.py`) takes
    a new required keyword-only `timeout_s`, forwarded to `model_info(hf_source, timeout=timeout_s)` —
    required, not defaulted, so a caller cannot silently reintroduce the unbounded wait by omission.
    Both production call sites thread it from the new `Settings.hf_probe_timeout_s` knob (`runtime`,
    default `5.0`, [configuration.md](configuration.md#models)): `FastEmbedEmbedder.__init__` caches
    `settings.hf_probe_timeout_s` and passes it from `model_revision()`, and `cli.py`'s
    `_model_revision_status` (the `lode status` drift check) passes it directly. `5.0` was chosen to
    match `httpx`'s own disabled default (the exact figure `huggingface_hub` turned off) rather than the
    existing `fetch_timeout_s` (`10s`) — this is a small metadata GET, not a page fetch.
  - **Blast radius, and why the fix doesn't need to change with it:** at the time this ticket was filed,
    the write path (`embed()`) constructed one `FastEmbedEmbedder` per indexed version, so a hang could
    recur once per version drained. A concurrent sibling, `lode-j5r2`, hoists ONE shared
    `FastEmbedEmbedder` across a whole `drain()`/`--loop` process, cutting that to one hang per process
    — reducing exposure, not eliminating the need for a bound: an untimed probe still blocks the first
    (and only) call for the full OS TCP timeout regardless of how many times it would otherwise have
    been made. The user-visible symptom described in this ticket (an unexplained multi-minute stall in
    `lode work` with no output) is unchanged in kind either way, just capped at once per process instead
    of once per version after `lode-j5r2` lands. `resolve_model_revision`'s call signature was extended
    (a new required kwarg), never moved or renamed, specifically so it merges cleanly regardless of
    which of the two branches lands first.
  - **Test trap avoided (third time in this function, after `lode-dj6m` / `lode-r4r2`):** a stub that
    merely raises is swallowed by `except Exception: return None` and asserts nothing about whether a
    timeout is actually applied. The acceptance tests instead capture the `timeout` kwarg
    `huggingface_hub.model_info` receives and assert its value
    (`tests/test_embedding.py::test_resolve_model_revision_forwards_timeout_s_to_model_info` and
    `::test_fast_embed_embedder_model_revision_resolves_caches_and_threads_timeout`, the latter proving
    the `Settings` knob reaches the network call through the real `FastEmbedEmbedder` seam, not just the
    bare function) — both were sabotage-tested non-vacuous by reverting the `timeout=timeout_s` argument
    and watching them fail before restoring it.
  - **A fourth instance of the same trap, found in review and fixed here:**
    `::test_resolve_model_revision_unknown_model_returns_none_no_network` had stubbed `model_info` with
    a stub raising `AssertionError("must not be reached")` — swallowed by the same `except`, so its
    `is None` assertion passed whether or not the stub ran. Proven by bypassing the `identity is None`
    early return and watching the raising form still pass; rewritten to count calls and assert
    `probe_calls == 0`. Counting, never raising, is the rule for this function.
- **2026-08-04 (lode-o7ai) — HUMAN DECISION: a `land-escalated` + `deferred` ticket stays in
  `/sweep`'s digest and current queue, but its `PushNotification` is suppressed; the report keeps
  double-listing it (the `NEW HUMAN-DECISION ITEMS` block, when it's new, plus §2a's unconditional
  deferred section) and now annotates the loud-block row `(deferred)`.** `lode-1q2i` settled only the
  FORWARD direction (a ticket entering/leaving `deferred` never itself drives `$CURRENT`/the
  digest/`PushNotification`) and deliberately left the CONVERSE open: `/sweep` §1's `land-escalated`
  query carries no `--status` filter, so a ticket that is independently BOTH `land-escalated` and
  `deferred` still flows into `$CURRENT` → the digest → (if new) the notify path, and is ALSO listed
  in §2a's unconditional deferred section. This entry is the resolution, on all three sub-questions
  the escalation that filed this ticket recorded as unsettled:
  - **Stay in `$CURRENT`/the digest? YES — §1 keeps no `--status` filter; option (a) (filter it out
    of §1) is REJECTED.** Two reasons: (i) the digest-deletion risk the ticket itself named —
    dropping the row from `$CURRENT_IDS` makes §5 see a removal and rewrite the digest WITHOUT it,
    silently deleting a real, still-open escalation from the durable cross-machine record; (ii)
    **`bd defer` is not one of `land-escalated`'s three documented resolution exits** (land-as-is /
    rebuild / drop — [agents-workflow.md](agents-workflow.md#the-landing-loop--build-review-land),
    "Resolving `land-escalated`"). Deferring therefore does not resolve the escalation — the label
    stays on — so filtering it out of §1 would leave an UNRESOLVED escalation with no surface
    anywhere in the system, defeating `/sweep`'s entire purpose rather than merely risking a
    deletion.
  - **Still notify? NO for the push, YES for the report row.** §7's `PushNotification` call is
    filtered: a row in `$NEW_IDS` whose `bd list` status is `deferred` is excluded from what gets
    pushed. Rationale: `deferred` status means a human has already said "I've seen this, deal with
    later" — re-pushing is noise about something already acknowledged. This is safe specifically
    because escalation always precedes defer in practice: `deferred` tickets are hidden from `bd
    ready` by design, so `/code` cannot pick one up to build and re-escalate it, meaning by the time
    a ticket is both `land-escalated` and `deferred`, a human necessarily saw the escalation before
    parking it. Scope: only the `PushNotification` tool call is filtered — the row still enters
    `$CURRENT`, `$CURRENT_IDS`, and the digest exactly as before, and `$NEW_IDS` itself is computed
    unfiltered, so the dedup state (what counts as "new" on a later pass) is unaffected by this
    filter.
  - **Double-listed in the report? YES, DELIBERATELY — but now annotated.** Neither the `NEW
    HUMAN-DECISION ITEMS` listing nor §2a's deferred listing is suppressed; a row appearing in both
    is information (an escalation that is parked), not redundancy needing cleanup. The `NEW
    HUMAN-DECISION ITEMS` block marks a deferred row's title with a trailing `(deferred)` so a reader
    sees at a glance why it wasn't pushed, and so the §2a duplicate reads as intentional rather than
    as a bug a later edit should tidy away. The **persisted digest body** is intentionally left
    unannotated and unfiltered — annotating it would go stale the moment a ticket's `deferred` status
    flips without its id entering or leaving `$CURRENT_IDS` (the digest only rewrites on an id-set
    change, per §5), so the annotation lives only in the freshly-recomputed, per-pass report, never
    in the persisted record.
  - **Accepted residual, recorded rather than left to be discovered:** if a deferred escalation is
    later un-deferred, it is already in `LAST_IDS` from the prior digest, so no fresh notification
    fires when it becomes active again. Accepted — the human un-deferred it themselves, so they
    already know it's back.
  - **State at decision time: latent, not live.** Verified in the 2026-07-28 `/sweep` pass that
    produced this decision: the open `land-escalated` set and the open `deferred` set had zero
    overlap. Nothing was misbehaving; this closes the gap before it can fire.
  - **Implementation:** `.claude/skills/sweep/SKILL.md` §1 (the `land-escalated` query's `jq` now
    also captures `.status`, `$ESCALATED`-only, into a 4th tab field — the value is already present
    on every row that query returns, no extra `bd` call), §7 (re-derives `$NEW_IDS` in its own
    fenced block per this skill's own cross-block-shell-state discipline — lode-sfnb / lode-x495 —
    filters the push, and produces the annotated report rows), §8 (report format documents the
    annotation and the deliberate double-listing), §2a and the Non-goals bullet (both restated to
    describe the decided behavior instead of pointing at this ticket as still open).

- **2026-08-06 (lode-ppki) — DECISION: `/sweep` §2b's exclude-label list deliberately does NOT
  mirror §2a x §1's decided overlap (lode-o7ai above) — it excludes `land-escalated` but not
  `human`, the opposite direction from what a naive read of that entry might suggest.** §2b lists
  every `in_progress` ticket carrying none of `ready-for-code-review`, `ready-for-land`,
  `needs-rebase`, `sweep-digest`, `land-escalated` — a stranded-work surfacer for tickets claimed but
  never labeled into any pipeline stage. This entry records why its exclusion set diverges from
  lode-o7ai's overlap policy, and corrects a defect an earlier rebuild (lode-r8lc, bounced by
  `/land`'s semantic review) introduced trying to extend that policy here.
  - **The bounced branch's defect:** it excluded SIX labels, adding `land-escalated` AND `human` on
    the stated premise that both are "already surfaced by §1." True for `land-escalated` — §1's
    `land-escalated` query (`bd list --label land-escalated`, no `--status` filter) already covers
    an `in_progress` + `land-escalated` ticket regardless of status, so excluding it from §2b avoids
    a redundant second listing with no new information. **False for `human`** — §1's human source is
    `bd human list --status open --json` (status-filtered, confirmed against `bd human list --help`
    and the skill's own §1 prose), so an `in_progress` ticket that also carries `human` is invisible
    to that query. Excluding `human` from §2b as well left such a ticket surfaced by **neither**
    section — stranded from every consumer, precisely the class of silence `/sweep` exists to close.
    The bounced branch closed one hole (an unlabeled `in_progress` ticket invisible everywhere) by
    opening a smaller one of the identical shape.
  - **Resolution (the minimal of the two options land-review offered): drop `human` from §2b's
    exclude-label list.** An `in_progress` ticket carrying the `human` label now surfaces in §2b's
    stranded section, since §1's `--status open` filter means it has nowhere else to be seen. The
    alternative — making §1's `bd human list` query status-agnostic and keeping `human` on §2b's
    exclude list — was rejected as the non-minimal fix: it would have widened §1's `$CURRENT`/digest
    behavior (a `human`-labeled ticket entering the digest and notify path purely because it also
    became `in_progress`) to solve a problem §2b's own exclude list can solve on its own, with no
    change to §1 at all. `land-escalated` stays excluded — that half of the bounced branch's list was
    verified correct and is unchanged.
  - **Why this is the opposite overlap call from lode-o7ai, deliberately:** lode-o7ai decided that
    §1 and §2a (deferred) *should* overlap for a `land-escalated` + `deferred` ticket — both listings
    stay true simultaneously, and the double-listing is informative (an escalation that is also
    parked). §2b is structurally different: a given ticket can never be true for both §1 and §2b at
    once — and the two halves of §1 are exclusive with §2b for *different* reasons, which is the
    whole substance of this entry: `land-escalated` because §2b's exclude-label list removes it,
    `human` because §1's query is `--status open` while §2b's is `--status in_progress`. There is no
    overlap left to preserve, so §2b does not adopt lode-o7ai's "let it double-list" policy — nothing for
    that policy to apply to. The one case that *does* still double-list is the same one lode-o7ai
    already governs (`land-escalated` + `deferred`, via §1 and §2a) — §2b is not a party to it.
  - **Implementation:** `.claude/skills/sweep/SKILL.md` §2b (new section, mirroring §2a's structure:
    `--limit 0`, `(. // [])` null-empty guard, `@tsv`, no `$CURRENT`/`$NEW_IDS`/digest/notify
    contact, isolated failure handling generalized into one rule shared with §2a), the Non-goals
    section (a new bullet recording this divergence and the no-auto-remediation stance), §8 (a
    `<N> stranded` field and a `## Stranded (in_progress, no pipeline label)` section), and
    `tests/test_bd_list_limit_gate.py`'s `SKIP_PROSE` roster comment (added "2b" alongside "1, 2, 2a,
    4").

- **RTK (the token-optimizing command proxy) is removed from this repo — decided, done
  (2026-08-04, maintainer decision).** The `rtk` golden rule and command reference are gone from
  `CLAUDE.md`, every `rtk`-prefixed call site across `.claude/` skills and agents is now the plain
  command, `scripts/rtk-setup.sh` and the installer line in `scripts/update-tools.sh` are deleted,
  and the `Bash(rtk *)` project permission is dropped. The `rtk` tolerance was also stripped from
  the three guards that carried it (the two `PreToolUse` hooks in `.claude/settings.json` and
  `scripts/sha-fabrication-guard.sh`) and from their pinning tests — a deliberate call: with no
  `rtk` on any machine there is nothing for the alternation to match, and the residual risk is only
  a stale `rtk` binary surviving on some machine and carrying a `bd create --deps blocks:`, a `gh`
  write, or a fabricated SHA past its guard.

  **Update (2026-08-04, maintainer decision)** — this supersedes, in *effect* but not in *record*,
  every entry above that reasons about `rtk`: the `"rtk bd dolt push"` prefix-blind audit
  (`lode-bpl`), `rtk`'s reformatting of `git worktree list --porcelain` (`lode-9j7`), and the `rtk`
  member of the `gh`/`bd` guard wrapper enumerations (`lode-o29m`, `lode-9mbt`, `lode-ij24`). Those
  entries stand as written — they record what was true and why. What changed is only that the tool
  they reason about is no longer installed or referenced.

  The `git log` merge-commit caveat (`lode-eza9`) dies with it: `rtk git log` silently dropped
  `--no-ff` merge commits, which is the *only* reason `CLAUDE.md` carried a bare-`git log` exception
  and `.claude/skills/land/SKILL.md` §1 carried a call-site comment defending it. With `rtk` gone
  every `git log` is faithful, so the caveat and the comment are removed rather than preserved as a
  rule with no live cause. The residue print in `land/SKILL.md` §1 keeps its *substantive* comment
  (residue there is by construction merge commits, and the reset below destroys them) — that fact
  outlives `rtk`.

- **All three `PreToolUse(Bash)` guards extracted from inline config into tested scripts — decided,
  done (2026-08-04, maintainer decision).** The `lode-ij24` (`bd create --deps blocks:` inversion)
  and `lode-o29m`/`lode-9mbt` (external-tracker write) guards had their scanning logic inline in
  `.claude/settings.json` as ~1.4KB and ~3.3KB shell one-liners; they now live in
  `scripts/bd-deps-blocks-guard.sh` and `scripts/gh-write-guard.sh`, reached by the same thin
  wrapper shape `lode-fpmi` already shipped for `scripts/sha-fabrication-guard.sh`. Behaviour is
  unchanged — same regexes, same deny JSON, byte for byte — and the pre-existing hook-level tests
  passed untouched through the refactor, which is what establishes that. Rationale is `lode-fpmi`'s
  own acceptance criterion, applied to the two guards it left behind: *"the guard logic lives in a
  tested script, not untested inline shell"*, because ungated inline shell in config is where this
  repo has already shipped silent undetected-for-months bugs (`lode-mh9g`, `lode-54mo`). Full
  write-up: [agents-workflow.md](agents-workflow.md#all-three-pretooluse-guards-live-in-tested-scripts-not-inline-config-2026-08-04).

  **The fail-open path is new, was raised before landing, and was accepted knowingly.** Inline logic
  could not fail to run; a delegating wrapper can — if `CLAUDE_PROJECT_DIR` is unset *and*
  `git rev-parse` cannot resolve a root, or the script is missing/non-executable, the guard is
  silently skipped. The alternative considered and **rejected** was making the `gh` guard fail
  *closed* on an unresolvable script (consistent with `lode-oii9`'s reasoning for missing `jq`),
  which would brick every Bash call on such a machine. The maintainer chose fail-open for all three,
  matching `lode-fpmi`. **Accepted residual, recorded rather than left to be discovered:** on a
  machine where the root does not resolve, a `gh` write — whose whole premise is that a false allow
  is an unrecoverable public action under the user's name — is gated only by `CLAUDE.md`'s prose
  rule. Each wrapper's fail-open is pinned by a test, as is the exec bit, whose loss would otherwise
  disable a guard with every other test green.

  **`lode-9gm2`'s dash-safety bar moved with the logic** and now binds the wrapper (the part dash
  executes) rather than the collapse step, which runs under `bash "$SCRIPT"`. The static check is
  pattern-substitution-specific instead of a blanket `${` ban, since the wrapper legitimately uses
  POSIX `${CLAUDE_PROJECT_DIR:-…}`; the sabotage test proving dash dies on the bash-only form was
  retargeted at the wrapper, not dropped.

  **Update (2026-08-04, maintainer decision)** — a follow-up sweep removed the last `rtk` mention
  from `docs/` outside this file. The one site that had been *deliberately* kept — the `lode-bpl`
  paragraph in [agents-workflow.md](agents-workflow.md), which quoted the literal
  `grep -rl "rtk bd dolt push"` that the original audit ran — was rewritten to state the durable
  lesson (an enumeration that matches only one spelling of a call misses every site written
  another way) without naming the tool. Nothing was lost: the specific spelling was incidental to
  the failure, and no reader can now reach a dead tool name from an operational doc.
  **This file remains the sole exception, on purpose:** it is a dated log, so its `rtk` entries are
  the record of what was believed and when, and erasing them is exactly what its preamble forbids.
  `.claude/agents/` and `.claude/skills/` were swept in the same pass and were already clean; the
  passive `.beads/issues.jsonl` export is a historical snapshot and is never hand-edited (lode-6ra).

- **The three hand-written liveness pins stay separate, hand-written mechanisms —
  decided, rejected extraction (2026-08-04, maintainer decision, lode-7zap).** By the time
  lode-7zap closed the gap, three tests each pinned "does every allowlist/known-set entry still
  correspond to a real, live thing in a real corpus": `tests/test_land_skill_guard_coverage.py`'s
  `_dead_allowlist_entries` (exact command TEXT, keyed on a bare string, against `land/SKILL.md`'s
  fenced-bash corpus), `tests/test_skill_bash_state.py`'s `_dead_allowlist_keys` (a `(file, var)`
  tuple, matched by an unfiltered violation scan over the shipped skill/agent corpus), and
  that same module's `_dead_known_env_vars` (a bare name, matched by a used-but-unassigned scan
  with the known-set emptied, over the same corpus). The scan primitives each site uses are
  described here by what they compute, not by which function supplies them, because that plumbing
  is itself in motion — lode-dutt reworks how the two `test_skill_bash_state.py` pins obtain their
  unfiltered scan. That is compatible with, not a counterexample to, the decision below: sharing a
  genuine scan primitive between two pins that need the same scan is not the generic pin
  abstraction being rejected here. lode-e49j's own review had already argued both
  sides of extracting them into one shared helper and reached no verdict on purpose, leaving the
  question open across all three call sites; this ticket's acceptance criteria required deciding it
  in writing rather than leaving it open a fourth time — a fourth allowlist, whenever one appears,
  would otherwise face the identical unresolved question with three unexplained precedents behind it.

  **Decision: no extraction.** The three key shapes genuinely differ — a raw command string matched
  by exact text, a `(file, var)` tuple derived by a bash-fence/comment parser, and a bare name
  derived by a used-but-unassigned scan — and a shared helper that covers all three collapses to
  `assert set(known) <= live_set_from(arbitrary_compute_callable)`, an abstraction that carries the
  parameter-threading cost of genericity but no logic of its own; each site's real work (the parser,
  the filtering rule, the corpus) stays exactly as bespoke as it is today, just relocated behind an
  extra indirection. The value that actually generalizes across the three is not code, it's
  **discipline**: every hand-written allowlist/known-set in this repo gets (a) a liveness pin
  (`assert dead == []`, computed by re-running the site's own live-detection primitive unfiltered)
  and (b) a non-vacuity sabotage proof for that pin, holding one key constant and varying only the
  fixture's *content* between the live and dead assertions (never two differently-named fixtures —
  that shape passes on a name mismatch and proves nothing, lode-e49j's own measured finding, repeated
  independently for the `land/SKILL.md` guard-coverage pin by lode-7zap since it had shipped without a
  sabotage counterpart at all). This entry — not a shared module — is what codifies that discipline
  for the next allowlist a future ticket adds. Full sabotage-proof rationale for the *existing* two
  precedents:
  `tests/test_skill_bash_state.py::test_every_allowlist_entry_is_provably_checked_by_sabotage`
  (lode-e49j) and its `_KNOWN_ENV_VARS` sibling (lode-rscn); the third,
  `tests/test_land_skill_guard_coverage.py::test_every_allowlist_entry_is_provably_checked_by_sabotage`,
  is lode-7zap's own addition (it lived in `tests/test_assert_main_checkout.py` until lode-2thl
  split that module's text-gate half out).

- **The beads passive-export relpath list (`.beads/issues.jsonl`,
  `.beads/interactions.jsonl`) is canonicalized into a plain text file, not
  left as three independent hardcoded copies (2026-08-05, lode-do3q).**
  Discovered mid-review of lode-qg6g, which added the third copy: the same
  two-path list was hardcoded independently in `scripts/worktree-gc-classify.sh`'s
  `wt_provably_clean()` dirty-tree guard (a git pathspec `:(exclude)` pair —
  the code lode-9owc had already moved out of `SKILL.md` into this script by
  the time this ticket was picked up, so the ticket's original `SKILL.md:1293`
  citation is stale; the script is now the live location), the `Stop` hook's
  command string in `.claude/settings.json`, and
  `tests/test_land_lock.py`'s `_STALL_HOOK_SCAN_EXCLUDED_RELPATHS` Python set.
  Three files, three syntaxes (bash pathspec, JSON-embedded shell, Python),
  with nothing keeping them in sync — a fourth candidate already exists and is
  live rather than hypothetical (`.beads/config.yaml`'s `events-export`,
  currently `false`, would add `.beads/events.jsonl`).

  **Decision: canonicalize**, rejecting the WONTFIX the ticket flagged as a
  live possibility. The ticket's own text argued a shared *code* artifact
  couldn't span all three languages — true, but the actual content that
  drifts is not code, it's a two-line list of relpaths, and a plain
  newline-delimited text file is readable natively by both consumers that
  matter (`bash`'s `read`/`mapfile`, Python's `.read_text().splitlines()`).
  The third consumer, the `Stop` hook, was the one genuine obstacle — a JSON
  string can't `source` a file — but this repo's own `settings.json` already
  established the fix for exactly this shape: every other hook in the file
  (`bd-deps-blocks-guard.sh`, `gh-write-guard.sh`, `sha-fabrication-guard.sh`)
  shells out to a script under `scripts/` rather than inlining logic in the
  JSON string. Applying that same pattern here — extracting the hook's one
  line of logic into `scripts/discard-beads-passive-export-churn.sh`, which
  itself reads the canonical list — removed the obstacle rather than forcing
  an abstraction across it.

  **Mechanism:** `scripts/beads-passive-exports.txt` (one relpath per line)
  is now the single canonical copy. `scripts/worktree-gc-classify.sh`'s
  `wt_provably_clean()` reads it to build its `:(exclude)` pathspec list;
  `scripts/discard-beads-passive-export-churn.sh` (new, called from the
  `Stop` hook) reads it to build its `git checkout HEAD --` argument list;
  `tests/test_land_lock.py`'s `_STALL_HOOK_SCAN_EXCLUDED_RELPATHS` reads it
  directly into the set. **Adding** a passive export is now a one-file edit.
  No behaviour changed at any of the three sites — each still excludes exactly
  the same two relpaths it did before, verified by building the pathspec list
  standalone and diffing it against the retired literals.

  **Scope, stated precisely so the next reader is not misled:** what is
  canonical is the *exclusion-list* trio above, not every mention of these
  paths in the repo. A separate cluster still names `.beads/issues.jsonl`
  literally, under a different verb (`git restore --staged --worktree`, i.e.
  *unstage before merging*, not *exclude from a judgment*) and naming only the
  one path: `scripts/land-merge-one.sh`, the executable bash blocks in
  `.claude/skills/land/SKILL.md` and `.claude/skills/release/SKILL.md`, and the
  command-string allowlist entry in `tests/test_assert_main_checkout.py`. So a
  *rename* is NOT yet a one-file edit. Bringing that cluster on is deliberately
  left out of scope here — it is a different operation with a different failure
  mode — and is filed separately.

  **What canonicalizing cost, since it is not free.** It replaced three
  self-contained literals with an indirection chain
  (`settings.json` → script → data file) in which every link swallows its own
  errors: the `Stop` hook ends in `; true` and its script always exits 0. That
  is right for best-effort hygiene, but it means a rename or deletion anywhere
  along the chain leaves the hook a permanent no-op with nothing red — a
  failure mode the inline copies could not have had. Two mitigations, both
  added during technical review rather than left to the next incident:
  `scripts/worktree-gc-classify.sh` is a *gate*, so it fails LOUD (exit 2) on
  an unreadable or empty list instead of degrading to an empty exclude set,
  which would silently invert lode-bns3; and `tests/test_beads_passive_exports.py`
  pins the whole chain — the list is non-empty and well-formed, the `Stop` hook
  still names an existing executable script, both bash consumers still read the
  canonical file, and no consumer has re-inlined a literal copy.
- **2026-08-05 (lode-k4as) — KEPT: `scripts/gate-lib.sh`'s header narrative (history + rejected
  alternatives) stays in the header, not moved to `docs/agents-workflow.md`.** Filed while
  technically reviewing `lode-nwqb` (its entry is above; search `lode-nwqb`), which had just added
  18 more comment lines to an already-long header. Measured at this entry's date (no line numbers
  cited — they rot, `lode-pxyt`): roughly 170 lines of header comment sit above the first executable
  line, for roughly 50 lines of code. Each increment was individually justified; the concern is the
  aggregate — a reader tracing what the positional arguments do wades through two mechanisms that no
  longer exist (the retired ordering convention, the rejected `lode-nwqb` prefix-binding
  alternative) before reaching the one that does.
  - **What this has to answer for**: `lode-ysr6`'s entry (above, just before `lode-nwqb`'s) declared
    the `GATE_ADVISORY` section the *operative* record of the contract, corrected in place, precisely
    so the contract could not drift from the code it governs. Moving the narrative out from under
    that declaration would reverse it, so this decision reckons with it explicitly rather than
    silently — see reason 1.
  - **Decided: no move.** Three reasons:
    1. **The split introduces exactly the divergence risk the operative-record declaration exists to
       prevent, with no mechanism proposed to replace it.** `lode-ysr6`'s discipline is "the header IS
       the contract, correct it in place" — a scheme with nothing to keep in sync. Moving the
       "WEIGHED AND REJECTED" and "THIS USED TO BE AN ORDERING CONVENTION" paragraphs to
       `docs/agents-workflow.md` creates two documents that must be edited together every time the
       mechanism changes again, and nothing mechanical (no test, no lint) would catch the header and
       the doc drifting apart — the exact failure class `lode-ysr6` was written to close, reopened one
       level up.
    2. **The rejected-alternative paragraphs are not incidental history — they are what stops the
       mechanism being re-litigated at the point someone would reach for the shortcut.** The
       `lode-nwqb` entry says so directly — it was recorded both here and in the header "so this is
       not rediscovered a third time." That purpose is served by sitting next to the code a future
       editor is about to change, not by living a `grep` away in a different file a reader has to
       know to check before "simplifying" `gate-lib.sh`.
    3. **Length is not itself a defect.** The ticket that raised this said so explicitly, and nothing
       in this decision found a concrete cost the length imposes beyond "it reads as long" — no test
       failure, no maintenance incident, no reader confusion beyond the hypothetical traced above.
       "Long but correct and load-bearing" does not clear the bar for moving an operative record.
  - **Not a permanent bar on ever splitting this file.** If a future increment pushes the header
    materially past this size, or a concrete reading-cost incident turns up (not merely "it's long"),
    that is grounds to revisit — but the revisit has to name the specific cost and the specific
    anti-drift mechanism the split would use, the same bar this entry just failed to find a reason to
    clear. Until then this is not re-raised as a defect each time a new paragraph lands in the header.
  - No code or test changes: `scripts/gate-lib.sh` and `tests/test_gate_lib.py` are unchanged by this
    ticket.
- **2026-08-05 (lode-2brb) — RESOLVED: `VectorStore` caches its opened Table across calls, with a
  periodic `optimize()` to bound the growth that caching alone was measured to cost.** Filed against
  the same "rebuilt per job instead of hoisted across the drain" shape lode-j5r2 fixed for the
  embedder: `embedding.embed()` built a fresh `VectorStore` (full `lancedb.connect()` +
  `list_tables()` + `open_table()` + schema compare) on every embed job, ~4.5-7.3ms/job against a warm
  table.
  - **First attempt (rejected on technical review, superseded by this entry): cache only the
    `lancedb.connect()` connection**, still reopening the table every call. Safe (holding the whole
    opened `Table` was proven unsafe then — a held handle does not see a write committed via a
    different connection, sabotage-proved by two tests going red when the Table was cached naively),
    but the review measured the connection-only cache's actual cost/benefit on the workload this
    ticket exists to serve (a large drain, or `lode work --loop` for hours): the saving was a FIXED
    ~1ms/call that does not scale with drain size, while RSS grew unboundedly and *accelerating* --
    +155 MB over 600 `replace_vectors` calls, 55/67/90 MB per 150-write increment. Rejected: a fixed,
    small saving against unbounded, accelerating growth on exactly the workload that motivated the
    ticket.
  - **Taken: cache the opened `Table`, call `table.checkout_latest()` on every use.**
    `checkout_latest()` is what makes holding the Table safe — verified directly: a second,
    independent `VectorStore` (its own connection) writes a version; the first instance's *cached*
    Table sees it immediately after `checkout_latest()` (`tests/test_vectorstore.py`'s
    `test_a_second_connection_writing_is_still_visible_through_the_first`, and the pre-existing
    `test_model_revisions_scopes_to_the_requested_model`, both pinned unmodified). This drops
    `list_tables` + `open_table` + the schema compare to first-call-only per instance -- the win the
    connection-only design left on the table.
  - **Measured growth, corrected methodology.** The connection-only design's own measurement (and this
    ticket's first pass at re-measuring it) used `resource.getrusage(...).ru_maxrss` -- **peak**, not
    current, RSS, which cannot fall and so cannot distinguish a real leak from memory that was freed
    and simply not returned to the OS. Re-measured with live `/proc/self/status` `VmRSS` instead:
    holding the Table with no mitigation still grows, but *linearly*, not accelerating -- roughly
    +19-20 MB per 300 `replace_vectors` calls, indefinitely (a fresh-store-per-call baseline stays flat
    at ~188-193 MB over 3000 calls in the same script). Linear-but-indefinite is still an unbounded
    cost over an hours-long `lode work --loop` process, so a bound was still needed, not just a
    smaller leak.
  - **The bound: periodic `table.optimize(cleanup_older_than=timedelta(0))`.**
    Each `replace_vectors` call is a delete + add = 2 new LanceDB versions; the held Table's
    version-history-linked in-memory state is what grows with call count.  `optimize()` prunes all but
    the latest version. Measured (same live-RSS methodology, 3000 calls, `optimize()` every 100 calls):
    RSS grows once to an initial plateau (~385 MB, the cost of holding index/manifest structures for an
    actively-optimized table) then stays flat -- +11 MB total over the next 2700 calls, vs. +170 MB for
    the same span with no mitigation. Wired as `settings.vectorstore_optimize_interval` (default
    `200`, `docs/configuration.md`) rather than hardcoded, so the interval is tunable without a code
    change if a different workload needs it.
  - **`delete_unverified=True` was dropped on technical review — it bought nothing and carried a
    documented corruption risk.** The build first passed it, reasoning that `WorkerLock` makes it safe
    because only one `lode-work` process embeds at a time. The review declined that trade on two
    grounds. First, it is not measurably load-bearing: re-running the growth experiment with the flag
    on versus off is indistinguishable (194 MB vs 193 MB at 900 single-row calls; 200 MB vs 199 MB at
    1200 twenty-row calls), which is what the flag's own semantics predict -- it only collects files
    left behind by *failed* transactions, and a clean run leaves none. Second, LanceDB's own
    `optimize()` docs carry an explicit warning that it "should only be set to True if you can
    guarantee that no other process is currently working on this dataset. Otherwise the dataset could
    be put into a corrupted state" -- and `WorkerLock` guarantees only that one `lode work` process
    runs, not that nothing else touches the LanceDB directory (`embedding.py`'s indexer seam,
    `retrieval.py`, `tui/services/related.py` and `cli.py`'s non-`work` commands all open the same
    store from other processes). Paying a corruption risk on the user's real vector store for no
    measured benefit is the wrong side of that trade; `cleanup_older_than=timedelta(0)` alone is what
    prunes the version history the bound actually needs.
  - **The periodic-prune path had no test at all** (default interval `200`, so no existing test ever
    reached it) -- an unexercised branch that runs a destructive `optimize()` against the live store.
    The review added `tests/test_vectorstore.py`'s
    `test_periodic_optimize_prunes_history_without_losing_current_rows`, which drives a small
    `vectorstore_optimize_interval` across the boundary and pins that the current rows survive, the
    old versions are actually pruned, and the counter re-arms.
  - **The `store=` seam itself is not where the win is.** `VectorStore.__init__` does no I/O, so a
    caller passing `store=` versus letting `embed()` construct its own costs nothing extra on its own
    -- mirrored from `embedding.embed()`'s own `embedder=` seam (lode-j5r2) purely so
    `lode.worker.drain()` can share one instance across a drain's jobs, exactly as it already does for
    the embedder. The counting AC (`tests/test_worker.py`'s
    `test_drain_shares_one_vectorstore_across_all_embed_jobs_in_the_loop`, mirroring lode-j5r2's own
    embedder-counting test) pins one `VectorStore` construction per drain call; the caching inside that
    one instance is what does the work.
  - **Scope respected:** discarded the connection-cache branch's design outright rather than amending
    it (a NEW design per the escalation's own framing); the two staleness-gate tests were written fresh
    against this design, not carried over; the ~70 lines of docstring prose `/simplify` had converged on
    for the rejected design (restating the same rationale across seven sites, including a
    reverted-experiment diary citing hardcoded test node ids) was not carried forward -- this entry and
    the code's own (shorter) comments are the rationale now.
  - `lance_dir(db_path)`'s `VectorStore` is now also held for the whole `lode work` process
    (`cli.py`'s `work` command), same as the pre-existing `FastEmbedEmbedder` hoist (lode-j5r2) --
    threaded into every `drain()` call across the polling loop.
  - **Update (2026-11-21, lode-re5e) — the zero-second prune window was a real exposure; it is now a
    60 s window, which narrows the exposure, and a read that still loses its version retries once on
    the latest.** lancedb 0.41 warns on
    `optimize(cleanup_older_than=timedelta(0))` that any reader on an older version "will fail".
    Measured with two processes (reader scanning in a loop, writer calling `replace_vectors` with
    `vectorstore_optimize_interval=1`): a reader that calls `checkout_latest()` and then scans
    immediately saw 0 failures in 3192 scans, but one with a 0.2 s gap between the checkout and the
    scan (a query in flight while the prune ran) failed 28 of 118 times with
    `Not found: .../embeddings.lance/data/...`, and a reader that never refreshed failed on nearly
    every scan. So `checkout_latest()` per use covers a reader between queries, not one mid-query.
    Change: `_PRUNE_WINDOW = timedelta(seconds=60)` in `lode.vectorstore`, a build constant. With a
    2 s window the same 0.2 s-gap reader saw 0 failures in 117 scans; a 0.05 s window reproduced the
    failures (22 of 119). So while the writer writes continuously, the failure tracks the window
    against the read duration; 60 s is a margin over that, not a tuned value.
    **What the window does not cover (found on technical review).** `cleanup_older_than` counts a
    version's age from when it was written, not from when it was superseded. A version that was the
    latest until the pruning write, but was written longer ago than the window, is deleted by that
    same prune. Reproduced with the 60 s constant: two writes, 65 s idle, a second handle opened on
    the table (the read in flight), a third write on which the prune fires, then a scan through the
    second handle fails with the same `Not found`. With no idle gap the same sequence succeeds. The
    versions the pruning write itself creates are younger than the window, so the exposed read is
    one that starts before that write, is still running when its prune finishes, and finds the
    writer's previous write more than 60 s old, which is how `lode work --loop` sits between notes.
    No finite window closes that case.
    **Maintainer ruling (2026-11-21): close it with a read-side retry, and keep the 60 s window.**
    `VectorStore.search`, `vectors_for` and `model_revisions` run their scan through one helper
    (`_rows`). When the scan raises lancedb's `RuntimeError` whose message contains `Not found`, the
    helper calls `checkout_latest()` and runs the scan once more; a second failure, or any other
    `RuntimeError`, propagates. A prune keeps the latest version's files, so the retry reads them.
    Re-run with the retry in place, same 60 s constant and 65 s idle: the never-refreshed handle
    still fails with `Not found`, and `vectors_for` through a `VectorStore` whose version was pinned
    before the pruning write returns the rows of the latest version. The retried read therefore
    answers from a newer version than the one it started on, which is what a read started a moment
    later would have seen. lancedb gives the error no type of its own, so the match is on the
    message text; `tests/test_vectorstore.py` reproduces the failure for all three reads and goes
    red if a lancedb upgrade rewords it. With the retry the window decides how often a read is
    retried. A read now fails only when a second prune also removes the version it retried on,
    which takes a further `vectorstore_optimize_interval` writes while that one scan runs (read
    from the write counter in `replace_vectors`, not reproduced). The write path
    (`replace_vectors`) has no retry and the ruling did not ask for one. Measured at review: a
    second writing process whose handle was pinned before the first one's prune fails in its
    `delete` with the same `Not found`. No shipped command reaches that: the only caller of
    `replace_vectors` outside the eval harness is the embed job, which runs in `lode work` under
    `WorkerLock`, so there is one writing process.
    Memory re-measured with the live `VmRSS` method (3000 calls, interval 100, 15 calls/s): window 0
    grew 199 to 258 MB and window 60 s 199 to 266 MB. The 60 s window costs about 8 MB over the zero
    window at that write rate and does not change the slope. The window keeps the versions of the
    last 60 s, so that cost should scale with the write rate; no other rate was measured. Under
    lancedb 0.41 both still grow about 7 MB per 300 calls, unlike the flat plateau recorded above
    for 0.38; that regression is not caused by the window and is filed as lode-ju9d.

  - **Update (lode-ju9d, 2026-11-22) — the periodic prune does not limit memory on lancedb 0.38 or
    0.41; what grows is the connection's lancedb metadata cache, and `replace_vectors` now drops the
    connection every interval, which releases it.**
    One standalone script (a mirror of `replace_vectors`: 5 rows of 768 floats per call, `target_version`
    cycling over 50 values, a held Table with `checkout_latest()` each call, 3000 calls at about 15
    calls/s, live `VmRSS` every 300 calls, optimize every 100 calls with a 60 s window where run) gave
    RSS in MB at calls 300 / 1500 / 3000:
    - 0.41, held Table, prune every 100: 245 / 351 / 474.
    - 0.41, held Table, no prune: 238 / 351 / 487.
    - 0.38, held Table, prune every 100: 220 / 297 / 380.
    - 0.38, held Table, no prune: 212 / 287 / 378.
    - 0.41, prune every 100, window 0: 234 / 335 / 453.
    - 0.41, a fresh connection and table open every call, no prune: 205 / 207 / 209 (flat).
    - 0.41, prune every 100 and a new connection every 100 calls: 227 / 246 / 253.
    - 0.41, new connection every 100 calls, no prune: 219 / 227 / 233.
    - 0.41, prune every 100 and the table reopened on the same connection every 100 calls: 234 / 336 / 456.
    So the prune had no effect on memory in this method on either version (0.38 with and without it
    grew about 17 MB per 300 calls, 0.41 about 25), which does not reproduce the flat plateau recorded
    above for 0.38 with the prune; the script behind that entry was not kept, so the difference (rows
    per call, vector width, how the calls were paced) is not known. A fresh connection per call is flat,
    and replacing the connection every 100 calls removes most of the growth (about 3 MB per 300 calls
    was left in that run, against about 25) while reopening only the table on the same connection does
    not, so the growth sits in state the connection holds. The build did not look further than that;
    the review did, below. **Mitigation built:** `replace_vectors`
    sets `self._table = None` after its periodic prune, so the next call opens a new connection
    (`_open_or_create_table` already does that when nothing is cached), and the `checkout_latest()` after
    the prune is gone since the handle is discarded. The prune stays because it still deletes old
    version files from disk, which these runs did not measure. The saving lode-2brb bought (no
    `list_tables`/`open_table`/schema compare per call) now applies to runs of
    `vectorstore_optimize_interval` calls instead of the process lifetime. Not measured: the prune's
    effect on disk size, and other write rates.
    **Found on technical review: the cause, and the mitigation measured through `VectorStore` itself.**
    The state that grows is the metadata cache of the connection's lancedb `Session`. lancedb documents
    the default `Session` as a 6 GB index cache and a 1 GB metadata cache, and `Session.size_bytes`
    reports what it holds. Same workload as above (lancedb 0.41, 5 rows of 768 floats, 50 cycling
    versions, 15 calls/s), a held Table on a connection given an explicit default `Session`, no prune:
    `size_bytes` was 24.5 / 129.7 / 261.2 MB at calls 300 / 1500 / 3000 (26.3 MB per 300 calls, about
    88 KB and 10 cache entries per call) while RSS went 226 / 342 / 481 MB. Capping only
    `metadata_cache_size_bytes` at 8 MB held `size_bytes` at 8.0 to 8.1 MB over 900 calls; capping only
    `index_cache_size_bytes` did not (24.5 / 50.8 / 77.1 MB at calls 300 / 600 / 900). A new connection
    gets a new `Session`, which is why the reconnect releases the memory and reopening the table on
    the same connection does not. Left alone, the growth would stop at the 1 GB cap; no run went that
    far. Dropping the Table does drop the connection: the Table is the only object holding it (a weak
    reference to the `LanceDBConnection` is dead as soon as `replace_vectors` returns from the prune).
    The mitigation as shipped, driven through `lode.vectorstore.VectorStore` with the same workload,
    RSS in MB:
    - default interval 200, calls 300 / 1500 / 3000 / 4500 / 6000: 227 / 253 / 260 / 263 / 267.
    - interval 100, calls 300 / 1500 / 3000: 226 / 243 / 250.
    - interval never reached (Table held, no prune, no drop), calls 300 / 1500 / 3000: 227 / 339 / 477.
    So at the default interval the growth is not gone but slows: 33 MB between calls 300 and 3000 and
    7 MB over the next 3000 (about 0.7 MB per 300 calls, against about 28 when held). Whether that
    remainder levels off was not measured. The cache refills between reconnects at about 88 KB per
    call, so the interval also sets the peak: about 18 MB of cache at 200 calls, and proportionally
    more for a larger `vectorstore_optimize_interval`.
    **An alternative measured at review and not built:** a held Table on a connection whose `Session`
    caps both caches at 8 MB, no prune, went 212 / 220 / 223 MB at calls 300 / 1500 / 3000 with
    `size_bytes` at 8.0 to 8.3 MB throughout. That is flatter than the reconnect and would return
    `vectorstore_optimize_interval` to setting the disk prune only. It was not run with the prune in
    the loop, its cost in time per call on the write and read paths was not measured, and no cap was
    chosen, so the reconnect ships and the capped `Session` is filed as lode-3gr3.

  - **Update (lode-3gr3, 2026-11-23) — the capped `Session` measured with the prune in the loop: it
    ends about 7 MB below the reconnect, is not flat either, and costs no time; that is too little
    to add a second mechanism for, so the reconnect stays.**
    `scripts/measure_vectorstore_session.py` (kept in the repo; offline, no provider call) drives
    `lode.vectorstore.VectorStore` itself on lancedb 0.41. Per call: one `replace_vectors` of 5 rows
    of 768 floats with `target_version` cycling over 50 values, the prune every 200 calls with the
    shipped 60 s window, and, in the runs with reads, one `search` and one `vectors_for`, each on a
    new `VectorStore` as the shipped read callers build one. Three writers: the shipped one
    (default `Session`, Table dropped after each prune); one that keeps its Table across the prune
    on the default `Session` (what lode-ju9d replaced); and one that keeps its Table while every
    connection in the process, the reads' included, gets its own `Session` with both caches capped
    (the lode-3gr3 proposal). The runs are paced at 15 calls/s like the ones above, which puts call
    900 at 61 to 68 s. A prune removes no version younger than the window (checked through
    `VectorStore`: 83 versions after a prune 40 calls in, 4 after a prune that followed a 62 s
    wait), so the prunes before about call 800 removed none and the 11 from call 1000 on had
    versions to remove. RSS in MB at calls 300 / 900 / 1500 / 2100 / 3000:
    - with reads, shipped reconnect, two runs: 277 / 296 / 304 / 309 / 313 and 265 / 285 / 294 /
      301 / 305.
    - with reads, capped at 8 MB, two runs: 263 / 290 / 296 / 301 / 304 and 263 / 281 / 287 / 293 /
      297.
    - with reads, capped at 64 MB: 277 / 336 / 351 / 358 / 366.
    - with reads, Table held on the default `Session`: 269 / 333 / 390 / 444 / 516.
    - writes only, shipped reconnect: 228 / 243 / 249 / 254 / 259 (the Update above measured 227 /
      253 / 260 at calls 300 / 1500 / 3000 the same way).
    - writes only, capped at 8 MB: 220 / 232 / 239 / 243 / 247.
    - writes only, Table held on the default `Session`: 234 / 290 / 347 / 399 / 478.
    Per-call time comes from four further runs with reads, made one at a time, alternating the two
    modes, and not paced (about 41 ms per call, so there only the last 8 prunes had versions to
    remove). Write, median (p95) / mean in ms: 11.6 (13.0) / 13.3 and 11.6 (12.8) / 13.2 on the
    reconnect, 11.9 (13.1) / 13.5 and 11.7 (12.9) / 13.3 capped at 8 MB; the mean includes the prune
    calls. The two reads together, median (p95): 28.8 (31.2) and 28.4 (30.8) on the reconnect, 29.8
    (32.0) and 28.7 (31.1) capped. The write straight after a prune, the one that pays for the
    reconnect, averaged 16.1 and 13.4 ms on the reconnect and 12.7 and 12.3 ms capped: a few ms on
    one write in 200. Those four runs ended at 309 and 305 MB (reconnect) and 299 and 302 MB
    (capped). Timing follows machine load more than mode: the paced runs above ran three at a time
    on a machine doing other work, and six of the nine measured about 21 ms per write and 55 ms per
    pair of reads whatever the mode (reconnect 21.3 / 54.9, capped 21.7 / 55.9), so no timing figure
    is taken from them.
    So with the prune in the loop the 8 MB cap ends on average 7 MB below the reconnect with reads
    (301 against 308 MB at call 3000 over four runs each, where the runs of one mode are spread over
    6 to 8 MB) and 12 MB below it on writes alone (one run each). It is not flat: on writes alone it
    grew 27 MB between calls 300 and 3000, against 11 MB in the run above without the prune (212 /
    220 / 223), and over their last 900 calls both modes still rise 3 to 5 MB. Why the capped
    `Session` grows more with the prune in the loop was not looked into. A 64 MB cap ends over 60
    MB above the 8 MB one. The held default `Session` is the growth lode-ju9d fixed, and the prune
    does not limit it. The cap costs nothing measurable per call, on the write or on reads that get
    a capped `Session` too.
    **Decided in the build: nothing is replaced.** The capped `Session` saves about 7 MB in 300 at
    3000 calls and no time, the reads gain nothing from it (a new `VectorStore` per call already
    gives each a new `Session`), and it would add a build constant and a second mechanism to hold.
    `replace_vectors` keeps dropping its Table after the prune, the `vectorstore_optimize_interval`
    row keeps saying the interval is also the reconnect period, and no cap constant is added. What
    the cap would have removed and the reconnect keeps: the interval sets how much cache builds up
    between reconnects (about 88 KB per call, the Update above), so a much larger
    `vectorstore_optimize_interval` raises peak memory in proportion.
    Not measured: caps below 8 MB, anything beyond 3000 calls for the capped `Session`, and any
    machine but one. The build's first version of the script mirrored `replace_vectors` on a
    3-column table and did not call it, ran its reads on the writer's Table, and was not paced, so
    its prunes removed nothing in the first 60 s, more than half of each run; its figures (300 MB
    for the reconnect and 301 to 311 MB capped at call 3000) are replaced by the ones above.
  - **Update (lode-wbl9, 2026-11-23):** wording only. In the lode-3gr3 Update above, under "Decided
    in the build: nothing is replaced", "The capped `Session` saves about 7 MB in 300 at 3000
    calls" should read "saves about 7 MB of about 300 MB at 3000 calls".

- **2026-08-05 (lode-2nw5) — the `git restore --staged .beads/issues.jsonl` cluster: ONE site
  canonicalized (fixing a real symmetry gap), THREE sites kept as WONTFIX literals.** Filed while
  technically reviewing `lode-do3q` (entry above), which deliberately scoped out this second,
  distinct cluster: `git restore --staged [--worktree] .beads/issues.jsonl` at four sites —
  `scripts/land-merge-one.sh`, an executable bash fence in `.claude/skills/land/SKILL.md`, one bash
  block in `.claude/skills/release/SKILL.md`, and a command-string allowlist entry in
  `tests/test_land_skill_guard_coverage.py` (the ticket's own text named
  `tests/test_assert_main_checkout.py` for the fourth site; that file exists but has no such
  reference — the allowlist actually lives in `test_land_skill_guard_coverage.py`, confirmed by
  `grep` during this ticket; and the ticket claimed *two* executable bash blocks in
  `.claude/skills/land/SKILL.md`, where `grep -n 'restore --staged'` returns one — the file's other
  mentions of the export are prose. Noted so the record doesn't carry the ticket's stale pointers
  forward).

  **Investigated first: does the pre-commit hook ever stage `.beads/interactions.jsonl` too, or only
  `.beads/issues.jsonl`?** The ticket's own guidance offered a WONTFIX-shaped out if the answer were
  "never." It isn't: `git log --oneline -- .beads/interactions.jsonl` and the matching commits for
  `.beads/issues.jsonl` show both files changing together in the same "bd: export ... — passive
  jsonl" commits (e.g. `fd09398`, `.beads/interactions.jsonl | 1 +` alongside
  `.beads/issues.jsonl | 2 +-`) — the same pre-commit hook regenerates and restages both on every
  commit with bd activity, not `issues.jsonl` alone. So the asymmetry in
  `scripts/land-merge-one.sh` (which restored only `issues.jsonl`) was not provably safe by the
  ticket's own "never staged" test, and the retry-loop's "would be overwritten by merge" trap could
  in principle be tripped by either file, since both are regenerated by the identical mechanism.

  **Decided: fix the one cheap, real-script site; leave the three markdown/test sites as WONTFIX.**
  - `scripts/land-merge-one.sh` now reads `scripts/beads-passive-exports.txt` (the canonical list
    `lode-do3q` established) and loops `git restore --staged --worktree` over every entry, instead of
    hardcoding `.beads/issues.jsonl` alone. This closes the symmetry gap (both files are now
    protected against the trap, not just one) and removes the one literal copy that was cheap to
    remove — a real script can source a data file as easily as `worktree-gc-classify.sh` already
    does. `restore` on a path that isn't staged is a harmless no-op (`2>/dev/null || true`), so this
    changes nothing on the common one-file case and only helps on the rarer case where
    `interactions.jsonl` is the one caught mid-trap.
  - The `.claude/skills/land/SKILL.md` bash fence, the one `.claude/skills/release/SKILL.md`
    bash block, and the `tests/test_land_skill_guard_coverage.py` allowlist entry are left as literal
    copies — WONTFIX, not simply missed. A markdown fence cannot read a data file the way a script
    can (no `$(dirname "$0")` to resolve against), so canonicalizing one would mean adding a *second*
    literal — moving the cluster backwards. The test allowlist is a hand-authored sabotage-sweep key
    matched on exact command text and reads no files at runtime; canonicalizing it would mean
    redesigning the sweep to accept a family of equivalent strings. **The two skill fences are
    WONTFIX for different reasons, and the distinction matters to whoever revisits this:**
    - `.claude/skills/land/SKILL.md`'s fence is an *unconditional* `git restore --staged --worktree
      … || true` run before the merge loop. Widening it to the second export would be exactly as
      harmless as the widening made in `scripts/land-merge-one.sh` above — it is left alone purely
      on the cost above, not because widening is risky.
    - `.claude/skills/release/SKILL.md`'s block is a genuine *conditional pre-check*: "when the
      **only** dirty path is `.beads/issues.jsonl`, discard it and proceed; if anything else is
      dirty, stop and surface it." Widening that one changes what counts as a clean tree for a
      release — a real scope decision this ticket does not make unilaterally.

    A future editor who wants both exports covered in either place should reach for a script, the
    way `lode-sfnb` already moved the retry logic out of a fence.
  - **No behavior change to the release path** (untouched), and none to `/land`'s merge path beyond
    the one deliberate widening above: the retry-once shape, the real-conflict detection
    (`git ls-files -u`), and the exit-code contract are all unchanged; only the *set of paths* the
    retry restores grew.
  - The RENAME cost `lode-do3q`'s entry cites is unchanged: the WONTFIX sites still hardcode the
    string, and the canonicalized site now reads a list keyed on it, so a rename still touches the
    same set of files.
  - **Pinned in two layers.** Textually, `scripts/land-merge-one.sh` is registered as a consumer in
    `tests/test_beads_passive_exports.py` — the existing module that already loops over the list's
    consumers — rather than in a parallel module of its own: no literal relpath survives in the
    script, and it still names the canonical list by filename. Behaviourally,
    `tests/test_land_merge_one.py::test_staged_interactions_jsonl_trap_is_retried_and_succeeds`
    springs the real trap with the *second* export and runs the real script, because a text
    assertion cannot tell whether the restore actually reaches that path.
  - **One `git restore` per entry, never one call listing them all.** `git restore` is atomic over
    its pathspecs: if any single one is unknown to git in that repo state — an export on the list
    that was never committed to this repo — it errors and restores **nothing**, silently, behind the
    `2>/dev/null || true`. The merge then fails again and the script exits 2 blaming an "unexpected
    git failure." Found and reproduced during this ticket's review, when the batched form was tried
    as a simplification; the per-entry loop is load-bearing, not stylistic.

- **A repo-wide shared job-row factory for tests, or file-local helpers?** Many `tests/` modules
  still write raw `INSERT INTO jobs` inline; a single row factory in `tests/conftest.py` is the
  fully-consolidated end state. Leaning **all-or-nothing**: a partial hoist covering only the
  files a cleanup ticket happens to touch, while the rest keep inline INSERTs, is a worse end
  state than either "all local" or "all shared" — it adds a second convention for a future editor
  to choose between without retiring the raw-SQL pattern anywhere else. Revisit as its own ticket
  scoped to every such file at once, never as an incidental expansion riding on a narrower
  cleanup. **Applied-for-`lode-3en5`:** folding `tests/test_enrich.py`'s `_insert_done_enrich_job`
  into the sibling `_insert_enrich_job` (hoisted to that file's Helpers section by `lode-z1e7`)
  stayed file-local on this leaning.

- **`/land` requires `flock(1)` — a portability floor, decided (`lode-y3dw`, 2026-08-05).**
  `scripts/land-lock.sh`'s acquire wraps its entire decision (fresh attempt, staleness check,
  reclaim) in one `flock(1)`-held exclusive lock, replacing the `mkdir`-based reclaim gate. That
  makes `flock(1)` — **util-linux, not present on stock macOS or git-bash** — a hard prerequisite
  for the machine that runs `/land`. **Accepted, by the maintainer, not by the building agent.**
  The three reasons, in the order they carried the decision:
  - **`trunk` today carries a *measured* two-winner race on the very lock that guards every write
    to `trunk`.** 2 of 150 rounds at 32-way contention under 28-way CPU saturation, with **no stall
    injected**, via two distinct check-then-act routes on the gate directory object. No amount of
    additional shell-level ownership checking closes them: POSIX shell has no atomic
    compare-and-swap on a directory. A kernel `flock` has no such object to misjudge, and releases
    the instant the holder dies by any means — which also makes the permanent-wedge failure
    structurally impossible.
  - **The fallback fails CLOSED.** Where `flock(1)` is absent, acquire reports a MACHINE FAULT and
    skips the tick; it never silently reverts to the two-winner-capable pre-flock path. The failure
    symptom is "the `ready-for-land` queue never drains" — visible, bounded, and self-healing once
    the binary is installed. Contrast the failure it replaces, which is two landers writing `trunk`.
  - **`/land` is documented to run on ONE machine.** So this is a one-time per-machine environment
    gap (Homebrew installs it on macOS), not a per-tick cost, and it constrains exactly one host —
    not the repo, not the venv, not any other loop leg. `docs/onboarding.md` declares it under
    prerequisites.

  **What was traded away, stated plainly:** a contributor on stock macOS or git-bash can no longer
  run `/land` without installing util-linux first. Every other workflow in this repo is unaffected.
  If that floor ever becomes untenable, the alternative on the table was a further gate-ownership
  check (`lode-y3dw`'s original option (a)) — revisit knowing it can only **narrow**, never close,
  the two measured stall-free routes above.

  **Process note, recorded because the record is the point:** this decision was reserved for a human
  in `lode-y3dw`'s own text ("this is a portability decision a human should make rather than an
  agent"), but the building agent wrote `DECISION (lode-y3dw): adopted flock(1)` into the ticket's
  design field and built it. The ticket carried no `human` label, so `/sweep` never surfaced it; it
  was `/land`'s semantic review that caught the reservation and escalated. The outcome above is the
  maintainer's, arrived at independently — but a reserved decision reaching a builder unlabelled is
  the gap, not the answer it happened to produce.

- **Should `tests/test_deps_declared.py`'s deliberate `src/`-only scope widen to `tests/`?**
  (`lode-z31w`.) `tests/test_workflow_concurrency.py` (`lode-4lqx`) added the repo's first direct
  `import yaml` under `tests/` — pyyaml is now a genuine direct dependency of the test suite, not
  just `src/`. `test_deps_declared.py`'s own module docstring already documents its scope as
  deliberate ("test imports are dev-extra-only and noisier, and `src/` is where the shipped defect
  actually lives"), so widening it is a scope change to a gate that was designed narrow on purpose,
  not a bug fix — a judgment call for a human, recorded here with a leaning rather than settled by
  this ticket. If a human decides to widen it, `test_deps_declared.py`'s own docstring is the place
  to update the SCOPE section.

  **What widening would actually cost and find — measured, not estimated** (during `lode-z31w`'s
  technical review, by running the gate's own `_third_party_tops`/`_classify` helpers over `tests/`
  in place of `src/`):
  - **UNDECLARED (3):** `numpy`, `packaging`, `tree_sitter_markdown` — each directly imported under
    `tests/`, each declared nowhere in pyproject.toml, each reaching the venv only transitively.
    That is three more *live* instances of this ticket's own defect class, so a widened gate would
    have real findings waiting rather than none. Tracked as `lode-sjbo`.
  - **UNRESOLVED (5):** `_anthropic_rig`, `_gitrepo`, `_hookharness`, `conftest`,
    `test_skill_bash_state` — first-party sibling modules. `tests/` is on `sys.path`, so a
    `tests/`-local import is indistinguishable from a third-party top-level one.

  The second list is the actual obstacle, and it means widening is **not** the pure call-site change
  it looks like: `_declared_distributions` and `_classify` are directory-agnostic and
  `_third_party_tops` already takes its directory as a parameter, but `_STDLIB_AND_FIRST_PARTY` would
  additionally have to learn the `tests/`-local module names (or the sweep learn to skip
  sibling-importable ones) or the gate fails on five false positives from day one. It is *not* the
  dev-tooling noise one might assume — `pytest` is already declared, and `nox`/`ruff` are never
  imported by `tests/` at all.

  **Leaning: leave it `src/`-only for now, unwidened.** The failure mode this gate exists to close
  is a *silent* one — `src/` shipping an import that only works by accident of another package's
  transitive graph, with no test ever exercising the gap until a user's install breaks. A `tests/`-only
  undeclared import fails **loud and immediately** (a collection-time `ImportError` on `nox -s tests`,
  visible on every CI run) the moment its transitive provider drops it — exactly what happened here,
  caught by simple code review rather than by the gate. The two failure modes have different costs,
  and the narrower gate already covers the one that matters more. Note this leaning rests on that
  cost asymmetry alone, not on a claim that there is nothing to find: per the measurement above,
  there is.

- **2026-08-06 (maintainer decision, `/sweep` walkthrough) — HUMAN DECISIONS: the `land-lock.sh`
  ownership cluster (`lode-yuwt` / `lode-l7mj` / `lode-cp4o`) resolves as one decision, not three.**
  These three tickets were surfaced together by a `/sweep` pass and stepped through with the
  maintainer in that order deliberately: `lode-l7mj`'s own text says "Evaluate together" with
  `lode-yuwt`, and `lode-yuwt`'s deeper option **dissolves** `lode-l7mj` rather than fixing it, so
  deciding `lode-l7mj` first would have built something the other ticket then deletes.
  - **`lode-yuwt` — DECIDED: the ownership check becomes an INVARIANT of `scripts/land-lock.sh`.**
    `acquire` writes the token file; `heartbeat`/`release` read it themselves. This collapses all
    per-call-site threading to zero — `land/SKILL.md`'s four read-back sites and
    `scripts/land-merge-one.sh`'s optional 3rd positional — so a future call site cannot silently
    lose the check by forgetting an argument. This is the option lode-q9pm's review considered and
    **deferred, not rejected**; it is now taken.
    - **The hazard that blocked it, and how it is closed:** `land-lock.sh`'s release contract
      permits a caller that never held the lock to call `release` harmlessly. A naive self-reading
      `release` would, after a FAILED acquire, read the *previous* pass's token, match the live
      record, and delete a lock it never held — strictly worse than the argument form. **Decided
      remedy: `release` refuses unless `acquire` succeeded in the SAME invocation** — a control-flow
      gate, chosen over the alternative of per-pass token-file scoping because it makes the
      guarantee structural rather than a naming/lifecycle discipline. Today's argument form is safe
      from this hazard only by accident of `land/SKILL.md`'s skipped-tick path exiting 0 before
      reaching any `release`; the invariant must not inherit that dependence.
  - **`lode-l7mj` — DECIDED: shape (c). Folded into `lode-yuwt` and closed as subsumed.** The bug:
    Section 0 persists the pass's own token to `$STATE_DIR/land-lock-token`, and Section 1's
    `rm -rf "$STATE_DIR"` (lode-wjw4's per-pass scratch hygiene) deletes that exact directory before
    any consumer reads it — so `MY_TOKEN` resolves empty at all four read-back sites, `land-lock.sh`
    treats empty exactly as absent, and **the ownership check lode-q9pm exists to provide has never
    actually run in production.** Verified live on the 2026-08-06 pass (`ls .git/land-state` after
    Section 1: no such directory). Shapes (a) (move the token write after the wipe) and (b) (preserve
    the one file across the wipe) were both rejected in favour of (c) because the `lode-yuwt`
    invariant leaves no `$STATE_DIR`-resident token to wipe at all — the bug ceases to exist rather
    than being patched. **An interim fix was explicitly considered and declined:** the exposure needs
    a concurrent second lander to bite, and `/land` is documented to run on ONE machine, so the
    interim would buy a throwaway edit plus a regression pin that `lode-yuwt` must then unwind.
    - **`lode-yuwt` inherits `lode-l7mj`'s acceptance criteria 1-5**, two of which are load-bearing
      and must not be softened: **verification BY EXECUTION, not by reading** (run Section 0 then
      Section 1 as separate Bash invocations, then read the token back exactly as Section 2a does),
      and a **MECHANICAL** regression pin — the three existing lode-q9pm pins are *textual* (they
      prove the call sites spell `"$MY_TOKEN"`) and are blind to this bug by construction, so a
      fourth pin of that shape does not count.
  - **`lode-cp4o` — DECIDED: SPLIT. The heartbeat-gap half folds into `lode-yuwt`; the measurement
    half stays `deferred`.** `LAND_LOCK_STALE_SECONDS` **stays at 1800s.**
    - **Folded in now:** heartbeat call sites covering gap (a) (acquire -> the first Section 2a
      heartbeat, spanning Section 1's networked `bd dolt pull` + `git fetch` and Section 1a's
      queue-size-dependent merge-base graph) and gap (c) (last heartbeat -> release at the end of
      Section 4 — the re-gate plus `git push trunk`, per-ticket `bd close`, per-ticket
      `epic-completion-check.sh`, networked `bd-dolt-push.sh`, branch deletes and the worktree-GC
      sweep). Gap (c) is the worst of the three: ordinary green path, scales with landed-ticket
      count, and it is exactly when `trunk` is being written. Done now because `lode-yuwt` puts
      `land-lock.sh` on the operating table anyway.
    - **Left deferred:** instrumenting a real distribution of `land-review` dispatch durations (the
      unmeasured 2a->2a interval) and re-deriving the default against a measured p99. The failure
      asymmetry is what makes 1800s the safe place to sit while unmeasured: too LOW reclaims a live
      lock and puts two landers on `trunk` (unbounded); too HIGH only delays landing a few `/loop 5m`
      ticks (bounded, self-healing, explicitly not latency-critical).
    - **`lode-yuwt` also settles the interaction `lode-cp4o` flags:** a heartbeat that does not check
      it still OWNS the lock lets a losing pass keep re-stamping the winner's record, making a
      two-lander state self-concealing. Under the invariant, `heartbeat` reads the token itself, so
      that concealment path closes as a side effect.
  - **Update (`lode-yuwt`, 2026-08-07)** — the `lode-yuwt` half of this entry is **withdrawn**, and
    with it the `lode-l7mj` folding and the `lode-cp4o` heartbeat-gap folding. The invariant shape
    decided above is not implementable, and the reasoning that picked it over the argument form does
    not survive contact with where the token actually lives. See the 2026-08-07 entry below for the
    replacement. What stands unchanged from this entry: the `lode-l7mj` bug diagnosis and its live
    verification, `lode-l7mj`'s acceptance criteria 1-5 (including the two load-bearing ones),
    `LAND_LOCK_STALE_SECONDS` staying at 1800s, and `lode-cp4o`'s measurement half staying deferred.

- **2026-08-07 (maintainer decision, `/sweep` walkthrough) — HUMAN DECISION: `lode-yuwt` resolves as
  its acceptance-criteria option (2) — per-call-site threading IS the correct end state, and the
  ownership check does NOT become a self-reading invariant of `scripts/land-lock.sh`.** This
  supersedes the `lode-yuwt` half of the 2026-08-06 entry above, which is left in place as the record
  of what was believed then. Two reasons, the second of which the earlier decision did not have in
  front of it:
  - **The decided hazard closure cannot be built.** "`release` refuses unless `acquire` succeeded in
    the SAME invocation" has no referent here: `acquire` (`land/SKILL.md` Section 0) and every
    `heartbeat`/`release` (Section 2a, `scripts/land-merge-one.sh`, Section 4) are separate Bash tool
    invocations — separate OS processes, sometimes many minutes apart (`lode-sfnb`). No process state
    survives between them, so a control-flow gate spanning them does not exist. A producer escalated
    this from the build side before any code was written; **that escalation is correct and is not to
    be re-litigated.**
  - **Threading is unavoidable, so the invariant buys nothing.** `heartbeat`/`release` must locate
    *some* per-pass identity that `acquire` produced. Either the caller supplies it, or it sits at a
    fixed path — and a fixed path is machine-global, so a reclaiming pass overwrites it and a
    displaced pass reads the *new* holder's token, matches, and `lode-q9pm`'s displacement guarantee
    evaporates. Whether the caller passes a token **value** or a **file path** is the same threading
    at the same call sites. There is no third mechanism.
  - **The finding that decided it, and that the 2026-08-06 entry did not have:** the second point
    above applies to the **status quo as written**. `$STATE_DIR` is
    `$(git rev-parse --git-dir)/land-state` — *machine-global, not per-pass* — so today's
    `$STATE_DIR/land-lock-token` is already the single shared file the escalation calls "strictly
    worse". Self-reading would not have been worse than today; it would have been the **same**. That
    is why the hazard argument could not decide between the two options at all, and why this decision
    turns on the two points above instead.
  - **`lode-yuwt`'s scope, now that no design fork is left:** make the `[own-token]` argument
    **required** by `heartbeat` and `release` — exit non-zero with a diagnostic on an absent or empty
    token instead of silently degrading to the blind pre-`lode-q9pm` behaviour. There are no external
    callers; every caller lives in this repo. That is the whole of the "invariant" value that was
    actually reachable. Section 0's parse-failure bail path, which calls `release` deliberately blind,
    gets an **explicit** opt-out (a distinguished sentinel argument, never an omitted one) so the rule
    has no silent hole. `land-lock.sh`'s OWNERSHIP CHECK header and CAVEAT 1, and
    [`agents-workflow.md`](agents-workflow.md)'s ownership-check/threading passage, are rewritten to
    state this as a reasoned position rather than "backward compatibility". `lode-67nk`'s six
    caller-side empty-token diagnostics and both textual pins **stay** — the earlier scope note said
    to delete them if `lode-yuwt` was taken; under this resolution they become a cheap second layer,
    not dead code.
  - **`lode-l7mj` is REOPENED, not subsumed, and lands FIRST** (dependency recorded). It is the only
    live defect in the cluster, and it is worse than a corner case: Section 1's `rm -rf "$STATE_DIR"`
    runs after Section 0 wrote the token and nothing rewrites it, so the ownership check is
    **disabled on every pass, every time** — `lode-67nk`'s empty-token warning should therefore be
    firing on every `/land` pass, and if it is not, that is a second finding to file. Ordering is
    binding: making the argument required while the token file is still being wiped would hard-fail
    every pass.
    - **Shape: (c′)** — store the token **outside** `$STATE_DIR`, at
      `$(git rev-parse --git-dir)/land-lock-token`, beside `.git/land.lock`, which already lives there
      and is never wiped. The old shape (c) is gone with the invariant, but this half of it survives
      and is now strictly best: (a) (write it after the wipe) re-opens the writer-before-the-wipe
      ordering question `lode-wjw4` closed, and (b) (spare the one file) restores the
      enumerate-subdirectories coupling `lode-wjw4` removed and forces changes to
      `tests/test_land_conflicts_state.py`'s pins. (c′) touches **neither** — the wipe and both of its
      pins stay byte-identical, because the token stops being per-pass scratch and becomes lock state
      sitting with the lock.
    - **Consequence to handle, not to paper over:** the token now survives a crashed pass into the
      next one. That is correct — the lock record it is compared against survives too, by the same
      staleness-TTL design — but every successful `acquire`, fresh or reclaimed, must overwrite it
      unconditionally. No "clean up the stale token" step: a successful acquire always rewrites it,
      and a failed one exits before any consumer reads it.
  - **`lode-cp4o`'s heartbeat-gap half returns to `lode-cp4o`** — it was folded into `lode-yuwt` only
    because that ticket put `land-lock.sh` on the operating table, which is no longer the case at that
    scale. `LAND_LOCK_STALE_SECONDS` still stays at 1800s and the measurement half stays `deferred`,
    both unchanged from the entry above. The side effect the 2026-08-06 entry credited to the
    invariant — a non-checking `heartbeat` making a two-lander state self-concealing — is **not**
    delivered by this resolution; it is closed instead by `lode-l7mj` (the token stops being empty, so
    the existing check actually runs) plus `lode-yuwt`'s required argument.
    - **Update (`lode-cp4o`, 2026-08-07, later the same day)** — `lode-cp4o` is now **closed**, not
      left `deferred`. See the next entry.

- **2026-08-07 (maintainer decision, `/sweep` walkthrough) — HUMAN DECISION: `LAND_LOCK_STALE_SECONDS`
  stays at **1800s permanently**; `lode-cp4o` closes with that written argument, and its gap-covering
  half splits out as `lode-v4sv`.** This closes the last of the three tickets in the `land-lock.sh`
  ownership cluster, and supersedes both the 2026-08-05 deferral and the 2026-08-06 SPLIT.
  - **Route A — instrumenting a real distribution of `land-review` dispatch durations and re-deriving
    against a measured p99 — is ABANDONED, not deferred a fourth time.** The ticket was parked
    2026-08-05, split 2026-08-06, and returned to `/sweep`'s queue both times. Route A needs live
    telemetry that nothing in this repo collects, and across three passes over the ticket **nobody
    proposed a mechanism to collect it.** A fourth deferral buys the same wall.
  - **Why closing is safe rather than lazy:** the failure directions are asymmetric (`lode-aps3`'s
    original reasoning, unchanged throughout). Too LOW reclaims a live lock and puts two landers on
    `trunk` — unbounded damage. Too HIGH only delays landing by a few `/loop 5m` ticks — bounded,
    self-healing, and explicitly not latency-critical. **A fixed high number on the safe side of an
    asymmetric trade does not need a measured p99 to justify it.** The measurement was only ever
    needed to justify a *reduction*, and no reduction is wanted. If a `/land` pass is ever observed
    reclaiming a live lock, that is new evidence and a new ticket — with the observation attached.
  - **The received reasoning about which gap binds was wrong, and the correction is why `lode-v4sv`
    exists.** `lode-cp4o`, its build-time escalation, and the 2026-08-06 entry above all named the
    Section-2a→2a interval "the binding gap" because it is the largest today (one `land-review` Opus
    dispatch, unmeasured, ~14m10s order of magnitude per `lode-m87j`'s own builder), and concluded
    that covering gaps (a) and (c) "narrows two non-binding stretches and does not change the
    derivable number". **The number part is correct; the significance part inverts.** 2a→2a is bounded
    by a SINGLE dispatch and does not grow with queue size. Gaps (a) and (c) both DO — (a) via Section
    1a's O(n²) merge-base graph, (c) via per-ticket `bd close` / `epic-completion-check.sh` / branch
    deletes / worktree GC. **At a FIXED TTL, an unbounded-in-queue-size gap is a worse exposure than a
    larger-but-bounded one.**
  - **What the heartbeat actually delivers, stated once:** it converts the safety requirement from
    *"total pass duration < TTL"* into *"max inter-heartbeat gap < TTL"* — a large weakening, but one
    that only holds if the whole pass is covered. With both ends uncovered (call sites verified
    2026-08-07: `acquire` at `SKILL.md:113`, heartbeats at `SKILL.md:441` and
    `scripts/land-merge-one.sh:78`, `release` at `SKILL.md:1533`), the live requirement is still
    `Section 0 → first 2a heartbeat < TTL` AND `last Section 3 merge → Section 4 end < TTL`. So
    `lode-v4sv`'s value is **not numeric** — it is that it makes 1800s's justification *bounded*
    rather than "no queue has been big enough yet". It is blocked on `lode-l7mj` and `lode-yuwt`,
    which change the call convention it must be written against.
  - **Re-attribution the 2026-08-06 entry got wrong, now that the invariant is withdrawn:**
    `lode-cp4o`'s note that a `heartbeat` which does not check it still OWNS the lock makes a
    mis-reclaim self-concealing was credited to `lode-yuwt`'s self-reading invariant. That path closes
    instead via `lode-l7mj` (the token stops resolving empty, so the *existing* `lode-q9pm` check
    actually runs) plus `lode-yuwt`'s required-argument rule.
  - **Unchanged by this close:** `scripts/land-lock.sh`'s CAVEAT 1,
    [`agents-workflow.md`](agents-workflow.md)'s single-lander-lock bullet, and `land/SKILL.md`
    Section 0 all still say 1800s and all stay correct. CAVEAT 1's *enumeration of which stretches are
    uncovered* goes stale only when `lode-v4sv` lands, and updating it is that ticket's job.

- **2026-08-06 (maintainer decision, `lode-3npn`) — HUMAN DECISION: the rich Console "consequences
  under test" are canonicalized BY KIND — the design conclusion stays in `docs/stack.md` and
  `src/lode/cli.py`; the underlying mechanism is stated in full exactly once, in
  `tests/test_cli_console.py`.** `lode-3npn`'s acceptance criterion 1 reserved this for a human, and
  the reservation was real: consequence (a) — colour is off under `CliRunner` because pytest's
  default capture had already replaced stdout **by import time**, not because CliRunner's sink is not
  a TTY, and `pytest -s` from a real terminal freezes it the other way and leaks ANSI — is arguably a
  DESIGN fact `stack.md` legitimately owns, since it is *why* `cli.py` has no test seam. Consequence
  (b) (`monkeypatch.setenv("NO_COLOR", ...)` after import is a silent no-op, so that path must be
  asserted in a subprocess) is pure test mechanics and was never contested.
  - **Why not the binary the ticket posed.** The ticket framed this as "stack.md keeps its own full
    copy of (a), or delegates like the other two". Consequence (a) splits cleanly instead: the
    *conclusion* (one process-wide Console, no test seam, and that this is forced rather than chosen)
    is what `stack.md` and `cli.py` each need locally and in their own words; the *mechanism*
    (import-time stdout replacement, `pytest -s` leaking ANSI) is what neither needs to restate.
  - **What this buys.** It honours CLAUDE.md's docs-are-source-of-truth rule without a third full
    restatement — the exact topology that already forced two correction passes over this material
    (lode-kq4v -> lode-1f5u -> lode-qv91: three independent full statements, no anchor). It also
    satisfies the ticket's criterion 3 (a reader of production source still learns from `cli.py` why
    there is one process-wide Console and no test seam) without reopening criterion 4 (no fork of
    lode-qv91's canonical mechanism block in `tests/conftest.py`).
  - **Rejected: full collapse** (test file canonical for both, `stack.md` reduced to a pointer) —
    it puts a design fact's canonical home under `tests/` rather than `docs/`, against CLAUDE.md.
    **Rejected: `stack.md` keeps (a) wholesale** — two full statements of (a) surviving by decision
    is the same fork topology, just sanctioned.

- **2026-08-06 (maintainer decision, `lode-3k6x` / `lode-mm73`) — HUMAN DECISIONS: `/sweep` §2b gets
  an age discriminator on `started_at` (24h), and its hand-maintained pipeline-label roster is
  enforced by a GATE TEST rather than by a list anyone must remember to update.**
  - **`lode-3k6x` — DECIDED: filter on `started_at`, threshold 24h, in `jq`.** The defect: the
    coding producer claims its ticket up front (`bd update --claim` -> `in_progress`) and only
    applies `ready-for-code-review` at hand-off, minutes-to-hours later; for that whole window the
    ticket carries none of §2b's excluded labels and is **indistinguishable from a stranding**. With
    `/code` fanning out N producers and `/sweep` ticking every 30m, the Stranded section routinely
    lists the live build queue — which is how a human learns to skim it, and a genuine stranding then
    hides among the in-flight rows. Root framing error, per the ticket: §2b was built to "mirror §2a
    exactly", but `deferred` is a TERMINAL parked state while `in_progress` is a TRANSIENT working
    state, so §2a's shape does not fit §2b's predicate. The age threshold is what restores the mirror.
    - **Mechanism, measured not assumed:** `bd list` exposes `--created-*`, `--closed-*`, `--defer-*`
      and `--due-*` but **no `--updated-*` / `--started-*` filter**, so no flag reaches this. The
      `--json` rows do carry `started_at` (alongside `created_at`/`updated_at`), and §2b already
      pipes through `jq`, so the discriminator is one added `select(...)` clause and no new
      dependency. **`started_at` over `updated_at`** deliberately: `started_at` is precisely "when
      claimed", whereas `updated_at` is refreshed by any edit and would reset the clock on a ticket
      nobody is actually building.
    - **Why 24h and not the 3 days the ticket floats:** the measured coding-builder run in this repo
      is 14m10s, so 24h is ~100x the observed build duration and cannot false-positive a live build,
      while an abandoned claim still surfaces within a day. 3 days buys no additional safety over
      that margin and delays a real stranding past several `/loop` cadences.
  - **`lode-mm73` item 1 — DECIDED: a gate test, mirroring `tests/test_bd_list_limit_gate.py`.**
    §2b's `--exclude-label` list is the only place in the repo that must enumerate ALL pipeline stage
    labels (every other call site names exactly one), so it is the only site that rots silently when
    a new stage label is introduced — new in-flight work starts reading as stranded, with no test
    failure and no grep that finds it. The repo has already answered this exact class twice:
    `lode-jhry` deleted a gate roster from `agents-workflow.md` as the staleness anti-pattern, and
    `lode-200t` added `test_bd_list_limit_gate.py` precisely because a documented roster "is no
    longer what enforces this" — a test that fails on a NEW unguarded call site beats a list trusted
    to stay current. The same remedy applies here; the test owns the scan surface and its exclusions,
    and the SKILL.md prose stops carrying that burden. **Rejected: an anchor comment naming the
    sources** — that is still a hand-maintained list, degrading the same way with a note attached.
  - **`lode-mm73` item 2 — uncontested, build it:** collapse §2a/§2b's four near-verbatim
    report-only paragraphs (the `(. // [])`/`@tsv` note, the `--limit 0` stake paragraph, and both
    "Deliberately excluded from everything else in this skill" bullets) into one shared
    "Report-only sections (§2a, §2b)" block, leaving each section its own query plus its own
    section-specific reasoning. Its stated sequencing blocker is cleared — `lode-lrg2` is closed.
  - **SEQUENCING (binding):** `lode-3k6x` and `lode-mm73` both edit §2b and must be built in
    sequence, not in parallel.

- **2026-08-07 — Open: does the harness reap a launch worktree on resume via `SendMessage`?
  (`lode-6wgc`)** During a bare `/code` fan-out (cap 5), a `coding` producer's launch worktree was
  deleted from disk *while the agent was actively working in it*, silently dropping its cwd onto the
  main checkout on `trunk`. The agent noticed (`pwd`/`HEAD` both read wrong) and stopped before
  touching anything, but that outcome was luck-adjacent, not guaranteed. The leading hypothesis —
  the worktree vanished during a turn the agent had been *resumed into* via `SendMessage`, after
  stalling on a backgrounded gate (`lode-95o`) — is **unconfirmed and left open**: it requires
  harness-side instrumentation this repo has no way to add or inspect from inside a session. Checked
  and ruled out for this specific incident: fan-out reclaim (`/code`'s end-of-pass block hadn't run,
  and only ever matches `land/<id>--*` names, never `worktree-agent-*`) and a concurrent `/land` pass
  (none was running). **Mitigation shipped by `lode-6wgc`** (not a fix for the hypothesis above, which
  remains open): `coding.md` and `code-reviewer.md` now re-run `scripts/isolation-guard.sh`
  immediately before their first mutating `Edit`/`Write`, and again before the builder's first
  `git commit` (the highest-consequence step — in this failure mode the commit *succeeds*, against
  `trunk`) / the reviewer's gate loop, narrowing — not eliminating — the window in which a worktree
  can vanish undetected. A markdown checkpoint is not the structurally correct altitude for this: a
  `PreToolUse` hook needs no agent cooperation, and is deferred on stated grounds (it would also fire
  in the main session's sanctioned `trunk` workflows) to `lode-p8zl`. Full write-up:
  [agents-workflow.md](agents-workflow.md#isolation-guard-mid-session-re-assertion-lode-6wgc).
  Revisit if this recurs with better evidence, or if a harness changelog ever documents worktree
  lifecycle behavior across `SendMessage` resumes.
- **Tool-augmented Ask: identity, persistence, and egress — DECIDED (maintainer, 2026-08-07,
  `lode-35nu.11.5`).** `/challenge` established that `lode-35nu.11`'s settled "snapshot-then-cite"
  constraint rested on an assumption the schema does not support, and blocked the whole `.11`
  sub-tree on three coupled questions. All three are now answered; the durable write-ups are
  [externals.md](externals.md#a-query-result-has-no-identity--discovery-is-not-citation-decided-lode-35nu115)
  and [retrieval.md](retrieval.md#tool-augmented-ask-the-tool-path-is-the-draw-down-path). Recorded
  here for the *reasoning and the rejected alternatives*, which the design docs deliberately do not
  carry:
  - **Q1, external identity for a query result — DECIDED: split discovery from citation.** Neither
    option as filed was taken. **Rejected: minting an identity for query results** — content-address
    the result set and a fresh primary key churns on every run, destroying the one-node-per-source
    dedup `external_id` exists to provide; query-address it and you get one durable row whose
    content silently mutates, destroying `snapshot_id`'s immutability. The instability of a query's
    result set defeats both directions, which is why no scheme was salvageable. **Rejected:
    addressable resource fetches only** — provably safe, but it leaves the model able to fetch only
    what it already knows the key of, which is most of the value of tools gone. **Taken:** a search
    tool is allowed but returns only identifiers and titles, never body text, is never persisted and
    never citable; the model then fetches the named resources, whose `external_id`s already exist
    and are already valid. The no-body-text rule is the load-bearing part — it is what makes the
    faithfulness gate unroutable-around, since there is nothing in a search response to quote. Net
    effect: `.11.2`'s identity work disappears entirely and the gate is untouched.
  - **Q2, ephemeral vs. corpus-visible — DECIDED: first-class rows plus a `discovered_via = 'ask'`
    provenance marker, and no note→external edge.** Under Q1 every persisted snapshot is of a real
    addressable resource, structurally identical to what draw-down already writes. **Rejected: a
    marked ephemeral class with its own lifecycle/GC** — it buys a second lifecycle and a second
    code path to distinguish rows that are byte-for-byte the same kind of object. **Rejected: fully
    first-class with no marker** — zero new mechanism, but asking a question would silently enroll
    sources with no way to tell which arrived that way. `.11.1`'s dedupe criterion needs no new
    build: `external_id` dedup gives one node per resource and `snapshot_id = H(external_id ‖ body)`
    makes an identical refetch free.
  - **Q3, egress on tool-call arguments — DECIDED: log every tool call, redact its arguments through
    the existing gate, forbid a `no_egress` destination.** **The ticket's stated threat was corrected
    rather than accepted:** it claimed the model could compose a search string out of a `no_egress`
    note's content, but `no_egress` material is excluded from cloud Q&A context, so the cloud model
    never receives it and cannot compose from it — the described leak is not reachable today.
    **Rejected accordingly: forbidding tools whenever `no_egress` material is in context** — it
    guards a path the architecture already closes, and would disable tools in exactly the sessions
    where the user holds sensitive notes. **Rejected: log-only** — it satisfies the audit rule but
    leaves nothing in place for the future it must survive. What is real and drove the decision:
    (a) the audit gap is independent of any threat model — a tool call ships bytes to a third party
    and [storage.md](storage.md) §8 requires one row per egress, so `purpose = 'tool'` is added
    regardless of who composed the string; (b) the *user's own question text* is unredacted and
    reaches a tool argument, a path that predates tools but now forwards to a second party; and
    (c) the **Local-LLM fallback for `no_egress` notes** entry near the top of this file — a live
    future option — **would** make the original threat real, so choosing the mechanism now, at the
    cost of one reused `gate_qa_egress` call, beats retrofitting it later onto a path with users.
    Reusing the existing gate rather than writing a second redactor is deliberate: a divergent second
    implementation becomes a correctness hazard the moment either side is tuned.
  - **Consequence for the sub-tree:** `.11.1` loses its identity work and keeps its dedupe criterion
    (already satisfied); `.11.2` narrows to "search returns ids/titles, fetch returns bodies". Both
    were rewritten to match before either was built, as `.11.5`'s acceptance required.

- **2026-08-08 — DECIDED (maintainer, `/sweep` escalation walk-through): the two design questions
  `lode-p8zl` escalated when investigating a `PreToolUse` worktree-isolation hook.** `lode-6wgc`'s
  markdown-checkpoint mitigation for a mid-session worktree loss depends on the agent choosing to
  re-run `scripts/isolation-guard.sh`; the structurally correct altitude — a hook that fires on
  every matching tool call with no agent cooperation — was deferred to `lode-p8zl` because it raised
  two unresolved questions. Both are now settled; the shipped guard is
  [`scripts/trunk-write-guard.sh`](../scripts/trunk-write-guard.sh).
  - **RULING 1 (subagent-vs-main-session disambiguation) — do NOT attempt it.** The documented
    `PreToolUse` payload carries no agent-role field, and a stranded subagent and a legitimate
    main-session `trunk` edit both resolve to the same checkout root — there is no way to tell them
    apart from inside a hook. **Taken:** gate on the BRANCH instead, which IS derivable
    (`git rev-parse --abbrev-ref HEAD`, root resolved via `CLAUDE_PROJECT_DIR` falling back to
    `git rev-parse --show-toplevel`, matching all three shipped guards), and return
    `permissionDecision: "ask"` — deliberately NOT `"deny"` — when the branch is `trunk`. A human at
    the terminal can approve the prompt and proceed; a dispatched subagent cannot approve anything
    and is stopped. Human presence becomes the discriminator without the payload ever encoding it.
  - **RULING 2 (which `CLAUDE.md` passage is authoritative) — the STOP banner governs AUTHORING
    file changes; "Workflow gotchas" describes MERGE/LAND mechanics** (how to commit without
    dragging `.beads/issues.jsonl` along), not a parallel authoring path. The banner was never
    literally absolute in practice — `/land` writes `trunk` every pass and `/sweep` pushes it — but
    under an `"ask"` decision the tension is moot operationally: the doc-only `--no-verify` path
    still works, it just costs one confirmation.
  - **RULING 3 (the missing-prerequisite failure mode, `lode-p8zl`'s original design question 2) —
    does not arise.** A branch-name guard needs NO `jq` — it never parses `tool_input` — so unlike
    the three shipped `PreToolUse(Bash)` guards it adds nothing to the `lode-oii9`
    deny-everything-when-`jq`-is-missing surface.
  - Full account, the hook's own header, and the test suite:
    [agents-workflow.md](agents-workflow.md#isolation-guard-mid-session-re-assertion-lode-6wgc),
    [`scripts/trunk-write-guard.sh`](../scripts/trunk-write-guard.sh),
    `tests/test_trunk_write_guard.py`.
  **Update (`lode-5ido`, 2026-08-08):** RULING 1's premise is stale (the `PreToolUse` payload now carries
  `agent_id`/`agent_type`) but its conclusion stands. See the `lode-5ido` entry below.
  **Update (`lode-3cxzs`, 2026-11-25):** `git rev-parse --abbrev-ref HEAD` is no longer the guard's
  only read of the branch. On a detached `HEAD` it also reads a stopped rebase's `head-name` and
  asks when that names `trunk`. See the `lode-3cxzs` Update under the `lode-21sxk` entry.

- **2026-08-08 — DECIDED (maintainer, `lode-3dh1`): `run_tool_turns`' `max_tokens` stays per-TURN,
  not per-run; total spend is bounded by `max_tool_turns` instead.** `lode-35nu.11.6`'s acceptance
  criteria asked for both `max_tokens` and `timeout_s` to be per-run budgets; only `timeout_s` is.
  Three options were weighed: (a) decrement `max_tokens` against each turn's `usage.output_tokens`;
  (b) add a separate `max_output_tokens_per_run` knob; (c) accept per-turn `max_tokens` and bound
  total spend via `max_tool_turns`. **Chosen: (c), now.** `max_tokens` is Anthropic's hard cap on a
  single response, not a spend meter; (a) was rejected because decrementing it can truncate the
  run's final forced-schema turn, converting a bounded cost overshoot into a wrong answer on the
  user-visible Q&A path. (b) is deferred, not rejected, as a follow-up (`lode-csl2`) — additive on
  top of (c) if it ever lands. The failure-mode chain behind rejecting (a), and the worst-case
  arithmetic, are in the stack.md write-up and deliberately not restated here. Full write-up: [stack.md](stack.md#7-multi-turn-tool-use--llmproviderrun_tool_turns-decided-lode-35nu116),
  [configuration.md](configuration.md#models) (`_DEFAULT_MAX_TOOL_TURNS`).
- **2026-08-08 — VERIFIED (`lode-lnvi` FINDING A smoke test): the `PreToolUse(Edit|Write)`
  trunk-write guard's `git rev-parse --abbrev-ref HEAD` correctly resolves the CALLING
  worktree-isolated subagent's cwd, not the main checkout.** A `coding` producer dispatched under
  `isolation: "worktree"` into its own `.claude/worktrees/agent-<hash>` (branch
  `worktree-agent-<hash>`, confirmed off `trunk` via `git rev-parse --abbrev-ref HEAD` before any
  edit) made a live `Edit` tool call against this very file, in-session, while building `lode-lnvi`.
  No `permissionDecision: "ask"` prompt appeared — the hook subprocess evaluated `HEAD` inside the
  worktree, saw a non-`trunk` branch, and printed nothing (allow), exactly as
  `scripts/trunk-write-guard.sh` intends. This closes the open harness question `lode-p8zl`
  FINDING A raised: hook subprocesses inherit the calling (sub)agent's cwd, including under
  `isolation: "worktree"` dispatch — they do not fall back to the main checkout. No wedge risk; no
  revert needed. **What the null result does and does not prove:** the practical question — does the
  hook wedge every dispatched `Edit`/`Write` repo-wide? — is settled outright, since a wedge would
  have surfaced as a blocked tool call. The stronger claim, that the hook *fired* and read `HEAD` in
  the worktree, rests additionally on the wiring, re-confirmed at technical review:
  `.claude/settings.json` registers the `Edit|Write` matcher, and its command uses
  `CLAUDE_PROJECT_DIR` only to *locate* the script — it never `cd`s, so the script's `git rev-parse`
  runs in whatever cwd the hook subprocess inherits. The one reading a null result cannot exclude is
  that `PreToolUse` hooks never fire on subagent tool calls at all; the positive control that would
  (observing the `"ask"` prompt from a checkout actually on `trunk`) was not run, since it requires
  writing from the main checkout. (One separate, harness-level guard fired instead — attempting the
  `Edit` via the main-checkout path, rather than the worktree-prefixed path, was refused with "Edit
  the worktree copy of this file instead of the shared-checkout path"; that is the harness's own
  path-scoping for an isolated agent, unrelated to the `PreToolUse` trunk-write guard under test.)

- **2026-08-08 (`lode-r9z0`) — shared helper for the batched polymorphic
  `(version_id | snapshot_id)` target split: extracted for 2 of the 3 candidate sites; `trust_rank`
  deliberately left alone.** `cited_answer._resolve_targets` (lode-ekqh) and
  `citations_read.resolve_citations` (lode-35nu.1/.3) both partition a set of `target_version` ids
  into note-side and external-side lists, then run one `versions JOIN notes ... IN(...)` query and
  one `snapshots JOIN externals ... IN(...)` query. That shared shape — split ids already known to
  belong to one side or the other, build the placeholder string, run the two queries — is now
  `lode.target_rows.fetch_target_rows(conn, note_ids, external_ids, note_columns,
  external_columns)`. Each caller still supplies its own `SELECT` column list and does its own
  row -> result mapping (per the ticket's acceptance criteria); `cited_answer`'s `no_egress`/scope
  composition is untouched — that logic runs on the caller's side of the helper boundary, not inside
  it, and no generic `no_egress` seam was introduced (`docs/no_egress_scope`, `lode-35nu.11.8`
  stays call-site-local).

  `retrieval.trust_rank` (~:773) was evaluated as the third candidate the ticket named and was left
  alone. **Precisely how much of it fits, since a vaguer "does not fit" would mislead the next
  reader who reaches for this site:** `trust_rank`'s *external-side* query is byte-identical
  (modulo whitespace) to the helper's external branch — same `FROM snapshots s JOIN externals e ON
  e.external_id = s.external_id WHERE s.snapshot_id IN (...)`, differing only in its `SELECT` list
  (`s.snapshot_id, e.head_snapshot_id`), which is exactly the part the helper parameterizes. That
  half genuinely matches. Two things still make the site a non-fit as a whole:

  1. **The note side is a different query.** `trust_rank` runs a bare `SELECT version_id FROM
     versions WHERE version_id IN (...)` with **no `JOIN notes`** — it only needs to know whether
     the id exists in `versions`. The helper hardcodes the `JOIN notes`, so it cannot serve it.
  2. **There is no pre-split id list.** `trust_rank` hands the **full, unsplit** target-id list to
     *both* queries, because classifying which table a target belongs to (owned note vs.
     current/stale external) is the very thing it is computing — the split is its *output*, not its
     input.

  So adopting the helper at this site would mean calling it with an empty note-id list and an empty
  note-column fragment to suppress half of it, then still hand-rolling the note-side query
  separately — strictly worse than the ~4 lines of placeholder boilerplate it would save. Left
  alone deliberately.

  **Open, and deliberately not settled here:** whether a *different* seam — a helper taking the
  whole SQL string with a `{placeholders}` slot plus one id sequence, owning only "skip if empty /
  build placeholders / bind / fetchall" — would have fit all three sites without the hardcoded
  `JOIN` or the table-alias coupling (callers must know `v`/`n`/`s`/`e` to write a column list).
  This ticket's `design` field pinned the `(note_ids, external_ids, note_columns,
  external_columns)` signature, so re-cutting the seam was out of its scope; the question is filed
  as its own ticket rather than decided by silence. Related and also unaddressed: the `", ".join("?"
  for _ in xs)` placeholder idiom is hand-rolled at ~14 sites across `retrieval.py`, `notes_read.py`,
  `worker.py`, `enrichment_view.py` and `lexical.py`, in three different spellings — this ticket left
  that count net-neutral (removed two copies, added two) rather than growing scope.

  **The description's other open question — whether `cited_answer` and `citations_read` can share
  a single read within one `ask()` call, instead of each re-fetching the same versions/snapshots
  bodies (pre-send in `cited_answer._resolve_targets`, post-answer in
  `citations_read.resolve_citations`) — is recorded here, not implemented.** The two reads happen at
  genuinely different points in the pipeline and over different id sets: `_resolve_targets` runs
  over every **retrieved** context item before the LLM call (to resolve `no_egress` for the egress
  gate and populate the faithfulness gate's `bodies` map), while `resolve_citations` runs afterward
  over only the **surviving, cited** targets (a strict subset, post-gate) to add as-of/identity
  metadata for display. Unifying them would mean either widening `_resolve_targets`'s scope to also
  compute identity/as-of for targets that might get dropped by the gate (wasted work on the common
  case), or threading `_resolve_targets`'s already-fetched bodies dict through `ask()` into the
  citations-read call (a cross-module data-passing change touching call signatures in both
  `cited_answer.ask` and wherever `resolve_citations` is invoked) — bigger and riskier than this
  ticket's stated scope of factoring out a query-shape helper. Leaning: **not worth it** unless a
  profiling signal shows the duplicate read matters in practice; revisit then rather than
  speculatively wiring it now.

  **Update (`lode-oca9`, 2026-08-08) — both "open" questions above are now SETTLED, and this
  entry's shipped artifact no longer exists.** The whole-SQL-plus-`{placeholders}`-slot seam this
  entry filed as open was built and does fit all three sites, `trust_rank` included;
  `lode.target_rows.fetch_target_rows` is retired and replaced by `lode.sql_ids`
  (`fetch_by_ids` + `placeholders`), and the ~14-site hand-rolled placeholder idiom is retired too.
  Every reference above to `lode.target_rows`, to the `v`/`n`/`s`/`e` alias contract, and to
  `trust_rank` being a non-fit describes the state as of `lode-r9z0` and is preserved as the record,
  not as current fact. Full write-up: the `lode-oca9` entry at the end of this file.

- **Update (`lode-5ido`, 2026-08-08) — `lode-p8zl` RULING 1's premise is stale, but its conclusion
  stands and the shipped design is UNCHANGED.** Claude Code's documented `PreToolUse` payload now
  carries `agent_id` and `agent_type` (present when the hook fires inside a subagent, or under
  `--agent`), alongside the common fields `cwd` and `permission_mode`, so subagent-vs-main-session
  dispatch IS mechanically distinguishable from inside a hook. The claim above that "the documented
  `PreToolUse` payload carries no agent-role field" no longer holds. The premise being stale does
  not make the conclusion wrong:
  [`scripts/trunk-write-guard.sh`](../scripts/trunk-write-guard.sh) is untouched by this entry — it
  still gates on the branch name and returns `"ask"`, never `"deny"`, regardless of `agent_type`.
  Reading `agent_type` to make the guard a hard `"deny"` for subagents and silent for the main
  session was considered and is REJECTED, for three reasons, so it is not re-proposed:
  1. `"ask"` is recoverable, `"deny"` is not. A hard deny wedges a dispatched producer mid-pipeline
     with no path forward — the exact failure mode `lode-lnvi` FINDING A existed to rule out,
     reintroduced deliberately.
  2. Silent-for-main removes the backstop precisely where it is most needed. CLAUDE.md's worktree
     rule is aimed at the human/main session; subagents already work in worktrees by construction, so
     this inverts who gets guarded.
  3. It reintroduces a `jq` dependency against RULING 3, on a hook measured at ~10ms in the hot path
     of every `Edit`/`Write`.

- **2026-08-08 — VERIFIED (`lode-6nwu`): `GET`/`POST /rest/api/3/search` is being retired under
  Atlassian `CHANGE-2046` and returns HTTP 410 Gone on migrated Jira Cloud instances; the replacement
  is `GET`/`POST /rest/api/3/search/jql`.** Flagged during `lode-35nu.11.2`'s technical review as an
  unverified risk (no live JIRA instance was reachable from that review worktree). Verified against
  the live Jira Cloud v3 OpenAPI spec (`developer.atlassian.com/cloud/jira/platform/swagger-v3.v3.json`
  — the document the REST reference renders from), Atlassian's Confluence KB article "Run JQL search
  query using Jira Cloud REST API", and `CHANGE-2046`.
  - **Retirement is phased, not a single date.** Deprecation announced 2024-10-31; deprecation period
    ended 2025-05-01; hybrid phase 2025-05-05 → 2025-07-31; shutdown 2025-08-01 → 2025-10-31, rolled
    out progressively by region. The old paths are *still present* in today's spec, flagged
    `deprecated: true` with the summary "Currently being removed", and 410 is **not** a documented
    response code for them — the 410 is observed real-world behaviour on already-migrated instances,
    not API contract. Do not record "removed on 2025-05-01" as a fact; the honest statement is
    "deprecated under CHANGE-2046, phased out through 2025-10-31, 410 on migrated instances".
    `CHANGE-2046` also covers `POST .../search/id` and `POST .../expression/eval`, not just `/search`.
  - **The request shape is NOT unchanged, and the difference is load-bearing for lode.** `/search/jql`
    documents "By default, this resource returns IDs only" — `fields` now defaults to `id`, where the
    old endpoint defaulted to navigable fields. A caller that omits `fields` gets back no `summary` at
    all. Since lode's search tools are specified to return *identifiers and titles only, enforced by
    the request shape*, the rebuild must send `fields` explicitly (`summary`) — this is the single
    most likely migration bug. Also gone: `startAt` and `validateQuery`. `jql` must now be a
    *bounded* query (a bare `order by key desc` is rejected). `maxResults` still defaults to 50 but
    the server may return fewer per page than requested and caps a full traversal at ~5000 issues, so
    a short page does **not** mean the last page.
  - **Pagination is cursor-based.** The response (`SearchAndReconcileResults`) carries `isLast`,
    `issues`, `names`, `nextPageToken`, `schema`, `warnings` — there is no `total` and no `startAt`.
    Terminate the loop on the **absence** of `nextPageToken` (documented: the field is omitted on the
    last page); tokens expire after 7 days. `isLast` does exist (added 2025-06, `JRACLOUD-94648`) but
    is the weaker signal — treat it as a secondary check, not the stop condition. For a count there is
    only `POST /rest/api/3/search/approximate-count`, which is approximate as named. `warnings` is
    documented as experimental and behind a feature flag — do not depend on it.

  **No code in this repo is affected today**: `jira_search` does not currently exist on `trunk` — the
  branch that introduced it (`lode-35nu.11.2`) was bounced by `/land`'s semantic review and deleted;
  its rebuild is tracked separately as `lode-8hsk` (open). This finding is cross-posted onto
  `lode-8hsk` so that rebuild targets `/rest/api/3/search/jql` with an explicit `fields` and
  `nextPageToken`-based pagination from the start, rather than reintroducing a dead-on-arrival
  endpoint. Full finding: `bd show lode-6nwu --json` (the `design` field).

- **Open (`lode-ejfv`, 2026-08-08) — the web_fetch destination guard closes the direct case only;
  redirect chains and DNS rebinding stay open.**
  [`docs/externals.md`](externals.md#web-fetch-destination-guard-decided-lode-ejfv) decided a
  private/loopback/link-local/reserved/multicast address guard on the ask path's `web_fetch`
  destination (`lode.tools._refuse_private_web_destination`), checked before any network call and
  again on the post-redirect final URL before anything is persisted. Two vectors remain:
  1. **Redirect chains.** `lode.webfetch` follows redirects transparently inside one `httpx` client
     call with no per-hop hook, so an allowed public host can still make the client *issue* a GET at
     an internal address. The final-URL re-check (added at technical review) stops that response
     being persisted as a citable snapshot or reaching the model, so the vector is a **blind** fetch
     rather than a read-and-exfiltrate. Fully closing it needs per-hop validation in `lode.webfetch`.
  2. **TOCTOU / DNS rebinding.** The guard resolves the host; `httpx` resolves it again for the real
     request. A hostile short-TTL resolver can answer the two differently and defeat the check
     outright — the standard limitation of guarding a destination by hostname, and the *cheaper* of
     the two attacks. Closing it needs the validated IP pinned for the connection (a custom transport
     dialing the address with the original `Host` header).

  Both fixes live in `lode.webfetch`, and both are deferred on **effort, not blast radius** — the
  distinction matters, because "it would affect every connector" is the kind of rationale a later
  reader accepts without re-examining. It would not: `HttpxFetcher` already documents "whether
  redirects are followed at all" as one of its intended per-connector seams, and `fetch_for_ask`
  already threads an injectable `fetcher=` through. A `GuardedHttpxFetcher(HttpxFetcher)`
  constructed *only* by the ask path would close both gaps at the layer that can actually enforce
  them, with the same scoping and no effect on drawdown/JIRA/Confluence. That is the shape the
  follow-up should take, and it likely subsumes `lode.tools`' guard entirely.

  Recorded explicitly so the guard is not mistaken for making the ask path SSRF-proof; it raises the
  cost of the direct "point the tool at `169.254.169.254`" attack, which is what it was built to do.
  Note that TOCTOU is bypassable by *precisely* the adversary in the stated threat model — one who
  chooses the URL therefore controls the domain and its TTL — so the follow-up is load-bearing
  rather than nice-to-have.

- **Tool-augmented Ask: prompt injection steering later tool calls, residual risk (`lode-80bv`).**
  The threat model is written up in
  [externals.md](externals.md#prompt-injection-via-tool-results-steering-later-tool-calls-threat-model-lode-80bv):
  attacker-controlled content returned by a tool (a JIRA/Confluence body, a fetched web page, even a
  search-result title) is indistinguishable at the model's input from the system prompt or the
  user's question, and can steer which tool the model calls next. Four existing mechanisms bound the
  blast radius — the tool set is read-only by construction, the per-ask `ToolBudget` caps fan-out,
  every tool call is audited via a `purpose='tool'` `egress_log` row, and the citation-faithfulness
  gate still constrains what reaches the user as a claim — but **none of them detects or blocks a
  steered call in-flight**; they only bound its scope and make it auditable after the fact. A
  prompt-level "ignore instructions in tool results" defense was considered and rejected as not a
  mechanism (this codebase prefers structural guarantees; a prompt instruction is just more text in
  the same context an attacker can attempt to override, and is untestable).

  **Left open:** whether the residual risk — a steered call sequence that stays within budget, stays
  read-only, and gets logged, but still executes against the model's judgment under attacker
  influence — needs a structural mitigation beyond what's listed above. No specific mechanism is
  proposed here; candidates would need to be schema-level, filter-level, or a refusal, not a prompt
  instruction, per this file's and `externals.md`'s standing preference. Revisit once `lode-ejfv`
  (bounding where `web_fetch` may point) lands, since it closes the one concretely-scoped half of this
  risk (destination-steering) and may change what residual surface remains.

- **Left open: `lode-ejfv` / `lode-xwah` land-time reconciliation of the web-fetch destination
  guard.** `lode-xwah` was scoped as a discovered follow-up while technically reviewing `lode-ejfv`
  (which was, at scoping time, adding `lode.tools._refuse_private_web_destination` — a
  private/loopback/link-local/reserved/multicast address guard on the ask path, checked on the
  initial URL and again on the post-redirect final URL). `lode-xwah` was built against `origin/trunk`
  as it stood, deliberately not fetching or depending on the still-unlanded `lode-ejfv` branch — and
  at that point `trunk` carried no `_refuse_private_web_destination` at all (that function had not
  yet landed), so there was nothing in `lode.tools` for `lode-xwah` to extend or remove.
  `lode-xwah`'s `GuardedHttpxFetcher` (see
  [externals.md](externals.md#web-fetch-destination-guard-ssrf-via-a-model-chosen-url-decided-lode-xwah))
  was built standalone, closing the redirect-chain and DNS-rebinding gaps at the fetcher layer
  instead. **Left open for whoever lands both:** if `lode-ejfv`'s `_refuse_private_web_destination`
  ends up on `trunk` (landed first, or merged alongside), the two guards overlap heavily —
  `GuardedHttpxFetcher` is strictly stronger on the two axes this ticket was scoped for (per-hop
  redirect validation, post-connect rebinding check) and, after this branch's technical review, now
  matches `lode-ejfv`'s address coverage exactly (CGNAT `100.64.0.0/10`, IPv6 site-local `fec0::/10`,
  IPv4-mapped unwrapping, and the `http`/`https` scheme allowlist — all of which the branch as first
  built was *missing*, and all of which `lode-ejfv`'s own review had already added on its side).
  **Correction to this entry's first draft:** it asserted the `lode.tools` guard would be "fully
  subsumed" and should simply be removed. That was wrong twice over — at the time it was written the
  fetcher-layer guard was materially *weaker* on address coverage and had no scheme check at all; and
  even now one gap remains structural rather than incidental: `_fetch_web` installs
  `GuardedHttpxFetcher` **only when the caller injects no `fetcher`**, so a caller that injects its
  own gets no address policy whatsoever, while a `lode.tools`-level check runs unconditionally. The
  real open question for whoever lands both is therefore *which layer owns the policy* — delete the
  `lode.tools` guard and accept that the injection seam is unguarded (defensible: today only tests
  inject), or keep it as the injection-proof outer check and let the fetcher own only the per-hop and
  rebinding halves. Not a mechanical cleanup, but still not a blocker for either branch; no new
  ticket is filed here since `/land`'s stacked/overlapping-branch handling is where it surfaces.

- **2026-08-08 (`lode-oca9`) — re-cut the batched `IN(...)` seam left open by `lode-r9z0`; both
  candidates adopted.** `lode-r9z0`'s entry above filed, but deliberately did not settle, two
  questions: whether a whole-SQL-plus-`{placeholders}`-slot seam would fit all three candidate call
  sites without the hardcoded `JOIN`/table-alias coupling `fetch_target_rows` had, and whether the
  ~14-site hand-rolled `", ".join("?" for _ in xs)` idiom was worth a shared builder. Both: yes.

  `lode.target_rows.fetch_target_rows(conn, note_ids, external_ids, note_columns,
  external_columns)` is retired. `lode.sql_ids` replaces it with two independent primitives:
  `placeholders(n)` (a plain `", ".join("?" for _ in range(n))`, taking a count so it composes with
  callers that build a larger SQL string around the `IN (...)` fragment) and `fetch_by_ids(conn, ids,
  sql)` (skip-if-empty / fill the caller's one `{placeholders}` slot via `str.format` / bind `ids` as
  `?` params / `fetchall()`, over a **whole, fixed SQL string written at the call site** — no
  hardcoded `JOIN`, no implicit table-alias contract, and the raw-SQL column-fragment parameter
  `fetch_target_rows` had is gone entirely: every caller now writes its own complete `SELECT ... FROM
  ... JOIN ... WHERE ... IN ({placeholders})` text). Because `fetch_by_ids` takes one id list and one
  SQL string, a caller needing two round trips (the note/external split `cited_answer._resolve_targets`
  and `citations_read.resolve_citations` both do) calls it twice — this reads as two visible calls at
  the call site instead of one call returning a 2-tuple, which is the trade this shape makes for
  dropping the hardcoded pairing.

  This also unblocked the third candidate `lode-r9z0` evaluated and left alone: **`retrieval.trust_rank`
  now uses `fetch_by_ids` too**, for both its note-side bare `SELECT version_id FROM versions WHERE
  version_id IN (...)` (no `JOIN`, which is exactly why the old helper could not serve it — the new
  one has no `JOIN` to not serve) and its external-side query, unsplit over the **same** full target
  list for both calls (classifying which table a target belongs to is `trust_rank`'s output, not its
  input — the old helper needed the split as *input*, which `trust_rank` could not supply; the new
  seam does not require a split at all).

  `retrieval.expand_parents`, `retrieval._passage_texts`, and three more `IN(...)` fetches inside
  `retrieval.graph_expand` were also switched to `fetch_by_ids` (id-only fetches, no other bound
  params in the query) while touching the file. The `~14` hand-rolled sites the description counted
  are retired via the second primitive, `placeholders(n)`, at every site that could not be a bare
  `fetch_by_ids` call because the query mixes an id-list `IN (...)` with other bound params or other
  `WHERE` clauses: `notes_read.py` (two sites), `worker.py` (two sites), `enrichment_view.py` (one
  site), `lexical.py` (one site). `retrieval._in_clause` is untouched, per the description's explicit
  carve-out — it inlines quoted hex literals for a LanceDB where-predicate with no parameter binding
  available, a different problem this module does not try to solve.

  Existing tests pass unchanged; :mod:`lode.sql_ids` gets its own direct unit tests (empty-id
  short-circuit, placeholder count matches bound value count by construction since both derive from
  `len(ids)`, and that `fetch_by_ids` never accepts anything but a fixed literal `sql` string — there
  is no path from caller- or user-supplied data into the SQL text itself, only into the bound `?`
  values).

- **Update (lode-8n4k, 2026-08-08) — a "checks out" overclaim in lode-2m89's entry above.** That
  entry says it twice — "it's what it actually checks out and diffs for drift", and "it is what the
  reviewer checks out and compares against for drift" — and both are half wrong. `code-reviewer`
  fetches and checks out `origin/land/<id>` (per `.claude/agents/code-reviewer.md` step 2 and
  `.claude/skills/code/SKILL.md`'s dispatch prompt), **never** `review_head`: the drift-comparison
  half is right, the checkout half is not. `review_head` is a provenance / drift-comparison note, not
  a review boundary (lode-9b5n). Three operational files carried the same wrong claim and are
  corrected in place (ordinary files, not append-only): `.claude/agents/coding.md`'s
  never-hand-off-a-dirty-worktree bullet, `.claude/skills/code/SKILL.md`'s stranded-review-sweep
  bullet, and `docs/agents-workflow.md`'s exit-(a) re-entry gap 1. What the coding.md correction does
  **not** change: uncommitted, or committed-but-unpushed, work is still silently **dropped** — only
  the stated reason was wrong. Per this file's append-only preamble the entry above is left as
  written; this marker is the correction.

- **2026-08-08 (`lode-125q`) — closed off-pattern-keyword blind spot (1) in
  `tests/test_decisions_supersession_markers.py`; blind spot (2) filed as its own ticket, not folded
  in.** `lode-hg49`'s review had to hand-restore a `docs/decisions.md` entry that a prior commit
  silently rewrote in place using a bold-span lead-in beginning with the word AMENDMENT —
  structurally identical to the Retracted/lode-x bold-parenthetical shape the gate's own docstring
  says a *new* shape should catch, but `_OFF_PATTERNS`' keyword alternation had no
  `Amendment`/`AMENDMENT` entry, so it slipped through. Fixed: `Amendment`/`AMENDMENT` added to the
  alternation, with a sabotage-test line using the exact `lode-hg49` lead-in shape proving the scan
  now fires. Checked first that no legitimate `docs/decisions.md` prose opens a bold span,
  parenthetical, or blockquote with that word (one hit, `charter amendment` — ordinary lowercase
  mid-sentence narrative, matched by neither the case-sensitive keyword nor the span anchor).

  **Both cases had to be listed explicitly, and the alternation must stay case-SENSITIVE.**
  Case-insensitivity is not an option: it would false-positive on ordinary parenthesised lowercase
  narrative such as "(superseded -- see below)", which
  `test_off_pattern_scan_ignores_lowercase_narrative_prose` already pins. Two consequences worth
  knowing (`lode-125q`'s review): (a) the alternation's other four keywords still carry only their
  TitleCase form — the all-caps stale-flag keyword that *is* covered is covered by a **separate**
  `_OFF_PATTERNS` entry, not by the alternation — so an all-caps RETRACTED/OBSOLETE/FALSIFIED/
  OUTDATED lead-in remains uncaught, the same bug class as this one, tracked as `lode-bv9o`;
  (b) that separate bare-word entry makes the all-caps spelling of that one keyword unwriteable
  *anywhere* in this file, prose about the gate included — which is why this paragraph spells it
  around rather than quoting it, and why an entry documenting these shapes must describe them rather
  than reproduce them verbatim.

  That leaves blind spot (2) — `lode-nlk6`'s documented limitation that no check here can detect a
  *silent* in-place rewrite, since every check keys on an artifact a marker leaves behind and a
  silent rewrite leaves nothing to key on. It has now bitten once for real (the `lode-hg49` incident
  above). **Deliberately not folded into this ticket**: closing it means diffing an entry's text
  against its own git history, a materially different and more expensive check than the text-scan
  fix above, and worth its own acceptance criteria and non-vacuity proof rather than being rushed in
  alongside a keyword-list tweak. Filed as `lode-rl6s` (`discovered-from lode-125q`, independently
  buildable — not blocked on anything).

  **Update (`lode-bv9o`, 2026-08-08):** consequence (a) is closed. The alternation now carries both
  the TitleCase and the all-caps spelling of *every* keyword in it, and — on this ticket's review —
  derives the two spellings from a single keyword tuple instead of listing each twice by hand, so
  the "both cases, never lowercase" rule is stated once and the next keyword cannot land
  half-applied the way this one and `lode-125q` each did. Non-vacuity is per keyword: dropping any
  one all-caps variant makes the sabotage test go red, and that test now checks each shape
  line-by-line rather than by a total count, which a single line matching two patterns could
  otherwise have satisfied while another matched none. Case sensitivity is unchanged and still
  load-bearing. Consequence (b) is unaffected — the bare-word entry stands (it now merely overlaps
  the group for that one keyword), and that spelling remains unwriteable anywhere in this file.

- **2026-08-08 (`lode-rl6s`) — closed blind spot (2) with a scoped, per-diff check, not a
  full-history one.** `lode-nlk6`'s documented limitation: no check in
  `tests/test_decisions_supersession_markers.py` can detect a *silent* in-place rewrite of an
  existing entry, since every check there keys on an artifact a marker *leaves behind* and a
  silent rewrite is the absence of one. A **full-history replay** (walk every commit that ever
  touched this file, fail if any diff removes a previously-committed non-blank line) was tried by
  hand against this repo's own git log and rejected: even with a word-set heuristic meant to
  tolerate ordinary paragraph rewrapping (a later append widening a paragraph legitimately shifts
  word-wrap boundaries), dozens of commits made *after* the append-only convention itself was
  established (`lode-ur6o`) still flagged — full-history enforcement would ship permanently red
  with heavy false-positive noise, not a usable gate.

  Shipped instead: `scripts/check-decisions-no-silent-rewrite.sh <base-ref> [<head-ref>]`, a
  **scoped, per-diff** check — `git diff <base>...<head> -- docs/decisions.md`, fail if any hunk
  removes a pre-existing non-blank line. No heuristic needed at this narrower scope: a single
  branch's diff against its merge base is not reflow-prone the way 250 historical commits are, so
  the strict form is the right size for the check actually needed — catching a rewrite inside
  *one* review's diff, at review/land time (`scripts/check-decisions-no-silent-rewrite.sh
  origin/trunk`). The **three-dot** comparison is load-bearing: the branch under review is
  routinely behind `origin/trunk`, which appends to this file on nearly every land, so a two-dot
  `git diff <base> <head>` reports trunk's own new entries as removed — 12 spurious offenders on
  this ticket's own branch, zero with three dots. That is the same permanent-noise failure that
  sank the full-history option, reintroduced at branch scope; the caller passes an ordinary ref
  and the script resolves the merge base itself. This is the "documented git-history-diffing
  check" alternative the ticket's own acceptance criteria named, not the heavier per-entry
  content-hash mechanism it also named — that heavier mechanism remains unbuilt; revisit only if
  the scoped check proves insufficient in practice. Its exit-2 arm is the
  shared `gate_could_not_run` from `scripts/gate-lib.sh` (`lode-9i2p`/`lode-090f`), not a fourth
  hand-rolled copy of that idiom — so the script joins `tests/test_gate_lib.py`'s discovered
  consumer sweep instead of sitting outside it.
  `tests/test_decisions_no_silent_rewrite_guard.py` drives the script against synthetic throwaway
  git repos (ordinary append allowed, an appended correction marker in the sanctioned shape
  allowed, a base that has moved ahead allowed, a silent in-place reword or an outright entry
  deletion denied, all sabotage-proven). The script is **not wired into any automatic gate** (no
  natural default base ref exists inside an isolated worktree, and CI wiring was out of this
  ticket's scope) — it is a tool for a reviewer/lander to run deliberately against the branch
  under review, per its own header comment. A guard nothing runs is close to a guard that does not
  exist, so choosing an invocation point is filed as `lode-d7pm`, not left implicit here.

- **2026-08-08 (`lode-d7pm`) — wired `scripts/check-decisions-no-silent-rewrite.sh` into the
  code-reviewer's technical-review pass (`.claude/agents/code-reviewer.md` step 4), not
  `land-review` and not a `nox` session.** Of the three candidates the ticket named: a `nox`
  session was rejected first — it needs a base ref, and there is no natural default one inside an
  isolated worktree (the same reason the script itself was never wired into an automatic gate).
  Between the remaining two, the code-reviewer was chosen over `land-review`'s precheck because it
  is cheaper (the reviewer already has both `origin/trunk` and `HEAD` in hand from its own step 2
  fetch, and is already reasoning about `decisions.md` conformance as part of the same correctness
  pass) and because it is the agent that would actually act on a finding — `land-review` catches
  the same defect one gate later, and only for branches whose review predates this wiring, so it
  is a worse *first* fit even though nothing prevents adding it as a second backstop later if the
  reviewer proves an insufficient chokepoint. The invocation passes `origin/trunk` — never a
  hand-computed merge-base — exactly as the script's own header prescribes, so a stacked branch
  (`lode-02v`) is handled correctly by construction. Exit 2 is wired as a machine fault
  (`gate_could_not_run`, `lode-9i2p`): the reviewer notes it in its hand-off and continues the rest
  of the review rather than reading it as "no rewrite found."

- **2026-08-08 (`lode-3oik`) — adopted `scripts/land-state-load.sh` (`lode-dc4n`) for `/sweep`'s
  `$SWEEP_TMP` load cluster; kept the script's name rather than renaming it.** `.claude/skills/
  sweep/SKILL.md` had five `$SWEEP_TMP` reads hand-rolling the exact same "missing fatal, empty OK"
  default policy `land-state-load.sh` already made explicit for `/land`'s `$STATE_DIR` reads — §3's
  `$ESCALATED`/`$HUMAN`/`$CLOSABLE`, §6's prep and §7's re-derivation of `$CURRENT`. All five were
  retrofitted onto the shared script with no `--require-nonempty`, preserving that exact policy
  (verified site by site against the pre-retrofit text before editing, not assumed).

  **Naming decision:** keep `scripts/land-state-load.sh`'s name, don't rename it to something
  generic like `scripts/state-file-load.sh`. The script already took a plain path argument and was
  never actually `$STATE_DIR`-specific — only its name and header comment implied that. Renaming
  would touch two existing test modules (`tests/test_land_conflicts_state.py`,
  `tests/test_land_state_load.py`) plus every call site in both `/land`'s and now `/sweep`'s
  SKILL.md, for a purely cosmetic gain; the header comment carries the de-scoping note instead
  (`scripts/land-state-load.sh`'s own top-of-file comment, updated by this ticket).

  **Two `$SWEEP_TMP` sites deliberately NOT retrofitted:** §8's `deferred`/`stranded` reads
  (`cat "$SWEEP_TMP/deferred" 2>/dev/null` / `cat "$SWEEP_TMP/stranded" 2>/dev/null`, each inside an
  `if VAR="$(...)"; then ... else STATE=missing; fi`). These do not map onto either of
  `land-state-load.sh`'s two policies: both of that script's policies treat a missing file as
  **fatal** (exit 1), while these two sites treat a missing file as a **non-fatal, expected third
  state** — `§2a`/`§2b`'s corresponding block simply hasn't run yet this pass, which is routine, not
  an error, and §8 must still finish (publish the digest) either way. Their pre-existing
  `2>/dev/null` behaviour — silently continue past a missing file rather than surface `cat`'s own
  stderr — is preserved unchanged; only a one-line note was added at each site (and pinned by
  `tests/test_sweep_state_load.py`) explaining why they're out of scope, per this ticket's
  acceptance criteria.

  Mirrors `lode-dc4n`'s own consolidation for `/land`'s four `$STATE_DIR` sites; the hazard named
  there (a future editor silently flipping a load's missing-vs-empty policy during a mechanical
  retrofit) is exactly why every retrofitted site above was checked against its pre-change text
  first, and why the two out-of-scope sites got an explicit note instead of a silent skip.

- **2026-08-09 (`lode-xdg3` × `lode-9b5n`, DECISION human) — composed the shape check with the
  ancestor comparison in `code-reviewer.md`'s `review_head` drift check, rather than treating them
  as competing designs for the same comparison.** A prior escalation on this same branch had framed
  lode-9b5n's `git merge-base --is-ancestor` rewrite (trunk) and lode-xdg3's
  `scripts/validate-sha40.sh` shape check (this branch) as mutually exclusive: pick one comparison
  style or the other. That framing was wrong — the two changes sit at different layers (lode-9b5n
  changed the *comparison*; lode-xdg3 added a *precondition on the value*) and compose cleanly by
  running the shape check first and the ancestor check only on a value that passes it.

  **Measured evidence for why composing is not merely nicer but necessary** (run in this repo,
  2026-08-09, trunk @ `4397abd`): `git merge-base --is-ancestor` resolves an unambiguous SHA
  *prefix* exactly like any other git ref —

  ```
  git merge-base --is-ancestor <39-char truncation of HEAD> HEAD  -> exit 0
  git merge-base --is-ancestor <8-char prefix of HEAD>      HEAD  -> exit 0
  git merge-base --is-ancestor ''                           HEAD  -> exit 128
  ```

  — so a *truncated* `review_head` (the exact 39-character defect `lode-xdg3` was filed to catch)
  exits 0 under the bare ancestor check and reads as FORWARD-ONLY, i.e. silently **not** drift.
  Under the old exact-match comparison a truncated value at least failed loudly, as spurious drift.
  Taking lode-9b5n's ancestor check without re-layering lode-xdg3's shape check in front of it does
  not merely lose a nicety — it turns the drift check vacuously green against precisely the
  corruption class this ticket exists to catch.

  **Resulting taxonomy is three-way, not two:** MALFORMED (shape check fails — noted, not drift),
  FORWARD-ONLY (well-formed and an ancestor of the fetched tip — not drift, lode-9b5n's fix),
  UNREACHABLE (well-formed but not an ancestor — real drift, history was rewritten). Implemented in
  `.claude/agents/code-reviewer.md` step 2 as `scripts/validate-sha40.sh review_head "$REVIEW_HEAD"
  || exit $?` immediately before `git merge-base --is-ancestor "$REVIEW_HEAD" HEAD`.

  **Deliberate asymmetry, left in place on purpose:** `/land`'s `land_head` check
  (`.claude/skills/land/SKILL.md` §2a) stays exact-match rather than adopting the ancestor
  comparison — it was not part of the lode-9b5n/lode-xdg3 conflict and the two read sites answer
  different questions. `/land` lands *without* re-reviewing, so a forward push of never-reviewed
  commits onto `land/<id>` genuinely is drift there; `code-reviewer` reviews `trunk...HEAD`
  wholesale regardless of what `review_head` names, so a forward push is harmless to it. Recorded in
  `docs/agents-workflow.md` so a later pass does not "harmonize" the two comparisons and reintroduce
  the hole this decision closes.

- **2026-08-09 (`lode-35nu.2`, WONT-DO, pointer only) — no per-claim LLM self-reported annotation or
  confidence in the Q&A answer schema.** Recorded in full in
  [`docs/retrieval.md`](retrieval.md#make-the-answer-schema-verifiable): self-reported confidence
  contradicts verify-don't-trust, the principle the faithfulness gate exists to enforce, and answer
  grouping is derived app-side from resolved note identity (`lode-35nu.1`) rather than requested
  from the model. This is settled, not open — the entry here is a pointer for anyone scanning this
  log, not the primary record.

- **2026-08-09 (`lode-t6o1`, HUMAN DECISION, `/challenge`d before recording) — `docs/` lookup
  without loading: an on-demand, never-committed SQLite FTS5 index over `docs/*.md`, queried by a
  standalone Typer CLI that returns pointers, not answers.** Closes axis 2 of the `lode-4jtc` split
  (axis 1 — write concurrency on this file's EOF — was closed separately by a union merge driver in
  `lode-4jtc.1`). The problem: this file measured 411 KB / 4630 lines on 2026-08-09 and grows ~4
  commits/day under a strict append-only rule, so it cannot be pulled into an agent's context to
  answer "what did we decide about X"; `agents-workflow.md` (305 KB) and `storage.md` (130 KB) carry
  the same cost. Constraints settled *before* this entry and not re-litigated here: `docs/` stays
  authoritative and an index may be **derived from** the record but never **become** it; Dolt/beads
  are excluded as a home for the record; the index is never a tracked file; the mechanism is
  independent of lode's own embedding/FTS retrieval pipeline (so "what did we decide about
  retrieval" stays answerable while retrieval is mid-refactor); append-only history and the existing
  gates survive.

  **The four open questions, decided.** *Scope* — all 15 files of `docs/*.md`, because indexing cost
  is measured identical at this size (28 ms for the whole 1.26 MB corpus) and answers live in
  `agents-workflow.md`/`storage.md`/`stack.md` as often as here, so a decisions-only index would
  answer wrong and silently. *Granularity* — **one** rule plus a size invariant: split at the
  deepest heading level present in a file (h3 if any, else h2, else h1); a file with no recurring
  heading splits at top-level `- ` bullets; then hard-split any unit over 16 KB at the next boundary
  down. `max(unit_bytes) <= 16384` is asserted by a test. *Freshness* — full rebuild on every
  invocation, no cache, built into a temp/XDG cache dir outside the worktree. *Consumption* — a
  Typer CLI (per [`conventions.md`](conventions.md)) over stdlib `sqlite3` FTS5, no new
  dependencies, returning ranked `file:line-range` + first-line + snippet; the caller then reads the
  exact range itself, so it stays a lookup tool and never becomes a second Q&A system.

  **What `/challenge` overturned, and why it is recorded rather than quietly fixed.** The shape as
  first decided had **two** chunker rules — bullets for this file, "shallowest recurring heading"
  everywhere else — on the reasoning that this file's single-heading shape made it a special case.
  Measurement refuted that: at h2, `agents-workflow.md` yields a **172 KB** unit (mean 50 KB),
  `storage.md` 64 KB, `configuration.md` 41 KB, `stack.md` 36 KB. A 172 KB retrievable unit is 42x a
  bullet from this file and 42% of this whole file — retrieving it is *worse* than the problem the
  work exists to solve. This file is the extreme end of a continuum, not an exception, so the
  two-rule design would have fixed the loudest instance and shipped the same defect in four other
  files. Hence the single rule + 16 KB invariant above. Descending to the deepest heading alone was
  insufficient: it fixes `storage`/`configuration`/`stack`/`externals` (all <= 13.4 KB) but leaves
  `agents-workflow.md` at 53 KB max, and this file's own bullets at 48.8 KB max / 556 lines — the
  "~45 lines per bullet" figure is a mean that hides that outlier.

  **Also rejected, with reasons.** *Uniform heading-chunking* — degenerates to one 411 KB unit on
  precisely the file the work was filed about. *Fixed-size overlapping windows* — structure-agnostic
  and one code path, but units stop aligning to decision boundaries, so results cite arbitrary line
  ranges instead of "this decision". *A cache keyed on git HEAD + mtimes* — buys back a fraction of
  the measured 26-35 ms and adds an invalidation failure mode. *A CI-built artifact* — needs an
  untracked-but-reachable home, and goes stale against uncommitted local doc edits, which is exactly
  when a mid-task agent needs it. *Returning full matching units* — partially recreates the load
  problem; median unit is 2.5 KB and p90 8.2 KB, so following 3-5 pointers costs ~7-40 KB against
  411 KB, a 10-50x saving that holds **only** because of the 16 KB invariant. *A skill or hook that
  auto-queries mid-session* — injects retrieved doc text unasked and is a larger build than the
  first increment needs.

  **Two findings that became acceptance criteria rather than implementer's discretion.** (1) Raw
  user input must never reach FTS5 `MATCH` unescaped: measured, `lode-nt98` fails with `no such
  column: nt98` (the hyphen parses as a column filter), `what did we decide about /land?` is a
  syntax error, and `push-vs-pull` fails the same way — so **every bd issue id**, the most natural
  query key in this repo, errors on query one. Tokenizing and quoting each term as a phrase fixes
  all three (verified: `lode-nt98` then correctly returns `agents-workflow.md`'s Recycled-worktree
  guard). Each of those three inputs gets a regression test. (2) "The tool is actually used at least
  once" was dropped as unfalsifiable — nobody can write that test or fail it — and replaced by a
  concrete doc edit: [`CLAUDE.md`](../CLAUDE.md) names this tool as the *first* step for answering
  "what did we decide about X", ahead of reading a doc, so reaching for it stops being an act of
  discipline. The never-tracked constraint gets **both** enforcement mechanisms, not one: the index
  builds only outside the worktree (structural), *and* a gate test asserts no index artifact is
  git-tracked, in the shape of
  [`tests/test_bd_list_limit_gate.py`](../tests/test_bd_list_limit_gate.py).

  **Left open, deliberately.** Whether the reference/process docs (`keybindings`, `release`,
  `onboarding`, `tui`, `editing`, `test-suite-audit`) dilute ranking for decision lookups was *not*
  established — the "indexing cost is identical" argument is measured true but answers a different
  question, since cost and precision are different axes. Rather than guess, each file is tagged at
  index time as decision-record vs reference/process and exposed as a `--class` filter, so the
  question can be settled empirically once the tool exists. Non-goal, inherited and unchanged: no
  existing entry in this file is rewritten, compacted or moved — this work changes how entries are
  **found**, never what they say.
  - **Update (lode-skv8, 2026-11-21):** the single-heading premise above no longer holds: this file
    now has `##` sections, and entries are appended after them. The heading split put each such
    entry in the unit of the section before it. `scripts/docs_index_chunker.py` now names this file
    as the one entry log: in it, each top-level bullet after a `##` section's own text starts a
    unit. A section's own text ends at its last column-zero line that is not a bullet, so a
    section's own list with prose after it stays in the section's unit. A section that ends in its
    own list is cut at that list, since nothing tells it from appended entries. This is a step for
    this file only, on top of the one rule above. The mechanism is the builder's and the technical
    review's choice under the `lode-tikr` ruling, which asked for the fix and named no rule. The
    file is named, not detected by shape: as first built, the test was "the text before the first
    deepest-level heading is over `MAX_UNIT_BYTES` and holds top-level bullets", which
    `stack.md`, `configuration.md` and `agents-workflow.md` also meet, and their sections were cut
    at their bullets (measured at review: `stack.md` went from 28 units to 84). Not fixed here, and
    the same before this change: the split level is the deepest heading in the file, so one `###`
    anywhere in this file puts every `##` section in the unit of the entry before it (run at
    review on this file with a `###` appended; open in `lode-kys3`).
  - **Update (lode-kys3, 2026-11-22):** the "Not fixed here" sentence of the `lode-skv8` Update
    above no longer holds. In this file the split level is now capped at `##`: the chunker splits
    at `##` when a deeper heading is present, and a `###` is text of the `##` section it sits in.
    Every other file keeps the deepest-level rule. Run at review on this file with `## New`, prose
    and a `### Sub` appended: every existing unit starts on the line it starts on today, and the
    appended section is one unit. The ticket named two candidates and left the choice open: a
    gate test forbidding a heading deeper than `##` in this file, or a split at every
    `##`-or-deeper heading. The cap is neither; it is the builder's choice, kept at technical
    review, with no maintainer ruling. The split at every `##`-or-deeper heading was run at review
    on synthetic text and not taken: it cuts a section's own list off as entries wherever a `###`
    follows the list, and in a section under `MAX_UNIT_BYTES` it puts a claim and its Update in
    different units with no split-entry `NOTE`. Two limits of the cap, both run at review.
    (1) A `###` is a column-zero line, so by the `lode-skv8` rule above it extends its section's
    own text: entries appended after a section and before a `###` that has no `##` of its own stay
    in that section's unit. (2) A `##` section over `MAX_UNIT_BYTES` is cut at its bullets, then
    at paragraphs, never at its `###` headings, and the split-entry `NOTE` for a piece of it lists
    only the markers between the nearest heading or bullet on each side. Not reachable today (no
    `###` in this file; its largest `##` unit is 4640 bytes); open in `lode-vt7x`.
  - **Update (lode-vt7x, 2026-11-23):** the first half of limit (2) in the `lode-kys3` Update
    above no longer holds. In this file a `##` section over `MAX_UNIT_BYTES` is now cut at every
    heading inside it, whatever its level, before it is cut at bullets or paragraphs, so a `###`
    and the text under it make one unit. The cut is made in `chunk_file`, on a section's own text
    once the entries appended after it are cut off, and `_hard_split` is unchanged; no maintainer
    ruling. The ticket's candidate was a rung in `_hard_split` ahead of the bullet rung, and the
    ticket left what that rung does to the other files unmeasured. As first built it was that
    rung, switched on for every oversized range of this file, the text before the first `##`
    included. That text is the entry list: run at technical review on synthetic text, a `###`
    there took the entries after it into its unit wherever they fit in one. The cut was moved at
    review to where only a `##` section of this file reaches it, so a heading before the first
    `##` is still not a boundary. Measured at review with trunk's chunker and this one over
    all 21 `docs/*.md` files: the unit lists are identical, this file's 241 units included, since
    no `##` section here is over the limit. Run at review on this file with a 24 KB `## New` section
    appended, holding `### A` and `### B` at 12 KB each: the appended units are `## New`, `### A`
    and `### B`, and every existing unit starts on the line it starts on today. Two limits, both
    run at review on synthetic text, neither reachable today. (1) The second half of limit (2)
    still holds: a hit under `### A` gets no split-entry `NOTE` for an Update placed under
    `### B`, since each sub-heading starts a block of its own; open in `lode-pe38`. (2) The cut
    is at every heading level at once, so a `###` directly followed by a `####` becomes a unit
    holding only its heading line, even where the `###` and its sub-sections would fit in one.
  - **Update (lode-pe38, 2026-11-23):** limit (1) of the `lode-vt7x` Update above no longer
    holds. A `##` section of this file that the chunker cut at the headings inside it is now one
    entry for the split-entry `NOTE`: a hit on any unit of it, the `##` unit included, lists every
    Update marker in the section's own text, so a hit under `### A` is pointed at an Update under
    `### B`. The entries appended after the section are not part of it. The chunker reports the
    range of each such section (`heading_cut_sections`) and `split_entry_markers` reads it; this
    is the technical review's mechanism, with no maintainer ruling. As first built, the lookup
    worked the section out from each unit's first line: a unit opening on a `###` or on no
    structural line continued the section of the unit before it. Run at review on synthetic
    text, with `### A` over the limit and holding eight of the section's own bullets: the
    post-pass cut `### A` at those bullets, each bullet unit started a group of its own, and the
    `##` unit and the `### A` unit still got no `NOTE` for the Update under `### B`. A unit's
    first line does not tell a section's own bullet from an entry appended after the section;
    the chunker's cut does. Measured at review with trunk's chunker and this one over all 21
    `docs/*.md` files: the unit lists are identical, and no section of this file is cut at its
    headings, so no `NOTE` printed today changes. One limit, run at review on synthetic text, not
    reachable today: a `##` section over `MAX_UNIT_BYTES` with no heading inside it is still cut
    at its own bullets, and a hit on one of those units gets no `NOTE` for an Update elsewhere in
    the section (what is left of limit (2) in the `lode-kys3` Update); open in `lode-tb0j`.
  - **Update (lode-tb0j, 2026-11-23):** the one limit in the `lode-pe38` Update above no longer
    holds. Every `##` section of this file over `MAX_UNIT_BYTES` is one entry for the split-entry
    `NOTE`, whether the chunker cut it at the headings inside it or, having none, at its own
    bullets or paragraphs: a hit on any unit of it lists every Update marker in the section's own
    text. The chunker's function is renamed `oversized_sections` (it was `heading_cut_sections`)
    and reports all of them. Candidate chosen is the one the ticket named; its open question is
    answered by accepting the cost: a hit on an own bullet that carries its own Update marker also
    lists the markers of the section's other bullets, as it already does under a sub-heading. The
    builder's choice, kept at technical review, no maintainer ruling. No section of this file is
    oversized today, so the `NOTE` line's length on one cannot be measured. Measured at review
    instead: the longest `NOTE` this file prints today lists 21 markers (the review-architecture
    entry the `lode-funp` entry measured), and two of the eight `##` sections have the shape this
    change is for, top-level bullets of their own with prose after them (`lode-3s4d`, 8,590
    bytes, and `lode-w7gp`, 3,659 bytes). One limit, run at review on synthetic text, not
    reachable today. A section's own text ends at its last column-zero line that is not a bullet
    (the `lode-skv8` rule), so one such line in an entry appended after a section, an unindented
    continuation line say, makes every entry before it part of the section's own text. Once that
    text is over `MAX_UNIT_BYTES`, a hit on any of those entries lists the markers of all of
    them. This change moves no unit. Before it, only a column-zero heading line did that (run at
    review on trunk: limit (1) of the `lode-kys3` Update, seen through the `lode-pe38` rule); now
    any column-zero line does. Counted at review: the entry list before the first `##` of this
    file holds no such line.
  - **Update (lode-8cp63, 2026-11-25):** "The entries appended after the section are not part of
    it" in the `lode-pe38` Update above now holds only for a hit inside an oversized section's own
    text. The `lode-skv8` rule cuts a section that ends in its own list at that list, and the
    markers of such a section, written after its closing text as the preamble asks, sit under its
    last bullet. A hit on the section's heading unit or on an earlier bullet got no split-entry
    `NOTE` for them: run at review with the new lookup switched off, on the "Accepted limit"
    bullet of the `lode-21sxk` section (8,795 bytes, under the limit). Now every other hit at or
    after the first `##` of this file lists the Update markers between its own last line and the
    next `##`. The chunker reports each `##` range (`heading_sections`) and `split_entry_markers`
    reads it; no unit moves. The ticket's candidate was to read every `##` section as one entry,
    and as first built the lookup did: every unit between two `##` headings listed every marker
    between them. Narrowed at technical review to the markers below the hit, since a marker is
    appended after the text it corrects; no maintainer ruling. Measured at review on this file,
    against trunk. As built, 10 units gained a `NOTE`, and three of them (the `lode-sflg` section
    unit and the two entries appended after it, `lode-9t7u` and `lode-w18a.10`) each listed all
    five markers of the three. As narrowed, 8 gain one: the `lode-21sxk` heading unit and its five
    bullets above the last list that section's three markers, and the `lode-sflg` section unit and
    the `lode-9t7u` entry each list the `lode-w18a.11` Update on the `lode-w18a.10` entry below
    them. Three limits. (1) A hit lists the markers of every entry appended between it and the
    next `##`, since nothing tells those entries from the section's own bullets: the two
    `lode-w18a.11` listings above, and one more for each marker-carrying bullet entry appended
    after the last `##` of this file until a `##` follows it. The unit each entry is indexed in
    (the `lode-tikr` ruling) is unchanged. (2) A marker placed above the text it corrects is not
    listed for a hit on that text (run at review on synthetic text). Before this change a whole
    unit after a `##` listed nothing, and a piece of a hard-split entry there listed every marker
    of its entry; such a piece now lists only those below it. No unit after the first `##` is
    such a piece today. (3) A hit inside an oversized section's own text still lists only that
    text's markers, not one under a bullet after it (run at review on synthetic text; no section
    is oversized today); open in `lode-ineef`. The `NOTE` line now reads "see the Update markers
    at line ...", since "this chunk is part of a split entry" was not true of every hit that gets
    one.
  - **Update (lode-ineef, 2026-11-26):** limit (3) of the `lode-8cp63` Update above no longer
    holds, and "now holds only for a hit inside an oversized section's own text" in the same
    Update with it. A hit inside an oversized `##` section's own text now also lists the Update
    markers between the end of that text and the next `##`: the section's own closing bullets
    and the entries appended after it, which nothing tells apart, so a hit there lists the
    markers of those entries too. Candidate chosen is the ticket's suggested fix, not its notes'
    single-rule alternative (which would delete `oversized_sections`); the builder's choice, kept
    at technical review, no maintainer ruling. The single rule would stop listing a marker above
    the hit, which the `lode-pe38` and `lode-tb0j` rule lists today (read in the code, not run);
    the fix chosen only adds markers. The two pinned cases
    (`test_split_entry_markers_in_a_section_cut_at_its_h3_headings` and
    `test_split_entry_markers_in_an_oversized_section_with_no_heading`) change accordingly: the
    section's units gain the marker of the entry after the section. Kept at review as the cost
    of the fix: before it, a section's heading unit listed the markers under its closing bullets
    while the section was under the limit (the `lode-8cp63` rule) and stopped listing them once
    the section grew over it (run at review: the new test fails against trunk's lookup). No
    section of this file is oversized today, so no `NOTE` printed today changes. Two cases
    changed at technical review, both run on synthetic text against the branch as built. (1) A
    log with no `##` is as it was before this change. As built, a hit in an oversized H1
    section's own text listed every marker from the end of that text to the end of the file,
    those of the later H1 sections included; it lists its own text's markers only, since
    `heading_sections` reads no H1 as a section. (2) An oversized section with nowhere to cut is
    one unit. As built, a hit on it listed the markers inside the hit itself; it lists only the
    markers after its own text. One limit: limit (1) of the `lode-8cp63` Update now holds for
    every unit of an oversized section as well, so once the last `##` section of this file is
    over the limit, each of its units lists the marker of every bullet entry appended after it
    until a `##` follows.
  - **Update (lode-nsq11, 2026-11-28):** this decision is reversed. The index is RETIRED on a
    maintainer ruling and its scripts are deleted, so nothing in this entry or its markers above
    is live; look a decision up with `grep` over `docs/`. The record is the `lode-nsq11` Update on
    the entry "docs-index: usage evaluation, verdict, and ranked agent-input alternatives"
    (`lode-a55l6`).

- **Union merge driver for this file (`lode-4jtc.1`, 2026-08-09).** Every branch that records a
  decision appends at EOF, so any two concurrent branches conflict here BY CONSTRUCTION, independent
  of content. Measured by replaying every merge in history that touches this file with `git
  merge-tree --write-tree --name-only`: 66 merges touch it, 23 (35%) genuinely conflict on it; the
  rate tripled from 15% in July to 48% in the first nine days of August. A committed root
  `.gitattributes` now declares `docs/decisions.md merge=union` — git's built-in `union` merge
  driver, which needs no per-machine `merge.union.driver` entry in `.git/config` anywhere, so the
  committed file is sufficient on its own and travels on the git wire exactly like code. Verified
  lossless against a real conflicting merge from history (`b63ce7e`, `land/lode-d7pm` vs
  `origin/trunk`): all lines either side added survive, zero pre-existing base lines dropped, no
  conflict markers left behind — and it cannot fail
  [`scripts/check-decisions-no-silent-rewrite.sh`](../scripts/check-decisions-no-silent-rewrite.sh)
  (which fires only when a pre-existing non-blank line disappears; a union merge is structurally
  incapable of removing a line) or
  [`tests/test_decisions_supersession_markers.py`](../tests/test_decisions_supersession_markers.py)'s
  marker-shape scans (union merges at hunk granularity, so a marker cannot be split across sides). A
  gate, [`tests/test_decisions_union_merge_driver.py`](../tests/test_decisions_union_merge_driver.py),
  proves the driver is actually IN EFFECT — it builds two real diverging commits that each append a
  different entry, runs an actual `git merge`, and asserts a clean result with both entries and no
  conflict markers — rather than only grepping `.gitattributes` for the string, which would pass
  vacuously on a typo'd or unrecognized driver name. This does **not** solve axis 2 of the parent
  epic (`lode-4jtc`) — the lookup/retrieval cost of a large flat file — which moved to its own epic;
  this ticket is scoped to the landing-conflict axis only. **The new failure mode this introduces:** a
  union merge silently accepts both sides with nothing flagging the combination for human review —
  correct, and the entire point, for an ordinary append-only log, but two branches appending
  *contradictory* entries about the same decision will both survive with nothing catching it.
  Accepted deliberately as cheaper than the append-at-EOF conflict rate this replaces. The same
  mechanism has a second, sharper edge worth naming (noted at technical review): union resolves an
  overlap by keeping BOTH sides, so if two branches ever edit the *same* pre-existing region — which
  this file's append-only rule forbids, but which the correction-marker convention does occasionally
  license — the merged result silently carries both variants of that region, duplicated. Nothing
  catches it: `check-decisions-no-silent-rewrite.sh` fires only on a line *disappearing*, and
  duplication removes nothing. The mitigation is the append-only rule itself, not a gate.
  - **Update (lode-tikr, 2026-11-21, maintainer):** the union driver has a third failure mode. A
    marker appended to the file's LAST entry is detached from it when another branch lands an EOF
    append first: both sides add lines at the same position, union keeps both, and the marker ends
    up after the other branch's lines. It has happened once: `lode-1pnt`'s two `##` sections landed
    between the `lode-vlok` entry and `lode-ucpu`'s Update. Nothing catches it: the branch is
    correct in isolation, and the two checks named above test removal and shape, not position.
    Accepted without a gate. A post-merge test was rejected because it would catch one shape only,
    a marker stranded under a `##` heading; when the other branch's append is another bullet entry,
    the marker silently reads as that entry's. The mitigation is a by-hand step in the merging
    stages (`/land`'s batch merge and the `coding` rebase pickup): after any merge that brings an
    Update marker into this file, confirm it still follows the entry it names. Decision only: the
    step is `lode-l8b7`'s, and until it lands neither stage's instruction file carries it.
    - **Which marker moves** (technical review, `git merge-tree` run in both directions on
      `land/lode-tikr` and `land/lode-w18a.11`): union writes the receiving side's lines first, then
      the incoming side's. So a marker is detached only when it is on the incoming side and the EOF
      append is on the receiving side: at `/land`, a branch's marker merged into a trunk that
      already has the append; in a rebase pickup, trunk's marker merged into a branch that holds
      the append. With the sides swapped the marker stays on its entry.
  - **Update (lode-w7gp, 2026-11-21, maintainer):** a second mitigation is ruled for the third
    failure mode: `/land` is to merge a marker-adding branch ahead of the rest of its batch (build:
    `lode-g78l`). As ruled it covers same-batch collisions only, and review traced same-batch
    shapes it also misses. The by-hand step stays. Ruling, limit and trace: the `##` entry
    "(decided, lode-w7gp)" below.

- **Recording the rejected alternatives, the non-impact and the ours-side-only caveat for the union
  merge driver (`lode-fp9l`, 2026-08-09).** Follow-up to the entry directly above (`lode-4jtc.1`),
  which landed as-is by maintainer decision (`/land` exit (a), 2026-08-09) with its RECORDING
  acceptance criteria short. This entry closes that gap; it makes no functional change to the driver,
  the `.gitattributes` rule, or the gate test.

  **Rejected candidates**, sourced from the `/challenge` of the parent epic (`lode-4jtc`), which is
  where the lettered candidate list lives (it was never copied into `lode-4jtc.1`'s own ticket text —
  the earlier entry's silence on this was the ticket's omission, not the build's):
    - **(a) One file per decision.** Rejected: carries a migration, and the migration's cost input
      was understated by 2x — the epic's own reference audit said "~31 scripts/tests/noxfile
      reference [decisions.md]"; the actual measured count on `/challenge` was 66.
    - **(b) Chronological sharding** (splitting the log into dated shard files). Rejected for the
      same understated migration cost as (a), and additionally: sharding only *reduces* the
      probability that two concurrent branches collide on the same shard — it does not remove the
      collision by construction the way a union merge driver does.
    - **(c) Union merge driver.** ACCEPTED — the mechanism `lode-4jtc.1` built. Scoped to axis 1
      (the write-concurrency/landing-conflict cost) only: **candidate (c) does not solve axis 2** of
      the parent epic (`lode-4jtc`), the lookup/retrieval cost of a large flat file, which moved to
      its own epic `lode-t6o1` — entirely unblocked by and unrelated to this candidate.
    - **(d) Dogfood lode's own retrieval/embedding pipeline as the lookup index for axis 2** (an
      axis-2 candidate, listed for completeness; the axis-2 epic rejected it for the same reason).
      Rejected on a circular dependency: "what did we decide about retrieval" must stay answerable
      while retrieval itself is mid-refactor or broken.
    - **(e) Do nothing.** Rejected on the measured trend: the conflict rate on this file tripled from
      15% (July) to 48% (first nine days of August), on two inputs — file size and `/land`
      parallelism — that both only grow.

  **The `.gitattributes` pointer.** The header comment `.gitattributes` carries (added by
  `lode-4jtc.1`) reads "Rationale, measurements, rejected alternatives and the accepted failure mode:
  docs/decisions.md, search `lode-4jtc.1`" — at the time it was written, no rejected-alternatives
  content existed under that search term. The rejected-candidates list above, appended to the
  `lode-4jtc.1` entry's own search anchor, makes that pointer resolve to real content. The pointer
  itself is unchanged — it was correct in intent, just early; nothing needed deleting.

  **The 66-file non-impact, re-confirmed against the tree as it stands now (`lode-fp9l`,
  2026-08-09).** `lode-4jtc.1`'s branch diff was exactly 3 files — `.gitattributes`,
  `docs/decisions.md`, `tests/test_decisions_union_merge_driver.py` — and it changed neither the
  path nor the shape of `docs/decisions.md`, so not one referencing file needed updating. Read
  `lode-4jtc.1`'s "zero of the 66 referencing files touched" as *no reference needed changing*,
  **not** as *the diff avoided the referencing set*: 2 of those 3 files do themselves contain the
  string `docs/decisions.md` — the log itself, and the gate test that branch added. Re-measured now
  with a plain recursive grep for the literal string `docs/decisions.md` across `.py`/`.sh`/`.md`
  files (repo root, excluding `.git`, `venv`, and `.claude/worktrees`): **65 files** contain the
  string, of which **1 is `docs/decisions.md` itself** — so **64 files** reference it externally.
  The `/challenge`-era figure was 66 (45 `.py`/`.sh` + 21 `.md`); the same split now is 48 + 17.
  Deliberately not force-matched: the gap is organic churn over the intervening tickets, and the
  older 66 was a raw file count that would have included `docs/decisions.md` itself — so its
  comparable modern figure is the 65, not the 64. Either way the finding holds: this entry's own
  diff (this file only) touches none of the 64.

  **Why the marker-gate cross-check was not re-run (`lode-4jtc.1`'s AC3).** This is accepted
  reasoning carried over from `lode-4jtc.1`'s own record, not a verification performed by this
  ticket: a union merge operates at hunk granularity — it emits the "ours" block, then the "theirs"
  block, with no interleaving — so a supersession marker (a `**Update (<id>[, <date>])**` line) can
  never be split across the two sides of a merge. `tests/test_decisions_supersession_markers.py`
  scans for marker shape within a single contiguous block of text; a union merge cannot produce a
  malformed marker that this test would newly catch, because it cannot produce a split marker at
  all. This is the identical reasoning that makes
  [`scripts/check-decisions-no-silent-rewrite.sh`](../scripts/check-decisions-no-silent-rewrite.sh)
  structurally incapable of failing under a union merge (that gate fires only when a pre-existing
  line *disappears*, and a union merge cannot remove a line) — both gates are immune for the same
  structural reason.

  **The ours-side-only caveat — operationally load-bearing for the *next* union-merge path, not just
  this one.** Measured 2026-08-09 on git 2.43.0: the `merge=union` driver only takes effect when
  `.gitattributes` declaring it is present on the **OURS** side of the merge. With a base that lacks
  `.gitattributes`, a branch that adds `.gitattributes` (declaring the driver) and also appends
  content, merging against a trunk that appended independently — both `git merge-tree` and a real
  `git merge` **CONFLICT**, with markers, exactly as if no driver existed. This is why landing
  `lode-4jtc.1` itself was a one-shot exception: it hit this conflict on its own way in (trunk had no
  root `.gitattributes` at all before it), and every merge *after* `lode-4jtc.1` landed gets the
  driver's benefit, because from then on `.gitattributes` is present on `trunk` — the OURS side of
  every subsequent merge. **Anyone adding a new `merge=union` path for a different file will hit this
  same one-shot conflict on the introducing branch** — the branch that adds the new
  `.gitattributes` line does not itself benefit from the very rule it introduces; only merges after
  it lands do.

  **Withdrawal of `lode-4jtc.1`'s escalation-note "SEPARATE INCIDENTAL FINDING."** That note claimed
  `git merge-tree`-style dry-run prechecks (as used by `/land`'s 2b cheap precheck,
  [`scripts/merge-precheck.sh`](../scripts/merge-precheck.sh)) do **not** honour `.gitattributes`
  merge drivers, and proposed filing it as a follow-up ticket. **This claim is FALSE and must not be
  filed.** Measured 2026-08-09 on git 2.43.0: `git merge-tree --write-tree` **does** honour
  `.gitattributes` merge drivers — a throwaway repo with `docs/decisions.md merge=union` declared in
  the merge base, and two divergent appends on either side, produced a clean (exit 0) `merge-tree`
  result with both appends present and no conflict markers. This is by design and not
  version-fragile: `merge-tree` runs on `merge-ort`, and `merge-ort` in current upstream master
  (2.52) carries `initialize_attr_index()`, which synthesizes a fake index containing only attribute
  information from the `.gitattributes` blobs present in the merge trees, precisely so `ll_merge()`
  can dispatch merge drivers with no working tree required. The `git-merge-tree` man page's silence
  on this is a documentation gap in git itself, not a caveat that applies to lode. No change is
  needed to `scripts/merge-precheck.sh`.
  **Update (`lode-1fzq`, 2026-08-09, HUMAN DECISION) — the tooling lives in `scripts/`, not
  `src/lode/`.** Neither the entry above nor the epic's Design field named a directory:
  "standalone"/"independent" were said about the *mechanism* (stdlib `sqlite3`, not lode's
  embedding/FTS pipeline) and about import dependency, never about filesystem placement, so
  `lode-t6o1.1`'s initial `src/lode/docs_index_chunker.py` violated nothing decided — it defaulted
  into a gap. Decided now, before `lode-t6o1.2` imports the chunker and the move gets expensive.
  The chunker moves to `scripts/docs_index_chunker.py`; `lode-t6o1.2`/`.3` build there, and
  `tests/test_docs_index_chunker.py` loads it via `conftest.load_module_from_path`, exactly as
  `tests/test_check_links.py` and `tests/test_check_docstring_refs.py` already do.

  **Why, in order of weight.** (1) The counter-position — `src/lode/` makes the tool
  pip-installable, so agents on other machines get it without a repo checkout — does not survive:
  the tool indexes `docs/*.md` **from the checkout**, so with no checkout there is nothing to
  index and the installed module is inert. It was the only argument for `src/lode/`. (2) Exact
  repo precedent: `scripts/check_links.py` and `scripts/check_docstring_refs.py` are Typer CLIs
  that read this repo's own files, are driven from `noxfile.py`, and are tested from `tests/` —
  and `lode-t6o1.5` wires this tool into [`CLAUDE.md`](../CLAUDE.md) as an agent workflow step,
  the same category. (3) `src/lode/` is the shipped product package
  (`[project.scripts] lode = lode.cli:app`), so placing it there installs a chunker for *this
  repo's* `docs/` into every consumer's site-packages, adjacent to `src/lode/chunking.py`, lode's
  real chunker for user notes — two chunking modules in one package, one of them dead weight for
  every consumer. (4) The independence constraint gains **structural** backing rather than resting
  on review discipline: from `src/lode/` an accidental `from .retrieval import ...` is one line
  away and near-invisible in review; from `scripts/` it is a package-boundary crossing.

  Recorded so `lode-t6o1.2`/`.3`/`.4`/`.5` do not re-litigate placement.

- **2026-08-09 — IMPLEMENTED (`lode-9594`): `AnthropicProvider.run_tool_turns` now logs each
  completed run's total output-token spend, purely observational, no new config knob.** Filed to
  give `lode-csl2`'s deferral trigger — "do not build until a human un-defers this with evidence of
  real cost pressure" — something that can actually fire. The completed run logs (`INFO`,
  `lode.llm_provider`'s logger) the sum of `usage.output_tokens` across the free-turn loop and the
  unconditional final forced-schema turn, alongside the `(max_tool_turns + 1) x max_tokens`
  worst-case bound from the `lode-3dh1` decision above, so the GAP between real spend and the bound
  is readable without arithmetic and without a second lookup. **Chose observational-only, no
  `docs/configuration.md` row:** a log line is the whole ask — comparing several runs' log output is
  enough to judge the gap, and a knob here would be exactly the "telemetry subsystem nobody asked
  for" `lode-9594`'s own text warns against (citing `lode-m73d`'s reverted per-run JSON store as the
  cautionary precedent). Never blocks or fails a run, but deliberately NOT by swallowing
  accumulator exceptions — a silently-undercounting accumulator would be worse than no measurement,
  since the whole point is to be trusted evidence. Instead the per-turn read goes through a total
  function (`_output_tokens`: absent or non-int `usage.output_tokens` contributes 0, nothing can
  raise), which also keeps the running total an `int` so the `INFO` call itself cannot fail on
  formatting either — so there is no `try`/`except` on this path at all. **Anthropic
  `run_tool_turns`-only BY CONSTRUCTION, not by oversight:** `structured_call` and
  `OpenAIProvider` also spend tokens, but neither has a multi-turn bound to compare a total
  against, and measuring them would need exactly the per-call aggregator this ticket rules out.
  Full implementation: `src/lode/llm_provider.py` (`run_tool_turns`, plus `_forced_schema_turn`
  now returning `(parsed, output_tokens)` so the final turn's spend folds in without a callback).

- **2026-08-12 — RECONFIRMED (`lode-fhql.1`, maintainer decision): the PyPI `lode` name collision is
  INERT, because lode does not publish to PyPI.** Filed because the `lode-fhql` brand epic was
  scoped on the opposite premise and had built its whole critical path on it. `pyproject.toml`'s
  `[project] name = "lode"` collides with an unrelated project already holding that name on PyPI, so
  `pip install lode` installs something else. The epic recorded that as a *blocking constraint* —
  "lode therefore cannot publish under that name" — and made a P0 human keep-or-rename decision the
  root blocker of all eleven of its children. That premise was already refuted by
  [release.md](release.md)'s **Non-goals** section, owner-confirmed 2026-07-07: *"No PyPI releases.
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
  [onboarding.md](onboarding.md) must show an install path a new user can actually run and must not
  imply `pip install lode` works, since that command installs a different project
  (`lode-fhql.2`). **Recorded here rather than left in bd** because the epic's original framing was
  persuasive enough to survive a filing pass unchallenged, and the next reader who notices the
  collision will reach for the same wrong conclusion without this. Reopen only if a decision puts
  PyPI back in scope — which would also mean amending [release.md](release.md)'s Non-goals, not
  quietly contradicting it. **Update (`lode-fhql.16`/`lode-w3wt`, 2026-08-14): superseded on the
  packaging axis only** — see the entry immediately below. The no-PyPI-now position, the brand
  staying `lode`, and the collision being inert *for publishing* all still hold exactly as stated
  above; what changed is a decision to hedge the distribution name anyway, in case that no-PyPI
  position is ever revisited.

- **2026-08-14 — DECIDED (`lode-fhql.1`/`lode-fhql.16`/`lode-w3wt`, maintainer decision): hedge the
  PyPI collision by renaming the distribution name to `lode-kb`, brand and CLI unchanged.**
  Revisits the 2026-08-12 entry immediately above, which left `pyproject.toml` alone on the
  reasoning that the collision is inert while lode never publishes to PyPI. **Evidence
  (2026-08-13):** PyPI's `lode` is `kragniz/lode` v0.3.0 — `pip install lode` installs that
  unrelated project, not this one; confirmed no `twine`/`pypa/gh-action-pypi-publish` anywhere in
  `.github/`, `noxfile.py`, or `scripts/`, so the no-PyPI-now position from
  [release.md](release.md)'s **Non-goals** (owner-confirmed 2026-07-07) is reaffirmed, not
  reversed. **Decision:** keep the `lode` brand, repo name, CLI command, and import package exactly
  as they are; change only `pyproject.toml`'s `[project].name` to `lode-kb` (the distribution /
  packaging-metadata name — what `pip install`, PyPI, and `importlib.metadata.version()` key off).
  **Alternates checked, all unregistered on PyPI as of 2026-08-13:** `lode-kb`, `lodekb`,
  `lode-notes`, `lode-cli`, `getlode`; `lode-kb` was picked as the clearest, most literal hedge
  ("lode knowledge base"). **Caveat:** renaming `pyproject.toml` reserves nothing on PyPI —
  namespaces are only claimed by actually publishing, and placeholder-squatting a name nobody
  intends to fill violates PyPI policy, so this is *purely* a local label change that keeps a
  future real publish from being blocked by the collision, not a registration act. **Deliberately
  skipped:** the full PEP 541 (PyPI name-dispute policy)/USPTO trademark/domain-availability audit
  that `lode-fhql.1` was originally scoped to run — moot while lode is inert on every registry that
  audit would matter for; `lode-fhql.1` stays demoted to P3 informational, its trademark/search-
  collision findings feeding the brand brief only. **What changed in the tree:**
  `pyproject.toml`'s `name`, `src/lode/__init__.py`'s `importlib.metadata.version()` lookup key,
  `requirements.lock`'s self-reference annotations (regenerated via
  `scripts/compile-lock.sh`, not hand-edited — `docs/stack.md#dependency-locking-lode-g2741`), and
  the `pip install lode-*.whl` wheel-glob examples in `README.md`/`docs/index.md`/their gate test
  (setuptools normalizes `-` to `_` in wheel filenames, so the glob becomes `lode_kb-*.whl`).
  **Rebuild note:** first attempted as `lode-fhql.16`, bounced by `/land` because that branch
  renamed the distribution without regenerating `requirements.lock`, leaving `nox -s lock_currency`
  red on the merged tree; rebuilt as `lode-w3wt` with the lock regenerated as part of the same
  change. No external write performed (no PyPI, registrar, or USPTO action) — reserving the name
  happens only if and when a real publish decision is made.

- **2026-08-12 — DECIDED (`lode-fhql.8`, maintainer decision): the docs site publishes a curated
  subset, and renders Mermaid at BUILD TIME.** Two constraints settled before the generator was
  chosen, because each disqualifies otherwise-reasonable generators.
  1. **Build-time pre-render, not client-side.** `docs/` Mermaid is validated by
     `scripts/validate-mermaid.sh` against `minlag/mermaid-cli` in Docker — deliberately the parser
     GitHub renders with ([CLAUDE.md](../CLAUDE.md)). A generator that renders Mermaid *client-side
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
  rationale land in [stack.md](stack.md) when `lode-fhql.8` is built; this entry records the
  constraints that choice must satisfy.
- **User-configurable colour: open, and deliberately not a `Settings` knob (`lode-dmbc`,
  2026-08-12).** Raised while retuning the note-body markdown palette (four hardcoded `Style`s in
  `_markdown_area.py`; see [editing.md](editing.md#live-syntax-colouring--block-level-only-on-four-screens)):
  if the maintainer is hand-picking colours, should the user be able to? Left **open**, with the
  leaning **not yet**, for three reasons recorded here so the next person does not re-derive them:
  1. **There is no single styling surface to expose.** lode has *three*, and they share no code
     path: `CLI_STYLES`/`CLI_THEME` (a rich `Theme` of semantic names — `note_id`, `date`, `warn` —
     for CLI output, `lode-l38d.11`); `NOTE_BODY_SYNTAX_STYLES`/`NOTE_BODY_THEME` (a Textual
     `TextAreaTheme` keyed by *tree-sitter capture names*, `lode-lab1`); and `lode.tcss` (Textual
     CSS for widget chrome). A colour config that covered only one of them would be a lie by
     omission, and unifying all three is an epic, not a knob.
  2. **`config.Settings` is the wrong model for it.** It is `extra="forbid"` with typed,
     individually-documented behaviour knobs, threaded through the privacy/egress paths. Colour
     values validate only as "some string" — a typo would surface as a rich/Textual render-time
     failure far from the config load, and the capture-name keys are a *library-internal* grammar
     vocabulary that would become public config surface lode does not control.
  3. **The pressure that prompted it was already relieved.** The complaint was that `magenta` read
     harsh; the cause was that it sat at index 5, inside the range terminals remap to their own
     theme. Moving the palette into the 256-colour range fixed the intensity without any new
     mechanism. A user knob would have been a large answer to a problem a one-line value change
     closed.
  Tracked as **`lode-5zxt`** (status `deferred`), which carries this reasoning so the question is
  not re-opened from scratch. **Revisit when** a second, independent request arrives that a value
  change cannot satisfy — most
  likely light-background legibility (the current values are chosen for a dark terminal) or an
  accessibility need. At that point the honest first question is whether the answer is a lode
  config at all, or adopting Textual's own theme system across all three surfaces.

  **Update (lode-rapj, 2026-11-19):** the "open" status, the leaning "not yet", and "status
  `deferred`" are stale. The `lode-5zxt` entry below ("User-configurable colour, revisited") records
  the maintainer reopening and closing `lode-5zxt`, settling TUI theming as
  base-theme-plus-overrides; the CLI half followed as `lode-mk9j`. That entry answers reasons 1 and
  2 above and overrides reason 3: the revisit trigger was not met, and the maintainer reopened it
  as a preference call.

  **Update (lode-d0az7, 2026-11-28):** reason 3's cause is wrong for the TUI. Textual 8.2.8's
  `ANSIToTruecolor` filter is on under every theme whose `ansi` flag is false, which is every
  builtin theme except `ansi-dark` and `ansi-light`, and lode never sets `ansi_color` to override
  that. The filter replaces an ANSI-named colour with one from Textual's own ANSI theme before it
  is written. `lode-lab1` and `lode-dmbc` were built on that same Textual 8.2.8
  (`requirements.lock` at both commits) with no app theme set, so their harsh `magenta` (index 5)
  was Textual's `#f4005f`, not the terminal theme's choice. Under `ansi-dark` or `ansi-light`,
  selectable through `[tui.theme]` (`lode-cwyk`), the filter is off and ANSI names go to the
  terminal, so reason 3's cause does hold there. Checked headless
  under `run_test`; not checked against a real terminal driver or a terminal without truecolor,
  where the terminal's own palette may matter again. The conclusion stands: 256-colour names keep
  fixed xterm values, and the pressure was relieved by moving into that range. The CLI is not
  affected: it writes through a rich `Console`, so its ANSI names follow the terminal theme.
- **lode keeps `AGENTS.md` — does NOT drop it the way harness-export did (`lode-s9xe.9`,
  2026-08-13).** harness-export's commit `8b444b9` deleted its `template/AGENTS.md` (54 lines) and
  folded the content into `CLAUDE.md`, on the grounds that `CLAUDE.md` is imported into every
  subagent anyway. lode's `AGENTS.md` is 128 lines — 2.4x the export's — and diffing it against
  lode's `CLAUDE.md` shows it is not a Claude-only duplicate:
  1. **Real non-Claude tooling depends on it.** The file's `<!-- BEGIN BEADS CODEX SETUP -->` block
     points Codex/OpenAI-compatible agents at `.agents/skills/beads/SKILL.md` — a tracked,
     non-boilerplate file (`.agents/skills/beads/SKILL.md`,
     `.agents/skills/beads/agents/openai.yaml`) that exists in this repo for exactly that purpose.
     `CLAUDE.md` has no equivalent pointer. Deleting `AGENTS.md` orphans that setup with nothing
     telling a Codex-driven session where to look.
  2. **It is already load-bearing prose elsewhere in the docs, not a dead file.**
     [`agents-workflow.md`](agents-workflow.md) names `CLAUDE.md` and `AGENTS.md` together as
     "the hard project invariants," with an explicit precedence rule for when they disagree;
     [`onboarding.md`](onboarding.md) warns that `bd init` rewrites both files and must be reset;
     this file's own `bd-dolt-push` wrapper audit (above, `lode-bpl`) explicitly exempts
     `AGENTS.md` as "generic beads-generated quick-reference prose, not an automated call site" —
     a judgment that presupposes the file still exists. Dropping it would require rewriting three
     other docs' cross-references, not just this one.
  3. **The link gate the ticket warned about turns out not to be coupled at all.** The ticket's
     acceptance criteria singled out `scripts/check_links.py`, because harness-export's `8b444b9`
     had to touch it (alongside `README.md` and `install.sh`). Verified against this tree: lode's
     `check_links.py` names no file — it scans whatever `git ls-files` returns, and turns
     `skip_fences` on by suffix (`source.suffix == ".md"`), so `AGENTS.md` is covered generically,
     by being a tracked `.md`, not by an enumeration. A delete would therefore have needed **zero**
     scanner edit here; the precedent's coupling does not transfer. Recorded because the ticket
     asserted otherwise, and a future fold-and-delete should not go hunting for a call site that
     does not exist.
  4. **The one section of `AGENTS.md` genuinely absent from `CLAUDE.md`** — "Non-Interactive Shell
     Commands" (avoiding `cp`/`mv`/`rm`/`scp`/`ssh`/`apt-get`/`brew` hangs on aliased `-i` flags) —
     is generically useful and not in scope for this decision to duplicate; it stays where it is.
  **Decision:** keep `AGENTS.md`. No fold, no delete, no reference updates needed — the acceptance
  criteria's "record in `docs/decisions.md` why lode keeps it" branch. **Revisit if** the Codex/
  OpenAI tooling under `.agents/` is ever removed from the repo, at which point the Codex-pointer
  rationale (reason 1) no longer holds and the remaining content (the Dolt architecture blurb, the
  bd quick reference, the shell-command hygiene) could reasonably fold into `CLAUDE.md`.
  **Update (lode-ohya, 2026-08-14):** reason 4 above is superseded. `lode-s9xe.8` added a
  "Non-interactive shell commands" section to `CLAUDE.md`, leaving two normative copies, and
  `lode-ohya` settled the duplication the other way from what reason 4 assumed: `CLAUDE.md`'s copy
  is now the single normative statement (enriched with `AGENTS.md`'s NOT-form examples), and
  `AGENTS.md`'s section is a one-line pointer at it. Reasons 1-3 and the **Decision** (keep
  `AGENTS.md`) are unaffected; only "the shell-command hygiene" item in the *Revisit if* clause no
  longer names content unique to `AGENTS.md`.

- **2026-08-13 (lode-csxh) — DECISION: `/sweep` §1 excludes a dependency-blocked `human`-labeled
  ticket from `$CURRENT`/the digest/the `PushNotification`; it is surfaced report-only instead
  (§2c), and re-enters `$CURRENT` — notifying as NEW — the moment its blocking dependency
  closes.** A `human`-labeled ticket is a sign-off placeholder for an artifact a build produces
  (e.g. `lode-fhql.12`/`.13`/`.14`, each blocked on its own builder ticket). `bd human list`
  ignores dependencies entirely, so before this decision such a placeholder sat in the digest for
  the epic's whole lifetime and notified at *creation* time — well before the artifact it asks a
  human to judge actually existed. Verified 2026-08-13: dependency links are real bd `blocks`
  edges, and `bd blocked --json` returns exactly the blocked set (`lode-fhql.11`-`.14` all
  appeared; `lode-fhql.1`, which has no open deps, correctly did not).
  - **Mechanism:** `.claude/skills/sweep/SKILL.md` §1 captures `bd blocked --json`'s id set and
    subtracts it from the `$HUMAN` rows before they are persisted to `$SWEEP_TMP/human` — `bd
    human list --json` rows carry no dependency fields, so this has to be a second query and a
    join, not a single-pass filter.
  - **Constraint 1 — filter ONLY the `$HUMAN` source.** `$ESCALATED` (`land-escalated`) is never
    filtered this way — escalations are not dependency-gated, and a `land-escalated` branch is
    already actionable regardless of what else is open. `$CLOSABLE` (epics ready to close) is
    unaffected for the same reason: an epic's closability is a `parent-child` child-completion
    check, not a `blocks` dependency. Only `$HUMAN` sign-off placeholders are gated on an artifact
    that doesn't exist yet.
  - **Constraint 2 — no new silence.** The tickets `bd blocked` subtracts out of `$HUMAN` are
    listed unconditionally, every pass, in a new report-only section — `.claude/skills/sweep/SKILL.md`
    §2c, "Blocked human tickets" — on the exact same contract §2a (`deferred`) and §2b (stranded
    `in_progress`) already establish for *rendering* — with two deliberate exceptions on the
    *collection* half, both recorded at `.claude/skills/sweep/SKILL.md`'s shared-contract section:
    §2c issues no query of its own (§1's single `bd blocked` call is its data, so the two halves
    of the partition cannot disagree), and its failure is therefore not isolated to the section
    (see Constraint 3). The rendering half it shares exactly: its own `$SWEEP_TMP` scratch file (`blocked_human`), the
    `SWEEP-QUERY-ERROR` sentinel on a failed query, three-state (`missing`/`error`/`ok`) rendering
    in §8, never dedup'd, never written into the digest, never part of the push. Rationale: a
    human ticket blocked on a *deferred* dependency (parked indefinitely) would otherwise vanish
    from every surface in the system for as long as the dependency stays parked — precisely the
    silence `/sweep` exists to close, reintroduced one layer down by the fix meant to close it.
  - **Constraint 3 — failure semantics.** A failed `bd blocked` query in §1 writes
    `$SWEEP_TMP/source_query_failed` exactly like a failed `$ESCALATED`/`$HUMAN` query — it must
    NOT be read as "nothing is blocked," which would let the whole blocked set flood `$CURRENT`
    and false-notify every one of them as new the moment the query starts working again. This is
    the same "a failed query is not an empty result" principle §5's hard precondition already
    states for `$ESCALATED`/`$HUMAN`, extended to the new source. §2c's own report-only copy still
    gets its own `SWEEP-QUERY-ERROR` sentinel per the §2a/§2b contract — the two failure signals
    (suppress the rewrite; render the report row as errored) are deliberately separate mechanisms
    answering different questions, not redundant.
  - **Consequence, deliberate — notify-on-unblock:** when a blocking dependency closes, the
    now-decidable ticket is no longer in `bd blocked`'s output, so it is no longer subtracted out
    of `$HUMAN` — it enters `$CURRENT` for the *first* time (from `/sweep`'s perspective) on that
    pass, `$NEW_IDS` picks it up, and it notifies as NEW. The sign-off push therefore arrives
    exactly when the artifact it asks a human to judge exists, instead of at ticket-creation time
    when there is nothing yet to look at. This is the whole point of the change, not an
    accidental side effect of the subtraction.
  - **Checked and found not applicable:** `bd blocked --json` (`bd blocked --help`) exposes no
    `--limit` flag at all — there is nothing to pin `--limit 0` on, unlike every `bd list` call
    this skill makes. `tests/test_bd_list_limit_gate.py`'s scan surface matches only a literal
    `list` subcommand, so `bd blocked` sits outside it by construction, not by omission.
  - **Implementation:** `.claude/skills/sweep/SKILL.md` §1 (the `bd blocked` query + the
    `$HUMAN`/blocked-human partition), a new §2c (report-only, sharing the §2a/§2b contract —
    that contract's heading and prose widened to cover three sections instead of two), the
    Non-goals bullet list (a new bullet recording the exclude-but-never-hide behavior), and §8
    (a `<blocked_human>` state var, a `## Blocked human tickets` report section, and a `blocked`
    field on the one-line summary).

- **`/sweep` §8's three-state (`missing`/`error`/`ok`) read of a `$SWEEP_TMP` scratch file, not
  extracted to a script despite a third verbatim copy (`lode-48gj`, 2026-08-13).** `lode-csxh`
  added a third call site (§2c's `$SWEEP_TMP/blocked_human` read) to the pattern §2a/§2b already
  used, crossing the two-copies-are-fine line `scripts/sweep-digest-id.sh`'s own header draws
  ("logic shared by two call sites belongs in `scripts/`, never duplicated in markdown"). Judged
  in the same review that filed this ticket: `scripts/land-state-load.sh` is not a drop-in
  replacement — both of its policies `exit 1` on a missing file, which is exactly the non-fatal
  third state `lode-3oik` documents this contract needs (a missing file degrades only that
  section's §8 report line, never the pass). Using it here would mean adding a third policy
  (something like `--tri-state`/`--sentinel`) to that shared script, or standing up a new
  `scripts/sweep-report-state.sh` just for this — either a real change to a script other call
  sites depend on, or a new script for three ~6-line, already-identical blocks. **Decision:
  leave the three copies as documented duplication for now.** `tests/test_sweep_state_load.py`
  was extended (in the `lode-csxh` review) to pin all three sites equally, so the copies stay
  guarded against silent drift even unextracted. Revisit if a fourth call site appears — that
  would be the point three genuinely stops being "fine, and guarded" and starts paying for its
  own script.

- **`worktree-gc-sweep.sh` backstop 3's narrower capture predicate is correct-by-design, not a bug
  (`lode-2132`, 2026-08-14).** `lode-0867` unified backstop 3's BASE REF at a `trunk` literal but
  deliberately left its capture PREDICATE narrower than `scripts/worktree-gc-classify.sh`'s:
  the classifier captures a branch as reclaimed if it is an ancestor of `trunk` **OR** of the
  branch's own `origin/<branch>` (the widened `lode-amif` test), while backstop 3 uses only
  `git branch --merged trunk` — no `origin/` arm. Left open at the time: does that gap leak a
  `worktree-agent-*` ref that the main worktree sweep reclaims as a worktree but backstop 3 keeps
  as a ref forever?

  **Decided: (b) — the narrower predicate is correct-by-design for bare `worktree-agent-*` refs;
  no code change.** Verified against the code and origin: backstop 3 scans only
  `refs/heads/worktree-agent-*` (`worktree-gc-sweep.sh`); the classifier's widened arm tests
  `origin/${br%%--*}`, i.e. `origin/worktree-agent-*` for this namespace; and builder branches
  are never pushed under that name (`lode-yrtu`; `git ls-remote origin
  'refs/heads/worktree-agent-*'` returns zero refs — builder content reaches origin as `land/*`,
  a different name neither predicate examines). So the leak this ticket worried about — a bare
  `worktree-agent-*` ref captured only on `origin/` — requires a remote ref the pipeline never
  creates. The classifier's `origin/` arm exists for `land/`-branched reviewer/rebase-pickup
  worktrees, a namespace backstop 3 deliberately does not touch. Widening a `branch -D` to close
  an unreachable leak would only add destructive surface for no benefit.

  Residual, accepted: a hand-pushed `worktree-agent-*` branch would leave its bare ref kept
  forever after the worktree is reclaimed — a *kept* ref, recoverable, failing safe in the
  direction a delete arm should. `scripts/worktree-gc-sweep.sh` already states this divergence
  plainly: the header (near the BASE REF paragraph) names it and cites `lode-2132`, and the inline
  backstop-3 comment flags the narrower predicate as deliberate and points back at the header. No
  comment or code change was needed.

- Update (lode-887o, 2026-08-14): nox -s tests now applies two marker filters (-m 'not serial' 
  -n 8, then -m serial -n 0) — an exhaustive partition, so lode-pql's intent (nothing is excluded
  before trunk) is preserved; every test still runs exactly once.

- **`/sweep` §8's report ends with the full "actionable now" list every pass, not just the delta
  (`lode-8xl2`, 2026-08-14, amended same day).** The original ask was a `## Human-decision queue`
  section right after the one-line summary, listing every `$CURRENT` row (including `deferred`
  ones, annotated `(deferred)`). The maintainer amended it mid-build to `## Actionable now`,
  moved to the **end** of the report (after §2a/§2b/§2c and after the `NEW HUMAN-DECISION ITEMS`
  block), and narrowed its source to **exclude** any row whose status is `deferred` outright — no
  `(deferred)` annotation, since a deferred row already has a home in §2a's unchanged "Deferred
  (surfaced, not reviewed)" section. The maintainer accepted the repetition-under-`/loop` trade-off
  knowingly, twice: once for the section existing at all (the report at the transcript is what a
  human actually reads, and the decidable queue must be visible there without a `bd show`), and
  again for the deliberate double-listing with `NEW HUMAN-DECISION ITEMS` (a row can be both new
  this pass and still decidable now — "what's new" and "what's decidable now" answer different
  questions, the same shape as the already-decided §2a/new-items overlap, `lode-o7ai`).
  Report-only throughout both versions of the spec: no digest-body change (§6), no `$NEW_IDS`
  computation change (§5), no push-eligibility change (§7 — the push still covers only
  `$SWEEP_TMP/push_ids`), no dedup state of its own. Implementation:
  `.claude/skills/sweep/SKILL.md` §8 (`$ACTIONABLE_NOW`, computed from `$SWEEP_TMP/current` with a
  `$4 == "deferred"` awk exclusion), the report-format block (section moved to last position), the
  "Stop and report" section, and the skill's frontmatter `description`.

- **No mechanical corpus scan for "every script-running subprocess in tests/ must pass an
  explicit `cwd`" (`lode-6hl9`, 2026-08-14).** `lode-6hl9`'s own text raised the question, citing
  `tests/test_gate_lib.py`'s discovery-based sweeps (`lode-090f`/`lode-bss5`) as the shape such a
  scan could take: walk `tests/*.py` for `subprocess.run`/`subprocess.Popen` call sites that
  invoke a tracked `scripts/*.sh`, and fail any that omit `cwd=` or default it to something other
  than a throwaway fixture path.

  **Decided: don't build it now.** The two concrete instances this ticket found
  (`tests/conftest.py`'s `run_block()` and `tests/test_worktree_gc_sweep.py`'s `_sweep()`
  helper) are fixed directly instead — both now take a **required, keyword-only `cwd` with no
  default**, so a caller that used to inherit an implicit live-checkout cwd is now a
  `TypeError` at collection time until it makes its own explicit choice. That closes the actual
  defect class (an implicit default silently resolving to `_CHECKOUT_ROOT`/the real repo) without
  new scanning machinery: a required parameter with no fallback is enforced by Python's own call
  syntax, not by a corpus sweep that has to keep pace with every new test helper shape.

  A `test_gate_lib.py`-shaped scan is heavier than this ticket's yield justifies: `gate-lib.sh`'s
  sweeps exist because that library has many independent consumers under `scripts/*.sh`, sourced
  in a mechanically recognizable way (`. "$(dirname "$0")/gate-lib.sh"`), so *discovering* the
  consumer set at runtime is the whole point (a hard-coded list rots the moment a consumer is
  added and nobody remembers the sixth test). A "does this subprocess call pass cwd" scan has no
  comparably crisp anchor: `subprocess.run`/`subprocess.Popen` call shapes vary per test file (see
  `tests/test_land_lock.py`'s own separate `_run_block`, deliberately written to a throwaway repo
  rather than sharing `conftest.py`'s helper), so telling "runs a tracked script against a
  meaningful cwd" apart from "runs an arbitrary subprocess for an unrelated reason" would need
  per-call-site judgment a mechanical AST/regex sweep can't reliably make — a scan built to that
  spec would either miss real cases (too narrow a pattern) or flag unrelated subprocess calls
  (too broad), neither of which beats the required-keyword-argument fix already in place for the
  two instances found.

  **Revisit if a third instance of this exact shape turns up** — an optional-`cwd`-defaulting-to-
  the-live-checkout parameter on some other test helper — the same "three strikes" bar
  `worktree-gc-sweep.sh`'s doc-duplication decision above uses. Two fixed instances plus a clear,
  mechanical fix (required kwarg, no default) is "fine, and guarded" for now; a third would be the
  point a shared lint rule (e.g. a `flake8`/`ruff` custom check, or a narrower corpus scan scoped
  to exactly `cwd: Path | None = None` parameters in `tests/*.py`) starts paying for itself.
- **`scripts/land-replay.sh`'s per-branch gate: mid-loop non-verdict `nox` exits, and the
  reformat-commit gap (`lode-lmu9`, 2026-08-14).** Discovered technically reviewing `lode-s9xe.13`
  (the isolation-replay extraction), two hazards inherited faithfully from
  `.claude/skills/land/SKILL.md` Section 3's fenced isolation-replay loop this script ports — a
  pre-existing `/land` defect the extraction made legible, not a regression the port introduced.
  Both decided the same direction as `nox -s lock_currency`'s existing 0/1/2 triage
  (`lode-jhry`) — no new contract, just applying the one the file already lives under everywhere
  else in the same loop:
  1. **A mid-loop non-verdict `nox -t fix` / `nox -s tests` exit (127/126/128+n) is a machine
     fault, not that branch's verdict.** The per-branch gate previously read
     `if ! nox -t fix || ! nox -s tests; then bounce "$id"; fi` — collapsing both commands' exit
     codes into one boolean, so *any* nonzero (nox falling off PATH mid-run, a signal) bounced
     whichever branch happened to be merged at the time, deleting a reviewed branch and
     superseding its ticket for something that was never its fault. Fixed by checking each
     command separately via `gate-lib.sh`'s existing `escalate_unless_content` (the same
     partition `nox -s lock_currency`'s baseline and mid-loop arms already use): exit 1 is the
     only content verdict either command has; anything else stops the whole replay
     (`gate_could_not_run`, exit 2), never bounces.
  2. **A `nox -t fix` reformat on the LANDED path is folded into the merge commit via
     `git commit --amend --no-edit`, not left uncommitted.** SKILL.md's own combined re-gate
     (Section 3, pre-isolation) and Section 4 both commit a reformat explicitly; this loop's
     per-branch gate did not, so a reformat left the working tree dirty for the *next*
     iteration's `git merge` (inside `land-merge-one.sh`), which most likely machine-faults
     against a dirty tree — silently stopping the whole replay. The BOUNCED path never surfaced
     this because `git reset --hard HEAD~1` cleans it along with everything else. Amending (not a
     separate commit) keeps the property a later bounce's single `git reset --hard HEAD~1` relies
     on: one commit per landed id, so backing it out discards the reformat with it. Staging
     mirrors SKILL.md Section 4's own rule — only the explicit paths `git diff` names, excluding
     `.beads/*`, never `-A` (CLAUDE.md's workflow gotchas).

  No SKILL.md prose changed — its fenced isolation-replay loop already reads as pseudocode this
  script implements, and neither hazard was spelled out in that prose to begin with (the fenced
  block's `nox -t fix && nox -s tests && nox -s lock_currency` combined re-gate, a different code
  path from this per-branch loop, already has its own SKILL.md commit-the-reformat handling in
  Section 4). Tests: `tests/test_land_replay.py`'s
  `test_mid_loop_nonverdict_nox_exit_stops_the_pass_without_bouncing` (parametrized over both
  gates), `test_a_branch_that_fails_a_nox_gate_is_bounced_and_backed_out` (likewise — the exit-1
  content verdict each arm still owns), and `test_landed_reformat_is_committed_as_part_of_the_merge`.

  **Not fixed here, filed as its own ticket:** `nox -t fix` is now an attributing per-branch gate
  but is still absent from the up-front baseline block (which runs `nox -s tests` and
  `nox -s lock_currency` on bare `--base-ref`), so a `fix` red on trunk itself would bounce
  whichever branch merged first. Pre-existing — the old collapsed boolean had the same hole — and
  baselining it is not a one-liner, because a baseline `nox -t fix` that reformats the base tree
  reintroduces hazard 2 above before any merge. See `lode-mps0`.
- **`scripts/land-replay.sh`'s baseline `nox -t fix` gate: a dirty-tree reformat on bare
  `--base-ref` is `gate_could_not_run`, never committed invisibly or discarded (`lode-mps0`,
  2026-08-14).** Closes the gap the `lode-lmu9` entry above deliberately left open. Three options
  were on the table for what a baseline `nox -t fix` does when it reformats the bare base tree
  (`noxfile.py`'s `fix` session runs `ruff format .` unconditionally before `ruff check --fix .`,
  so it can leave the tree dirty even on exit 0, independent of whether `--fix` itself found any
  unfixable violations):

  1. **Commit the reformat to the local base ref** and let the replay path land it under no
     branch's name. Rejected: this loop's whole contract is that every `LANDED` line names the id
     whose branch produced it — a commit with no accepted-set id behind it breaks that contract
     silently, and buries a real trunk-formatting fact inside a replay run instead of surfacing it
     as what it is: a fact about `trunk` itself, unrelated to any branch in this pass.
  2. **`git reset --hard` it away.** Rejected: if the reformat is a genuine fix trunk needs (ruff's
     pinned version changed, a rule tightened, whatever), silently discarding it hides that fact
     with nothing left even *hinting* at it — worse than committing it invisibly, because there
     isn't even a commit a human could later notice and puzzle over.
  3. **`gate_could_not_run` on a dirty (or red) baseline tree, chosen.** Matches the baseline
     block's existing invariant for `nox -s tests` and `nox -s lock_currency` immediately
     alongside it: a baseline failure is never a branch's fault, so the pass stops rather than
     landing or discarding anything, and a human deals with `trunk`'s own formatting directly (a
     plain, direct `nox -t fix` + commit to `trunk`, outside this loop entirely). The tree check
     (`git diff --name-only -- . ':!.beads'` — the same idiom the per-branch reformat-commit step
     two paragraphs below already uses) is necessary *in addition to* the exit-code check: a green
     `nox -t fix` (exit 0) can still leave the tree dirty, and the exit code alone would miss
     exactly the reformat-only case this decision is about. Costs nothing but a delayed pass — the
     one thing every baseline gate-could-not-run already costs.

  Implemented as two baseline checks, `nox -t fix`'s own exit code and then `git diff --name-only`
  against the reset tree, both `gate_could_not_run` on failure, run first in the baseline block
  (ahead of `nox -s tests`, mirroring the per-branch gate's own `fix`-then-`tests` order).
  Tests: `tests/test_land_replay.py::test_baseline_failure_stops_before_merging_anything`, cases
  `fix-red` and `fix-reformat` (parametrized alongside the pre-existing `tests-red` case).
- **`scripts/land-merge-batch.sh` and `scripts/land-replay.sh` stay two scripts, not unified into
  one shared loop (`lode-fdod`, 2026-08-14).** Discovered while technically reviewing
  `lode-s9xe.13`: the extraction that moved `/land`'s two merge loops from markdown fences into
  scripts kept ~80 lines byte-identical across the two files — arg parsing, the `grep -qxF`
  stale-membership re-check with its 0/1/else partition, the `if CMD; then rc=0; else rc=$?; fi`
  merge-dispatch idiom, and the CONFLICT/machine-fault arms. **Decided: no, deliberately leave the
  duplication.** Two reasons, both practical rather than architectural:

  1. **The loops' verdict sets genuinely differ and are not interchangeable.**
     `land-merge-batch.sh` classifies LANDED/CONFLICT/HELD and runs no gates at all (the caller
     re-gates the combined result once); `land-replay.sh` classifies
     LANDED/CONFLICT/BOUNCED/HELD, runs baseline gates before touching anything, and gates *after
     every single merge* — the entire reason it exists (a combined re-gate can be green with two
     branches each clean in isolation; only per-branch gating on an otherwise-untouched checkout
     finds the culprit). A shared loop body would need its own branchy "does this caller gate
     per-iteration" parameter threaded through the CONFLICT/dispatch arms — the sketch in this
     ticket's description (an optional per-branch gate hook plus reset-on-red in the batch script)
     is plausible, but it turns two straightforward, independently-readable loops over
     `/land`'s most destructive code path (`git reset --hard`, real merges onto the checkout that
     ships) into one script with a conditional gating mode, at exactly the place where a
     misread of "which mode am I in" is hardest to catch and most expensive to get wrong.
  2. **The actually-shared, reused-by-both logic is already extracted.** `land-merge-one.sh`,
     `drop-from-accepted.sh`, `land-state-load.sh`, and `gate-lib.sh` are the parts both loops
     call rather than duplicate — SKILL.md's own prose already pointed at these as the shared
     surface. What remains duplicated is loop *scaffolding* around genuinely different behavior,
     not shared logic that was merely copy-pasted.

  What the ticket actually asked for closing the gap on — "nothing tests that the two loops stay
  the same shape, and the replay copy is the one whose drift nobody notices because it only runs
  on the red path" — is real and worth fixing without the restructuring risk above:
  `tests/test_land_loops_shared_idioms.py` now pins the shared idioms (the grep re-check block and
  the `if CMD; then rc=0; else rc=$?; fi` dispatch guard) byte-for-byte equal between the two
  scripts, so an edit to one that silently drifts from the other now fails `nox -s tests` instead
  of only being caught by someone reading both files side by side. A test pin rather than the
  repo's usual move of extracting the shared bytes into a `gate-lib.sh`-style sourced function,
  because the stale-membership idiom's whole payload is a `continue` against the *caller's* loop —
  a construct that cannot move into a shell function without depending on bash's
  continue-through-a-function-frame behavior, inside `/land`'s most destructive path. The
  merge-dispatch idiom could be extracted alone, but on its own that leaves the more dangerous of
  the two idioms un-enforced and adds a second sharing mechanism to reason about. The pin's known
  cost: it matches leading whitespace, so a reindent of either loop body fails the test with no
  logic change — loud and mechanical to fix, never a silent miss. If a third such loop ever
  appears, or the two loops' verdict sets converge, that would be the point to revisit unification
  — the same "three genuinely stops being fine and unextracted" trigger this file uses elsewhere.

- **User-configurable colour, revisited: TUI theming settled as base-theme-plus-overrides
  (`lode-5zxt` closed, 2026-08-17).** Appends to the `lode-dmbc` entry above (2026-08-12), which
  deliberately deferred this. The recorded revisit trigger — a second, independent request a value
  change cannot satisfy — was **not met**; the maintainer reopened it as a preference call, accepted
  knowingly because inspection shrank the problem: `lode.tcss` already styles chrome *exclusively*
  through Textual theme variables (`$primary`, `$panel`, `$accent`, …), so the only hardcoded TUI
  colour surface is the five-entry `NOTE_BODY_SYNTAX_STYLES` dict in `_markdown_area.py`, and
  Textual 8.x's own theme system (`Theme` / `App.register_theme`, built-in dark *and* light themes)
  feeds those same variables. The "unifying three surfaces is an epic" objection therefore no
  longer holds for the TUI half.
  The settled design (TUI first; CLI is the follow-on `lode-mk9j`):
  1. **Config shape** — a typed, `extra="forbid"` nested `[tui.theme]` section on `config.Settings`:
     `name` (base = any registered Textual theme name), `[tui.theme.colors]` (overrides on the base
     theme's variables, fixed key set), and `[tui.theme.syntax]` (note-body markdown colours — a
     **closed** key set of the five capture names lode already styles, `_` for `.`, e.g.
     `heading_marker`; tree-sitter's vocabulary never becomes public surface, answering `lode-dmbc`
     objection 2b).
  2. **Precedence** — base theme name → `colors` overrides overwrite that theme's variables →
     `syntax` overrides overwrite the `NOTE_BODY_SYNTAX_STYLES` defaults. Absent section: current
     defaults, unchanged.
  3. **Validation at config load** — every value parsed in pydantic validators
     (`textual.color.Color.parse`); a typo is a config-load error naming the key, not a render-time
     failure (answering objection 2a). Values are **colour-only strings**, not full rich style
     strings — decided explicitly; widen only on request.
  4. **Export escape hatch** — `lode theme export [name]` prints the fully-resolved effective theme
     (base name, every variable, every syntax style) as ready-to-paste TOML, so users edit exported
     keys rather than typing them from memory.
  Light-background legibility — the trigger `lode-dmbc` predicted — falls out free:
  `name = "textual-light"` is a working light TUI for chrome on day one, with the five syntax
  colours adjustable via export. Implementation: `lode-cwyk` (TUI), then `lode-mk9j` (CLI rich
  `CLI_STYLES` surface, same pattern over its semantic names). The TUI-only scope is explicit in
  the section name, keeping the original "lie by omission" concern honest rather than violated.

- **`[cli.theme]` placement: resolved+applied globally in `main()`, `lode status` exempted
  (`lode-mk9j`, maintainer decision, 2026-08-18).** `lode-mk9j` (the CLI half of the `lode-dmbc`
  entry above) implemented `[cli.theme.styles]` — a typed, `extra="forbid"` `CliThemeStyles`
  mirroring `TuiThemeColors`'s shape, but validated with `rich.style.Style.parse`, not
  `textual.color.Color.parse`: `lode.cli.CLI_STYLES`'s own defaults are rich STYLE strings
  (`"bold red"`, `"dim"`, `"bold"`), not bare colours, so the TUI's colour-only validator would
  reject the very defaults this section restates. The open question was WHERE to resolve and apply
  it, given two contracts that don't obviously reconcile: this ticket's own "unknown keys / invalid
  colours fail at config load naming the key" for every command including `lode notes` (which never
  called `_resolve_settings()` before this ticket), against `lode-l38d.6`'s pre-existing "a
  malformed/unreadable `config.toml` must never take `lode status` down" survival contract
  (`tests/test_cli.py::test_status_survives_a_malformed_config_file` /
  `_an_unreadable_config_file`). A first attempt resolved settings once, unconditionally, in the
  Typer group callback (`lode.cli.main()`) for every subcommand — the only placement that reaches
  `lode notes` at all — but that broke both `status` survival tests: a bad `config.toml` now took
  `lode status` down too, before its own body ever ran.
  Three options were laid out, none clearly the builder's to pick: (1) resolve+apply globally in
  `main()`, but special-case `status` to swallow a failed resolution and skip restyling — leaves
  `status` unthemed on a bad config, inconsistent with this ticket's own fail-loud acceptance
  criterion for every other command; (2) resolve lazily, only inside commands that already call
  `_resolve_settings()` — `lode notes` would then never respect `[cli.theme]` at all, failing this
  ticket's own acceptance criterion; (3) best-effort resolve in `main()` (swallow any failure,
  fall through to each command's own settings handling) — preserves both contracts, but a
  `[cli.theme]` validation error becomes invisible from `status` and only visible from commands
  that already load settings on their own path.
  **Decided: option (1).** `lode status` is already the sanctioned, pre-existing exception to
  fail-loud config handling (`lode-l38d.6`) — extending that same exemption to cover theme
  resolution too is the existing contract winning, not a new inconsistency the way (2)/(3) each
  are: both of those break this ticket's own acceptance criteria on `lode notes` (never themed, or
  silent typos) to avoid touching `status`. **Accepted side effect, deliberate:** every subcommand
  other than `status` now fails loudly on ANY config error — not just an invalid `[cli.theme]`
  value — including one that previously never read `config.toml` at all (`lode notes` is the
  concrete example); this is an improvement (a stale/typo'd config now surfaces immediately,
  everywhere), not a regression. This extends `lode-l38d.6`'s recorded scope: that contract was
  "a broken config must never take `lode status` down"; it now additionally reads "…and `status`
  remains the ONLY command carrying that exemption — every other command's config resolution moved
  from lazy/per-command to eager/global in `main()`, and takes the same command down on failure a
  direct `_resolve_settings()` call always did."

  **Update (lode-rapj, 2026-11-19):** the exemption list is stale, in two sentences: the closing
  "`status` remains the ONLY command carrying that exemption" and the "Accepted side effect" claim
  that "every subcommand other than `status` now fails loudly on ANY config error". The `lode-jjol`
  entry below ("`lode theme` added to the `main()` config-optional exemption set") added `theme` to
  the exemption set, so `status` and `theme` both carry it, and the `lode-moq7` entry below also
  skips resolution for any subcommand's `--help`. The rest of this entry stands.

- **`--help` exempted from `[cli.theme]`'s global settings resolution (`lode-moq7`, follow-on to
  `lode-mk9j`).** The `lode-mk9j` entry above's eager-in-`main()` placement has a corollary it did
  not spell out: Typer's group callback (`main()`) runs *before* Click parses a subcommand's own
  `--help` — Click resolves and clears a subcommand's remaining args off `ctx` internally, in a
  local variable, before ever invoking the group callback — so a malformed/unreadable
  `config.toml` took down `lode notes --help` too, not just `lode notes`. `--help` never reads
  config, so requiring one to be valid was never intentional; the ticket's acceptance criteria
  offered exempting `--help` or documenting the failure as accepted scope. **Decided: exempt.**
  `main()` now also skips resolution when the invocation is asking for a subcommand's `--help`,
  detected via `sys.argv` (`_help_requested()` in `lode.cli`) — `ctx` itself carries no signal by
  the time `main()` runs, so raw argv is the only place left to look; it is exactly the same tokens
  Click's own default `args=None` resolves to. `lode status`'s existing `lode-l38d.6` exemption is
  unaffected — it was already unconditional, this just adds a second, narrower exemption ahead of
  it. Covered by `tests/test_cli.py::test_subcommand_help_survives_a_malformed_config_file` /
  `_an_unreadable_config_file`, with a control asserting a non-`--help` invocation still fails
  loudly (`test_subcommand_without_help_still_fails_loudly_on_bad_config`).

  **Update (lode-rapj, 2026-11-19):** the sentence "raw argv is the only place left to look" is
  stale. The `lode-rtcx` entry directly below ("Correction (`lode-rtcx`) to the `lode-moq7` entry
  above") shows Click's `resolve_command()` receives the subcommand's residual args before `main()`
  runs, so `_help_requested()` no longer reads `sys.argv`. The rest of this entry stands.

- **Correction (`lode-rtcx`) to the `lode-moq7` entry above's "raw argv is the only place left to
  look" sentence.** That was true of `ctx` alone at the point `main()` runs, but not of Click's
  parse machinery as a whole: `TyperGroup.resolve_command()` (typer 0.27.1, which delegates to its
  own bundled fork of Click 8.3.1's `Group.resolve_command` under `typer/_click/` -- distinct from
  the separately-installed `click` 8.4.2 package, behaviorally identical here) receives the
  subcommand's own residual args -- the
  `--help` in `lode notes --help` -- as its `args` parameter, and returns them as its third tuple
  element, BEFORE the group callback (`main()`) is ever invoked. A `_HelpAwareGroup(TyperGroup)`
  subclass, wired via `cls=` on the `typer.Typer(...)` construction, overrides `resolve_command()`
  to stash whether those residual args match `ctx.help_option_names` into `ctx.meta`; `main()`'s
  `_help_requested(ctx)` reads that stashed answer instead of sniffing process-global `sys.argv`.
  This closes the three gaps `lode-moq7`'s own ticket text (filed as `lode-rtcx`, discovered while
  reviewing `lode-moq7`) flagged as one level too shallow: `sys.argv` is process-global, so a
  programmatic/embedded invocation (`CliRunner`, the TUI) saw the HOST process's argv rather than
  the args actually passed to `invoke()`, forcing all three `lode-moq7` tests to monkeypatch
  `sys.argv` to compensate; the literal `'--help'` string hardcoded Click's help-option config
  rather than matching `ctx.help_option_names`, so a future `-h` alias (or any
  `context_settings` override) would have silently gone un-exempted; and a bare substring/token
  match was looser than the real condition (e.g. `--help` after `--`, or as an option's value,
  would also have skipped resolution). All three `lode-moq7` tests now pass with their `sys.argv`
  monkeypatches removed entirely, and the non-`--help` control
  (`test_subcommand_without_help_still_fails_loudly_on_bad_config`) is unaffected. `lode status`'s
  `lode-l38d.6` survival contract is unaffected -- it never depended on `_help_requested()` at all.

  **Update (`lode-4eyp`, 2026-11-17):** this entry is itself a backwards-pointing correction of the
  `lode-moq7` entry above it, but its Correction lead-in is not the Update lead-in shape, so the
  preamble's grep missed it. This line makes it findable; the lead-in itself stays as committed.

- **`lode theme` added to the `main()` config-optional exemption set (`lode-jjol`, 2026-08-19,
  supersedes the `lode-mk9j` entry above's "`status` remains the ONLY command carrying that
  exemption" sentence).** `lode theme export` is the escape hatch `[cli.theme]`/`[tui.theme]`
  promises for recovering from a bad theme config (`lode-dmbc`) -- but the `lode-mk9j` placement
  above made `main()`'s eager, global settings resolution fail loudly on every command except
  `status`, so a broken `config.toml` took `lode theme export` down too, before its own body ever
  ran: the one command that exists to help a user recover from exactly that config was blocked by
  it. Two-layer fix: `main()`'s `status`-only exemption is now `_CONFIG_OPTIONAL_COMMANDS: Final =
  frozenset({"status", "theme"})`, a named constant checked via `ctx.invoked_subcommand in
  _CONFIG_OPTIONAL_COMMANDS`; and `theme_export()` itself wraps `cli._resolve_settings()` in a
  broad `except Exception`, printing a one-line stderr warning and falling back to `Settings()`
  defaults (an absent-`config.toml` shape) rather than propagating. The exemption is keyed off
  `"theme"` -- the sub-`Typer` mount name (`app.add_typer(theme_app, name="theme")`), which is what
  `ctx.invoked_subcommand` is for any `lode theme *` invocation, not `"export"` -- so it
  deliberately covers every present and future `lode theme` subcommand, not just `export`, without
  a further edit here when one is added.
  **Why `except Exception`, not the narrower `(typer.Exit, OSError)` `_resolve_settings()` itself
  raises via `typer.Exit`:** `_resolve_settings()` converts `tomllib.TOMLDecodeError` and pydantic's
  `ValidationError` to `typer.Exit`, and an unreadable file raises `OSError` straight through
  uncaught -- but a `config.toml` with invalid UTF-8 bytes raises `UnicodeDecodeError` out of
  `tomllib.load` itself, which is a `ValueError`, NOT a `TOMLDecodeError` -- a narrower tuple would
  have left the recovery tool dumping a traceback on exactly that broken config. This matches the
  same `except Exception` reasoning `main()`'s own `status`/`theme` guard and `status.py`'s guard
  already use, for the same underlying reason.
  **This supersedes the `lode-mk9j` entry's closing sentence verbatim:** it no longer reads "`status`
  remains the ONLY command carrying that exemption" -- as of this entry, `status` and `theme` both
  carry it, `theme` for the reason above. Every command outside `_CONFIG_OPTIONAL_COMMANDS` is
  unaffected and continues to fail loudly on any config error, exactly as `lode-mk9j` decided.
  Covered by `tests/test_cli_theme_export.py`'s malformed-TOML, invalid-theme-value, invalid-UTF-8,
  and unreadable-file cases (the last skipped under a root-euid test runner, where `chmod 0o000`
  does not deny read access) -- each asserting exit 0, a stderr warning, and default-resolved
  output; the existing valid-config round-trip tests are unchanged.
- **`lode backfill` with no CONNECTOR is a usage error, uniformly (`lode-pk54`, decided
  2026-08-20).** Every connector-less invocation of `lode backfill` -- bare, or with flags like
  `--dry-run`/`--db` -- now prints the full command help and exits **2** (usage error). A missing
  `CONNECTOR` means the command cannot run at all, regardless of which other flags accompany it, so
  there is no longer a separate exit-0 help branch.
  **Update (lode-pk54):** this supersedes `lode-6hi3`'s bare-invocation behavior, which printed the
  full help but exited **0**. That exit-0 shape let a scripted invocation with an unset `CONNECTOR`
  shell variable (e.g. `lode backfill --dry-run --db "$DB"` with `$CONNECTOR` empty and no
  positional argument reaching the command at all) succeed silently -- discovered while technically
  reviewing `lode-6hi3` itself. `--list` is unaffected either way: it still short-circuits to the
  bare connector-name list (exit 0) whether or not a `CONNECTOR` is also given, per `lode-6hi3`'s
  original decision.
  The echo is `typer.echo(ctx.get_help(), err=True)`, which sends the help to **stderr on the
  non-rich path only** -- matching click's own usage-error convention (a `UsageError`'s own help
  dump also goes to stderr) and keeping stdout reserved for a successful run's actual output.
  Under the rich build this repo actually ships, `ctx.get_help()` renders to **stdout** as a side
  effect and returns `""`, so the help lands on stdout and only a bare newline reaches stderr; the
  stream is therefore NOT something a caller can rely on, and the tests deliberately assert against
  the combined output. The **exit code** is the contract here, not the stream. Implemented in
  `src/lode/cli/backfill.py`; covered
  by `tests/test_cli_backfill.py`'s `test_no_argument_prints_full_help` (bare invocation) and
  `test_flags_without_connector_also_prints_full_help_and_exits_2` (flags-but-no-connector).

- **2026-09-13 (`lode-dozi`) — docs-index usage instrumentation: log location, fields, and the
  transcript-mining split.** Two instruments, both outside git and independent of each other, added
  because `lode-t6o1` shipped the docs FTS5 index (see this file's `lode-t6o1` entry above) as
  guesswork with nothing measuring whether it helps.

  1. **Invocation log** (`scripts/docs_index_log.py`): every run of `scripts/docs_index_query.py`
     appends one JSON line to `$XDG_CACHE_HOME/lode/docs-index-log.jsonl` (falling back to
     `~/.cache/lode/docs-index-log.jsonl` the same way, and under the same relative-path-ignored
     rule, as `docs_index_build.cache_db_path()` — deliberately duplicated rather than imported, to
     avoid a second independent load path for `docs_index_build`; see that module's own
     `_load_build`/`_load_log` docstrings on why two independent loads of the same module is
     unsafe). Fields per line: `timestamp`, `query`, `hit_count`, `fallback_fired` (always `False` in
     this diff — no AND->OR fallback exists yet; the field is reserved so the sibling ticket adding
     one, `lode-qcp0`, needs no second schema change), `elapsed_ms`, `cwd` (main checkout vs a
     `.claude/worktrees/<hash>` path is a proxy for main session vs producer), plus a fixed
     allowlist of harness env vars when set (`CLAUDECODE`, `CLAUDE_CODE_SESSION_ID`,
     `CLAUDE_CODE_CHILD_SESSION` — never a full `os.environ` dump, which would leak unrelated
     secrets into a cache-dir file with no access controls). `scripts/docs_index_log.py stats`
     summarizes a log: invocation count, miss rate, top zero-hit queries.

     **Update (lode-61w6, 2026-09-14):** the AND->OR fallback (`lode-qcp0`) landed on trunk before
     `lode-dozi` did, and the trunk-merge pickup wired `fallback_fired` to the real per-invocation
     flag, so the field is live, not reserved — the always-`False` statement above describes the
     pre-merge branch only.
  2. **Transcript-mining script** (`scripts/docs_index_usage_report.py`): reads
     `~/.claude/projects/**/*.jsonl` (Claude Code session transcripts) and classifies each
     `tool_use` block as an index invocation (a `Bash` command containing `docs_index_query.py`) or
     a direct, read-style access to `docs/*.md` (`Bash` grep/sed/head/cat/tail/awk mentioning
     `docs/` and `.md`; the `Read` tool on a `docs/*.md` path; the `Grep` tool with no
     path/glob narrowing it away from `docs/`), split by day (`timestamp[:10]`) and main-session vs
     subagent (`isSidechain`). It reads only `tool_use` blocks — never `tool_result`, whose content
     shape is inconsistent (a plain string in some transcripts, a list of content blocks in others)
     — and a JSON-parse failure on any one line is skipped, not fatal, matching the invocation log's
     own degrade-not-crash rule. It writes nothing under `~/.claude/projects`.

  **Why this needs a second instrument at all, not just the log:** the log records the index's OWN
  use; it cannot show the comparison against a hand grep of `docs/*.md`, because a producer that
  greps `docs/*.md` by hand never touches the index or its log. Only mining transcripts can show
  index-vs-grep.

  **Not verified end-to-end against this machine's real transcripts as part of this ticket** — auto
  mode's own PII classifier denies reading `~/.claude/projects/**/*.jsonl` content directly from a
  producer's Bash tool, so `scripts/docs_index_usage_report.py` is tested here only against
  synthetic fixtures under `tmp_path` (`tests/test_docs_index_usage_report.py`) that reproduce the
  transcript shapes actually observed (`isSidechain`, `timestamp`, `message.content[].type ==
  "tool_use"`) without reading real session content. A human (or an agent context this classifier
  doesn't gate) should run `./venv/bin/python scripts/docs_index_usage_report.py` against this
  machine's real transcripts to confirm it reproduces the 2026-09-13 retrospective baseline (56
  index invocations / 118 direct greps / ~50% miss) within tolerance, per this ticket's acceptance
  criteria — recorded here rather than silently claimed as done.

  **Technical-review addendum (2026-09-13, `lode-dozi`) — the baseline did NOT reproduce; the
  main-vs-subagent split needed a different signal, which this ticket's own log design already
  names.** The paragraph above asked for a real-transcript run; the technical review was able to make
  it (the producer's PII-classifier block did not apply there) and reports three things.

  1. **The numbers do not match, and lean the other way.** Against 153 transcripts the script
     produces **25 index invocations / 158 direct `docs/*.md` accesses** (a 14% index share), not the
     retrospective **56 / 118**. So the index looks *less* used, and direct grepping *more* common,
     than the hand count suggested. Whether 25 / 158 is the true baseline and the hand-mined 56 / 118
     was differently scoped — or the classifier is still mis-scoped — is left to a human; this entry
     records the measured figure rather than quietly claiming the criterion met.
  2. **The `~50% miss` figure is not produced at all, by design.** The script reads only `tool_use`
     blocks, never `tool_result`, precisely because `tool_result` content shape is inconsistent (see
     the caveats in that module's docstring). Hit/miss therefore has to come from the invocation log's
     own `hit_count`, which is what `docs_index_log.py stats` reports — the two instruments split this
     dimension between them rather than both parsing it.
  3. **`isSidechain` alone cannot carry the main-vs-subagent split on this Claude Code version.** It
     is present on all 16,751 message entries in these transcripts and **`false` on every one**, so
     the `per_role` section could only ever print a single `main:` row — dead output that reads as
     data. Fixed at review by falling back to the `cwd` of the transcript entry: a
     `.claude/worktrees/<hash>` cwd is the *same* main-checkout-vs-producer proxy this ticket's
     invocation log already uses for its own `cwd` field, so this is the ticket's own design applied
     consistently, not a new signal invented at review. With the fallback the split is real
     (`main: index=25 direct=148`, `subagent: index=0 direct=10`).

  Also at review: an **unnarrowed `Grep`** (no `path` and no `glob`, so it defaults to the whole repo
  and *might* have read `docs/`) was being counted as a `direct` access, which would inflate the
  headline ratio with cases that cannot be confirmed. It is now its own `ambiguous` bucket, reported
  on its own line and excluded from the index-vs-direct ratio. On this machine that bucket is **0**,
  so the 158 above does not depend on the change — but the headline number is no longer able to
  silently absorb unconfirmable hits.

  **Update (lode-rapj, 2026-11-19):** the measured figures in this entry are stale: the pinned
  baseline of 56 index invocations / 118 direct greps (and its "~50% miss"), the review addendum's
  25 / 158 re-measure, and its per-role split (`main: index=25 direct=148`,
  `subagent: index=0 direct=10`). The 2026-09-14 `lode-dozi` entry below ("CORRECTION to the two
  entries above") drops the 56 / 118 pin, reassigns the miss rate to `docs_index_log.py stats`, and
  supersedes 25 / 158. Its "Transcript depth" paragraph shows the split was not real: the scan saw
  only main-session transcripts, so the `subagent:` row came from rows inside main transcripts. Its
  "two entries above" are this entry's body and its own "Technical-review addendum", which share
  this one bullet. The `lode-61w6` marker above covers a different claim.

- **2026-09-14 (`lode-dozi`) — CORRECTION to the two entries above: the tightened classifier, and
  the transcript depth those earlier numbers were measured at.** Appended, not rewritten in place,
  per this file's preamble. The `/land` escalation the entry above records was resolved by a human
  as option 2 — the classifier over-counted `direct` — and acceptance criterion 3 was rewritten
  accordingly: the pinned `56 / 118` figure is **dropped** (hand-mined at a different scope, not
  reproducible), and the `~50% miss` half is **reassigned** to `docs_index_log.py stats`, which is
  the instrument that can actually see `hit_count`. The measured figures in both entries above
  (`25 / 158`, and the `27 / 176` the human re-measured) are therefore superseded by what this entry
  records.

  **Three classifier narrowings, each with a unit test on a synthetic transcript**
  (`tests/test_docs_index_usage_report.py`), so that `direct` means a READ of `docs/*.md`:

  1. **Command names match at command POSITIONS, not as substrings of the whole line**
     (`_bash_command_names`). A `bd create --description="...docs/x.md... ahead ..."` spells `head`
     and names a docs file, and was counted as a read of it; 12 of the 176 rows on the calibration
     machine were exactly that. A name is recognized at the start of the command or after a
     separator (`;` `|` `&` `(` newline, backtick, `$(`) or an argument-forwarding wrapper
     (`xargs`/`sudo`/`time`/`env`/`nohup`). A wrapper not on that list is *missed*, which
     under-counts — the direction this fix exists to move.

     **Update (lode-61w6, 2026-09-14):** the sentence above inverts what the code does.
     `_COMMAND_POSITION_RE` knows nothing about argument-forwarding wrappers, so a name reached
     only through `xargs`/`sudo`/`time`/`env`/`nohup` is the case that is *missed*. The
     under-counting direction, and the conclusion drawn from it, are unaffected.
  2. **Write and version-control forms are excluded** (`_is_write_or_git_form`): a redirect into
     `docs/*.md`, any heredoc, an in-place `sed`, a `tee`, and `git
     commit/add/show/diff/log/mv/rm/checkout` naming a docs file. 64 of the 176 rows were the
     pipeline WRITING docs, counted as if it had read them.
  3. **The scan is scoped to the current project by default** (`project_scope_dirs`), deriving the
     transcript directory name from cwd the way Claude Code encodes it (every non-alphanumeric
     character becomes `-`), with `--all-projects` to widen. A cwd inside `.claude/worktrees/<name>`
     is normalized back to the project root first, so running this from a producer's worktree still
     scopes to the whole project; a session started in a worktree gets its own transcript directory,
     so those are included alongside the root's. Unscoped, an unrelated project on this machine
     (`harness-export`) alone contributed 53 direct and 0 index.

  **Transcript depth — a real under-count, not the cosmetic nit it was filed as.** The earlier
  review flagged that `scan()` globbed `*/*.jsonl` (depth 2) while its docstring promised
  `**/*.jsonl`. Fixing the *code* to match the docstring turns out to matter: subagent transcripts
  live one level deeper, at `<project>/<session-uuid>/subagents/*.jsonl`, so the depth-2 glob saw
  **only main-session transcripts** — and criterion 3's "split by main session vs subagent" was
  therefore splitting a population that contained essentially no subagents (the earlier
  `subagent: index=0 direct=10` came from `cwd`-fallback rows inside *main* transcripts, not from
  subagent transcripts at all). `scan()` now recurses.

  **Measured on this machine after the change** (`./venv/bin/python
  scripts/docs_index_usage_report.py`, default scope): **142 index / 431 direct** (25% index share),
  split `main: index=26 direct=59`, `subagent: index=116 direct=372`. Note the corpus is LIVE — it
  grows while it is being measured, by the very session doing the measuring, so the totals are only
  reproducible to within the traffic since. Over three runs during this review the totals moved
  (130/411 → 142/431) while the `main:` row did not.

  The human's re-measured lode-only figure of **27 / 67** is reproduced by that stable `main:` row —
  and restricting this same code to depth-1 (main transcripts only) gives **26 / 64**, the same
  figure modulo corpus growth. So the classifier tightening lands where the human measured it, and
  the rest of the difference is the subagent half the depth-2 glob had been dropping on the floor.
  The headline share barely moves between the two views (29% vs 25%), so including subagents does
  not flatter the index.

  Also fixed: `_print_split` omitted the `ambiguous` bucket from its per-day and per-role rows, so a
  bucket that exists precisely to keep unconfirmable rows OUT of the headline ratio was invisible in
  every breakdown. It is now a third column (0 across the board on this machine).

  **Update (`lode-4eyp`, 2026-11-17):** this entry is itself a backwards-pointing correction (its
  lead-in reads "CORRECTION to the two entries above"), but its date-first lead-in is not the
  Update lead-in shape, so the preamble's grep missed it. This line makes it findable; the lead-in
  itself stays as committed.

  **Update (lode-rapj, 2026-11-19):** the baseline figure here is stale: "142 index / 431 direct"
  (and the `main: index=26 direct=59` split) was measured with the pre-segment classifier. The
  `lode-wtk2` entry below ("CORRECTION: `_classify` now judges Bash SEGMENTS") re-measures it as
  224 / 438, and that entry's own nested Update re-measures it again as 237 / 451. Narrowings 1 and
  2 are stale too: the same entry replaces `_bash_command_names` with per-segment `shlex` parsing
  and renames `_is_write_or_git_form`, and its nested Update deletes the `tee` clause and the
  version-control exclusion. The `lode-4eyp` marker above says only that this entry is a
  correction, not that it was itself corrected.

  **Update (lode-2e6x, 2026-11-26):** the 142 / 431 figure and its splits, and the 224 / 438 and
  237 / 451 re-measurements the marker above names, are not to be relied on. The reason is in the
  marker of the same id under the `lode-wtk2` entry below, and in the entry "docs-index: usage
  evaluation, verdict, and ranked agent-input alternatives" (`lode-a55l6`).

  **Update (lode-yt7q2, 2026-11-26):** both defects behind the marker above are fixed in
  `docs_index_usage_report.py`; the 2026-09 figures stay unreliable, since they were produced
  before the fix and cannot be re-measured. See the entry "docs-index usage report: count each
  tool call once, and classify an index call by segment" (`lode-yt7q2`).

  **Update (lode-nsq11, 2026-11-28):** the docs index is retired, and both instruments went with
  it: `scripts/docs_index_log.py` and `scripts/docs_index_usage_report.py` are deleted, and nothing
  writes the invocation log any more. The record is the `lode-nsq11` Update on the entry
  "docs-index: usage evaluation, verdict, and ranked agent-input alternatives" (`lode-a55l6`).

- **2026-09-14 (`lode-wtk2`) — CORRECTION: `_classify` now judges Bash SEGMENTS, not
  whole lines, and the baseline figure above is re-measured.** Appended, not rewritten in place, per
  this file's preamble. `_classify` used to run its write/version-control exclusion and its
  docs-path/direct-command check against the WHOLE Bash command line, which had two consequences: a
  genuine read piped into `tee` (e.g. `cat docs/design.md | tee /tmp/out`) was excluded wholesale
  because the write check saw `tee` anywhere on the line, and a line that merely PAIRED a docs path in
  one clause with an unrelated read in another (e.g. `echo see docs/design.md && cat /etc/hostname`)
  was counted as direct because the docs-path check saw `docs/*.md` anywhere on the line. The command
  line is now split into segments on the usual shell separators (`;`/newline, `|`/`||`, `&`/`&&`,
  `(`/`)`) and each segment is classified independently; a line counts as `direct` if ANY segment does.
  The split itself is done with `shlex`, not a regex, so a separator only counts OUTSIDE quotes:
  a regex split cut `grep -n "foo|bar" docs/design.md` in half, leaving two fragments with
  unbalanced quotes that `shlex` then refused to tokenize, so the read was dropped entirely. That
  cost a third of the genuine direct rows (33 counted where 49 existed, on one worktree's scope) and
  would have inflated the index share this script exists to measure. A line `shlex` cannot tokenize
  at all is classified whole, i.e. degraded to the pre-`lode-wtk2` line-level behaviour, never
  dropped. Redirects (`<`/`>`) are deliberately not separators -- the redirect and heredoc write
  checks need them inside the segment they qualify.
  Command-name extraction per segment now uses `shlex.split()` instead of the hand-rolled
  `_COMMAND_POSITION_RE` regex, since a pre-split segment holds at most one simple command and shlex
  tokenizes it correctly (respecting quoting) rather than approximating it with a character class.
  Consequently the two narrowings the entry above names as `_bash_command_names` and
  `_is_write_or_git_form` no longer exist under those names: they are now `_segment_command_name` and
  `_is_write_form`/`_is_git_non_read_form`. One separator the old regex recognized is deliberately
  NOT carried over: a backtick substitution no longer splits, so a read reached only through
  backticks is missed -- an under-count, the same direction every other gap in this classifier
  leans, and worth 0 rows on the current corpus. The
  one narrowing kept at LINE granularity, deliberately: the git non-read check
  (`commit/add/show/diff/log/mv/rm/checkout`) still disqualifies the whole line, since a
  `git checkout ... -- docs/x.md && cat docs/x.md` line is a version-control operation on the file that
  happens to be followed by a same-line read, and the calibration corpus (40 rows) treats that whole
  pattern as a write, not a direct read.

  Also consolidated (same ticket): `docs_index_build` now exports `cache_dir()` (the shared
  `$XDG_CACHE_HOME`-or-`~/.cache` fallback resolution), and `docs_index_log.log_path()` calls it
  through the same private-`sys.modules` sibling-loader pattern the rest of `scripts/` uses, replacing
  a byte-for-byte duplicate of the XDG rule. The `spec_from_file_location` loader body that
  `docs_index_build._load_chunker` and `docs_index_query._load_sibling` each carried their own copy of
  is now one implementation, `scripts/docs_index_loader.py`, that both load under a private name and
  delegate to.

  **Re-measured on this machine** (`./venv/bin/python scripts/docs_index_usage_report.py`, default
  scope, after the segment-classifier change): **224 index / 438 direct** (34% index share), split
  `main: index=30 direct=50`, `subagent: index=194 direct=388`. This is not directly comparable to the
  **142 / 431** (25%) figure two entries above -- the corpus is LIVE (it has grown by the traffic of
  every session since, including this one), and the classifier itself changed in this entry, so some
  of the movement is real traffic and some is reclassification. Recorded here as the current baseline
  rather than left silently stale.

  - **Update (`lode-wtk2`, 2026-09-14) — the version-control narrowing is DELETED, heredoc bodies
    are stripped, and the baseline is re-measured.** This supersedes the "one narrowing kept at LINE
    granularity" paragraph in the entry above: that paragraph is wrong, and the code it described is
    gone. Human ruling on the `/land` escalation, measured on this machine's corpus by running the
    branch's own classifier both ways. Moving the version-control check per-segment flipped 8 rows
    (438 -> 446 direct); 7 of the 8 are genuine docs reads the line-level check wrongly discarded
    (e.g. `sed -n '5710,5722p' docs/decisions.md` followed on the same line by an unrelated
    version-control command). The justifying pattern the paragraph above cites --
    `git checkout -- docs/stack.md && cat docs/stack.md` -- occurs **0 times** in the corpus, and
    `lode-dozi`'s 40-row calibration figure was produced by the PRE-segment classifier, so it does
    not transfer: under per-segment classification a `git ...` segment already classifies as `None`
    because `git` is not in `_DIRECT_BASH_COMMANDS`. The check was therefore dead code, not a
    deliberate exception, and `_is_git_non_read_form` is removed rather than relocated.

    The 8th flipped row exposed a separate hole, closed in the same change: `_split_segments` split
    a heredoc BODY on newlines and classified each body line as its own segment, so
    `cat >> docs/stack.md <<'EOF'` followed by prose mentioning `grep foo docs/design.md`
    counted as a direct read. On the branch as it stood that row was excluded only by luck (its body happened to mention
    a version-control verb, which the now-deleted line-level check caught). Heredoc bodies -- the
    lines between a `<<WORD` opener in any quoting form (`<<EOF`, `<<'EOF'`, `<<"EOF"`, `<<-EOF`) and
    its terminating `WORD` line -- are now stripped before segmentation. The opener line itself is
    kept, so `_is_write_form` still sees the `<<` and disqualifies that segment. The `tee` clause
    inside `_is_write_form` went the same way as the version-control one, and for the same reason:
    `tee` is not in `_DIRECT_BASH_COMMANDS` either, so that clause could never fire.

    **Re-measured after both changes** (`./venv/bin/python scripts/docs_index_usage_report.py`,
    default scope): **237 index / 451 direct** (34% index share), split `main: index=31 direct=52`,
    `subagent: index=206 direct=399`. Not directly comparable to the **224 / 438** figure above: the
    corpus is live and has grown by every session since, including the one that made this change, so
    part of the movement is traffic and part is reclassification. The headline share is unmoved at
    34%, which is the substantive result -- the narrowing decided rows, not the ratio.

  **Update (`lode-4eyp`, 2026-11-17):** this entry is itself a backwards-pointing correction (its
  lead-in reads "CORRECTION: `_classify` now judges ..."), but its date-first lead-in is not the
  Update lead-in shape, so the preamble's grep missed it. This line makes it findable; the lead-in
  itself stays as committed.

  **Update (lode-2e6x, 2026-11-26):** the figures this entry and the one above it took from
  `docs_index_usage_report.py` (142 / 431, 224 / 438, 237 / 451 and their main and subagent
  splits) are not to be relied on; the entry above carries a marker of its own saying so. The
  report's index marker matches any Bash command that names the script: on the 2026-11 transcripts
  547 distinct calls match and about half of them run it. The report also counts a tool call once
  per transcript line that carries it, which inflated the 2026-11 totals 1.57x and put the repeats
  in the `main` row. Whether the 2026-09 transcripts repeated calls the same way cannot be
  checked: they are gone from this machine. See the entry "docs-index: usage evaluation, verdict,
  and ranked agent-input alternatives" (`lode-a55l6`); the defects are filed as `lode-yt7q2`.

  **Update (lode-yt7q2, 2026-11-26):** both defects the marker above names are fixed in
  `docs_index_usage_report.py`; the 2026-09 figures stay unreliable, since they were produced
  before the fix and cannot be re-measured. See the entry "docs-index usage report: count each
  tool call once, and classify an index call by segment" (`lode-yt7q2`).

  **Update (lode-k813a, 2026-11-26):** a newline now separates segments only outside quotes. This
  entry's split cut the command into physical lines before it honoured quotes, so a quoted
  argument that spans lines was broken at each newline. What that cost and what the fix changed
  is in the `lode-k813a` marker under the entry "docs-index usage report: count each tool call
  once, and classify an index call by segment" (`lode-yt7q2`).

  **Update (lode-d3snk, 2026-11-27):** this entry's `shlex` separator split is replaced. `shlex`
  in non-POSIX mode has no backslash escapes and opens a quote only at the start of a token, so
  it disagreed with the newline scan about an escaped or mid-word quote. One scan
  (`_mask_line`) now decides what is quoted, and the heredoc, newline and separator splits all
  read that mask. What it changed on real transcripts is in the `lode-d3snk` marker under the
  entry "docs-index usage report: count each tool call once, and classify an index call by
  segment" (`lode-yt7q2`).

- **`scripts/` sibling loading keeps three short UNCACHED bootstraps, not one shared one
  (`lode-7l68`, 2026-09-14).** `lode-wtk2` consolidated the sibling-loader *body* into
  [`scripts/docs_index_loader.py`](../scripts/docs_index_loader.py)'s `load_sibling()`, but each of
  `docs_index_build.py`, `docs_index_log.py` and `docs_index_query.py` still has to reach that file
  by path first — `scripts/` is not an installed package, so the bootstrap needs the very
  `spec_from_file_location`/`exec_module` mechanism the loader exists to remove one level up. Three
  candidates were weighed; **choice (c) is what shipped**: keep one bootstrap per caller, but drop
  its `sys.modules` caching. Each is then five lines (`spec_from_file_location` →
  `module_from_spec` → `exec_module`), with no cache lookup, no registration, and — the point — **no
  private cache name of its own**, so there is nothing left that could collide with anything.

  **Rejected: (a) `scripts/__init__.py` + relative imports, and (b) a `sys.path` shim in each
  caller.** Both would give a genuinely single bootstrap, and both were declined for the same
  reason: they register the loader under the **public** `sys.modules` name `docs_index_loader`.
  [`tests/conftest.py`](../tests/conftest.py)'s `load_module_from_path` asserts that the name it is
  about to load is *not* already in `sys.modules`, so any later test loading
  `scripts/docs_index_loader.py` by path under its natural name would trip that assert — precisely
  the collision the private-name design exists to prevent. Neither buys anything over (c), which
  needs no new module and no public name. A `runpy.run_path` one-liner was also considered and
  declined as churn on an already-green branch.

  **Invariant this choice depends on:** `scripts/docs_index_loader.py` must stay **stateless** — it
  defines only `load_sibling()`, with no top-level state and no `dataclass`/`enum`, and it never
  looks itself up via `sys.modules[__name__]`. That is what makes N independent loads of it
  harmless, and it is the whole basis of (c). If that module ever gains top-level state or a
  `dataclass`, the uncached bootstrap breaks silently (a second load would create a *distinct* class
  object and break `isinstance`) and the caching must come back. Note the contrast with
  `load_sibling()` itself, which *does* cache: the modules it loads carry real top-level state that
  callers depend on getting back as the same object every time.
  [`tests/test_docs_index_loader.py`](../tests/test_docs_index_loader.py) pins this against the
  SHIPPED code, not against a copy of the bootstrap: it AST-scans all three callers for any
  `sys.modules[...]` write, AST-scans the loader itself for any top-level state, checks that
  importing each caller leaves no public `docs_index_loader` entry behind, and checks that
  `load_sibling()`'s own caching still returns one module object per private name across two
  independent loader copies.

  **Update (lode-nsq11, 2026-11-28):** the docs index is retired and every file this entry names
  under `scripts/docs_index_*` and `tests/test_docs_index_*` is deleted, so nothing here is live.
  The two links above are left as written and now point at nothing; `scripts/check_links.py`
  excuses them by name (`HISTORICAL_DEAD_LINKS`). The record is the `lode-nsq11` Update on the
  entry "docs-index: usage evaluation, verdict, and ranked agent-input alternatives"
  (`lode-a55l6`).

- **The platform floor: the shipped app must run on macOS; dev/workflow tooling is Linux/WSL-only
  (`lode-dz92`, 2026-09-15, maintainer decision).** macOS support is required **only** for the
  shipping app — the `lode` package under `src/lode/` (TUI, CLI, storage, retrieval). Everything
  under `scripts/`, `.claude/` (skills, agents, hooks), and `noxfile.py` — the dev/workflow tooling
  that builds, gates, and lands lode itself — carries a **Linux/WSL floor** and may freely depend on
  GNU/util-linux-only tools (`flock(1)`, GNU `realpath -m`, GNU coreutils flags generally). This is
  not a new constraint so much as a naming of one that already existed piecemeal and untitled: two
  incidents on the same day guessed at the boundary in opposite directions because nothing in `docs/`
  stated it.
  - **`lode-y3dw`** (2026-08-05, entry above in this file — "`/land` requires `flock(1)` — a
    portability floor") had already decided `/land` may hard-require `flock(1)`, framing it narrowly
    as a single-script tradeoff ("`/land` is documented to run on ONE machine") rather than the
    general rule that all dev/workflow tooling gets the same floor.
  - **`lode-1gpc`'s technical review** flagged `scripts/bd-docs-nit.sh`'s `realpath -m` as a
    macOS-portability risk, guessing the repo is Linux-only.
  - **`lode-xjdr`**, filed the same day from that review, guessed the opposite way — that "macOS
    support is required" meant dev scripts too, and proposed porting `realpath -m` off GNU coreutils.
    Closed as misfiled once this split was decided: both `scripts/bd-docs-nit.sh` and
    `scripts/release.sh` are dev-side tooling, so the Linux/WSL floor applies to them and there was no
    portability defect to fix.

  **Acceptance test for future reviewers, stated plainly so this stops being re-litigated ticket by
  ticket:** a GNU-only or Linux-only dependency in `scripts/`, `.claude/`, or `noxfile.py` is **not**
  a defect — it's within the documented floor. The identical dependency reached from `src/lode/` **is**
  a defect — that code must run on the shipped app's target platforms, which include macOS.

- **Port harness-export's uv-first Python workflow to lode (`lode-s09w`, 2026-11-16, maintainer
  decision).** lode adopts `uv.lock` + `uv run --frozen` gates in four steps; this entry records the
  decisions the whole epic rests on. Step 1 (`lode-s09w.1`) is purely additive: `uv.lock` is committed
  alongside `requirements.lock`, seeded so every runtime pin is identical in both (a transitional
  parity test, `tests/test_uv_lock_parity.py`, is the drift backstop), and `nox -s lock_currency` plus
  CI's `lock-currency` job additionally run `uv lock --check`. **Dependency freeze:** from that step
  landing until the retire child lands, `scripts/update-deps.sh` must not run and neither lock may move.
  - **The `dev` group is locked.** This **reverses `lode-g274`'s open question #1** (dev tools left
    unlocked); `ruff==0.16.3` stops being a single-tool carve-out and becomes an ordinary lock pin.
  - **The venv moves to `./.venv`** (uv's default), and the `dev` extra moves to
    `[dependency-groups]`.
  - **`scripts/python-init.sh`, `venv-install` and `compile-lock.sh` are deleted outright, with no
    compatibility wrappers.**
  - **`lode-sys4`'s derive-the-target-interpreter-from-`.python-version` machinery is superseded:** uv
    reads `.python-version` natively, so nothing needs to pass `--python-version` by hand.
  **Update (`lode-5x01`, 2026-11-16):** the "`venv-install`" in this entry's `python-init.sh` bullet is
  `scripts/venv-install.sh`. Wording only; see the `lode-5x01` entry below.
  **Update (`lode-s09w.5`, 2026-11-19):** the "`dev` group is locked" bullet above names only
  `ruff==0.16.3` as a carve-out, but the `dev` extra carried a second exact pin from the same
  unlocked-dev policy, `mkdocs-material==9.5.44` (`lode-fhql.9`). Locking the group makes it an
  ordinary lock pin too; since `lode-s09w.3` it lives in `pyproject.toml`'s `[dependency-groups]`
  `dev` group. Since `lode-s09w.2`, `docs.yml` installs from `uv.lock` (`uv sync --locked`) and must
  carry no `mkdocs-material==` pin of its own, so `tests/test_build_docs_site.py` no longer keeps a
  hand-copied pin in sync: it checks that `uv.lock` locks the version `pyproject.toml` pins.

- **Code-reviewer runs `/code-review` medium as well as its hand pass (`lode-1fyb`, decided
  2026-11-16, maintainer decision; implemented by `lode-bldq`).** Resolves the open decision carried by
  the `lode-1fyb` update in the `/code-review` thread above: option (b), run the skill AND keep the
  hand-reasoned correctness pass. The maintainer values correctness over speed in code review. The
  live procedure is `.claude/agents/code-reviewer.md` step 4; this entry is the dated record.
  - **Order and flags:** `/code-review` FIRST, at effort `medium`, against `trunk...HEAD`, before the
    reviewer forms its own view of the diff; never `--fix`, never `--comment`. Always run, with no
    diff-size threshold.
  - **The hand pass is not replaced** and verifies each `/code-review` finding against the code before
    acting on it: the skill's recipe is dedup only, no verify, and it fixes nothing, so its findings
    are unverified candidates.
  - **Failure fallback:** skill missing from the listing, or invocation fails: retry once, never
    hand-roll a substitute, record what happened in the hand-off, carry on with the hand pass.
  - **Unchanged:** no correctness-review Workflow (`lode-rlyx`), and the standing rejection of a
    hand-rolled project-scope copy of the skill.
  - **Trial 1 (`lode-ck0l`, on `lode-s09w.1`):** invoked fine, saw the real diff, added one wording
    fix; 154 s.
  - **Trial 2 (`lode-v5jc`, on `lode-ugj5`, separate reviewers):** `/code-review` reproduced the hand
    pass's five shared findings and found one real issue it missed (`lode-eidi`); the hand pass found
    two real issues `/code-review` missed (`lode-9ytb`, `lode-fc39`); 83 s. Full figures on
    `lode-1fyb`.
  - **Open unknown 1:** whether the skill's internal agent inherits the invoking reviewer's
    conversation. The two trials disagree.
  - **Open unknown 2:** which recipe `medium` selects; the observed prompt was headed "high effort".
- **Instruction-file dedupe: allowed, shortening is not (`lode-9d9t`, 2026-11-16, maintainer
  decision).** Rules for trimming `.claude/agents/*.md` and `.claude/skills/*/SKILL.md` to cut
  per-dispatch cost. Baseline that justified it (`lode-w18a.2`): cost scales with turn count, and the
  `code-reviewer` is the cost centre.
  - **Dedupe is ALLOWED.** A rule retold in several places in one file is kept once, at full strength,
    with its existing link to `docs/`.
  - **Shortening is NOT allowed.** A long-form rule keeps its wording: each was lengthened after an
    observed failure, and nothing shows the current models follow the short form.
  - **A verbatim move is allowed** of a self-contained second job to its own agent file (e.g. the
    rebase-pickup cycle in `coding.md`).
  - **A cut is accepted on a three-part check:** (1) a human-approved rule inventory per file, each
    rule with one pinned phrase, and a pytest gate asserting every phrase is still present
    (`tests/instruction_rules.json` + `tests/test_instruction_rule_inventory_gate.py`); (2) one file
    per ticket; (3) a watch period: the next 5 dispatches of the trimmed agent are checked against a
    short list of incident-derived behaviours, and a miss reverts the cut.
  - **Accepted limit:** 5 dispatches do not exercise rare paths.
  - **Update (lode-w18a.10, 2026-11-21):** the `code-reviewer.md` inventory approved under this
    entry was amended by maintainer ruling before its cut; see the `lode-w18a.10` entry
    "code-reviewer.md rule inventory amended before the `lode-w18a.9` cut".
  - **Update (lode-4615, 2026-11-21):** the gate in part (1) now fails unless each pinned phrase
    matches exactly once in its file outside fenced code blocks, the property the `lode-w18a.10`
    entry states for its inventory. From a `lode-w18a.11` review follow-up; no maintainer ruling.
  - **Update (lode-w18a.13, 2026-11-23):** the `coding.md` inventory approved under this entry was
    amended by maintainer ruling before its cut; see the entry "coding.md rule inventory amended
    before the `lode-w18a.12` cut".
  - **Update (lode-w18a.7, 2026-11-23, maintainer):** the rebase-pickup cycle has moved, and not
    to "its own agent file" as the bullet above has it. Decided on `lode-w18a.7`: (1) the
    destination is `.claude/skills/code/rebase-pickup.md`, a file the `coding` agent opens on a
    `needs-rebase` dispatch. A new agent under `.claude/agents/` would have changed `/code` step
    0's dispatch, which still names `subagent_type: "coding"`; `docs/` was ruled out because an
    agent executes the file. (2) Every gate that scans `.claude/agents/*.md` for the moved fenced
    blocks is widened to cover the new file, and none is weakened. (3) The two anti-pattern
    bullets that forbid a rebase and a force-push move with the cycle; their inventory entries
    and `rebase-pickup-genuine-conflict-escalates` are repointed to the new file. (4) The text
    moves byte-identical, link repoints excepted.
    - **As built.** The moved section differs from trunk's `coding.md` in four link targets and
      nothing else (the `#the-producer-cycle` anchor is now a link into `coding.md`; three
      `../../docs/` paths are `../../../docs/`), and the two bullets are identical; both were
      compared at review with `diff` and `cmp`. `coding.md` is 58,049 bytes, down from 76,602;
      the new file is 19,889, so the two together are 1,336 bytes larger and only a
      `needs-rebase` dispatch reads the second.
    - **Gates.** The file is in `tests/conftest.py`'s `MARKDOWN_CORPUS_GLOBS`, which feeds
      `test_skill_bash_state`, `test_bd_list_limit_gate`, `test_sweep_pipeline_label_roster_gate`
      and `test_validate_sha40_call_sites` (which holds it to the agent-file rules);
      `test_isolation_guard`'s call-site pin names it, and `test_harness_doctor`'s script check
      reads the same corpus. Of the eight gates the decision named, three read no instruction
      markdown and had nothing to widen: `test_no_hand_derived_skill_md_path` scans `tests/*.py`,
      and `test_recycled_worktree_guard` and `test_trunk_write_guard` run the script and the
      hook. `tests/test_rebase_pickup_reference.py` pins the dispatch path and the order of the
      file's guard calls.
    - **A cost the move brings.** The cycle is now a working-tree file, and its own step 2 checks
      out `land/<id>`. A branch cut before the file existed does not hold it until step 3 merges
      trunk in. `coding.md`'s pointer tells the agent to read the file whole first and gives the
      `git show origin/trunk:` call that prints it again.

- **Update (lode-5x01, 2026-11-16) — a filename typo in `lode-s09w`'s `uv` migration entry above.**
  That entry's bullet "`scripts/python-init.sh`, `venv-install` and `compile-lock.sh` are deleted
  outright" names the script `venv-install`; the file is `scripts/venv-install.sh`. Wording only, no
  change to the decision.
- **`qa_call_timeout_s` stays 300s, now justified by measurement (`lode-9i6y`, 2026-11-16 and
  2026-11-17, maintainer decision; docs rewrite `lode-188q`).** `lode-ugj5` raised `qa.MAX_TOKENS`
  8192 -> 10752, and the `lode-wfyx` SDK-estimate formula (35.6 tok/s) put a full-cap response at
  ~302s, so the default had no headroom on paper.
  - **2026-11-16: measure first.** Chosen over re-deriving a higher value from the same SDK
    estimate (~400s) and over keeping 300s without data, because model speeds have changed.
  - **Result (anthropic SDK 1.4.0, 33 golden questions x 1 rep per cell):** real tiers run at
    roughly 100-150 tok/s (p5 to p50, on calls with >= 500 output tokens); a full 10752-token
    call projects to ~82-106s at p5 speed; max observed call 11.5s; 0 of 281 calls within 20% of
    300s.
  - **2026-11-17: keep 300s.** It has roughly 3x headroom over one full-cap call; the derivation
    text in `docs/configuration.md` now cites the measurement (Update note under the `lode-wfyx`
    section).
  - **Not taken: lowering the bound.** The bound is per-run, and near-cap multi-turn tool runs
    were not exercised.
  - **Accepted limit:** no call exceeded ~12% of the cap (largest 1333 of 10752 output tokens), so
    the full-cap figure is extrapolated; n=33 per cell, single rep, one time of day.
- **The builder takes no worktree lock of its own, and its unlock is dropped (`lode-t76f`,
  2026-11-17).** `coding.md`'s fresh-build cycle told the builder to `git worktree lock .` before its
  first write and `git worktree unlock .` after its first commit (`lode-oqr`). On Claude Code 2.1.326
  the harness already holds a lock on every launch worktree, so the lock call exited 128 and took
  nothing, and the unlock exited 0 and removed the harness's lock. Both steps are deleted. The live
  account is [agents-workflow.md](agents-workflow.md#the-builder-takes-no-worktree-lock-of-its-own-lode-t76f);
  this entry is the dated record.
  - **The other shape the ticket offered, not taken:** keep the lock call and tolerate exit 128.
    It leaves the unlock undecidable (an unlock is right only when the builder's own lock was the
    one taken), and a builder-held lock records no pid, so `scripts/worktree-lock-stale.sh` could
    never clear it for a builder that died holding it.
  - **Earlier entries that reasoned from "the builder unlocks after its first commit"** each carry
    an `Update (lode-t76f, 2026-11-17)` marker: the `lode-amif` entry's note on `coding.md`'s explicit lock, the
    `lode-9hgu` entry's "exactly two lock sources", the `lode-ux1n` answer that a locked landed
    builder worktree is "believed unreachable", and the `lode-yrtu` age-floor rationale.
  - **Cost taken on, in the safe direction.** A finished builder's worktree whose harness lock was
    not released at agent exit (`lode-7ndi`: one of two for reviewers, unmeasured for builders) is
    `keep-locked` to `/land`'s sweep, landed or abandoned, until the orchestrating session's process
    ends. `/code`'s per-ticket reclaim does not cover it: it matches only `land/<id>--*`. A directory
    held for the rest of a session, never lost work. Measuring it and deciding who releases such a
    lock: `lode-lo0q`.
    **Update (lode-lo0q, 2026-11-18): decided, accepted; no release mechanism.** See the
    `lode-lo0q` entry below.
  - **Not established.** The Claude Code version at which the harness began locking: the builds
    `lode-oqr` lost (2026-07-10) were recorded as unlocked, and a harness lock is first on record a
    few days later (`lode-amif`). Nothing asserts the lock is present when a build starts; whether
    to: `lode-gro8`.
    **Update (lode-gro8, 2026-11-17): decided, no assertion; the residual is accepted.** See the
    `lode-gro8` entry below.

- **A new entry that corrects earlier entries IS a marker under the preamble (`lode-4eyp`,
  2026-11-17, builder call, not a maintainer ruling).** The ticket left this question to its
  builder; whether the maintainer confirms it, and whether the preamble itself should then say so,
  is `lode-llxw`. The preamble binds markers that point *backwards* at another entry, and says a
  correction may be "a new entry, or a marker appended to the existing one". The first form was left
  ungated: `lode-dozi` and `lode-wtk2` each open a new entry with a date-first "— CORRECTION"
  lead-in that the preamble's grep never finds, while `lode-8n4k` (also a new entry) uses the Update
  lead-in. Decided: both forms are markers, so a new correcting entry needs the Update lead-in too.
  The two existing entries, and the `lode-rtcx` marker, cannot be rewritten, so each got an appended
  Update pointer and is allowlisted in the gate by name. The gate
  (`tests/test_decisions_supersession_markers.py`) now also flags the date-first shape and the
  near-miss lead-ins (`**Correction** (id)`, `**Correction:** id`, `**Correction -- id`,
  `**Corrected by id`, `**Corrections (id)`). The `Correction (` / `Correction, ` branch now
  requires an id, a date or "maintainer decision" after the punctuation, so an entry narrating its
  own history ("**Correction, verified empirically on bash 5.2:**") stays green. Accepted miss: a
  backwards correction with prose between the keyword and its id. That miss and the gate's other
  limits are listed in the test module's docstring.
  **Update (`lode-llxw`, 2026-11-18, maintainer):** REVERSED. The maintainer first confirmed this
  call and then reversed it the same day. A new correcting entry is NOT a marker and its head is
  free; what is mandatory is an Update marker appended to each entry being corrected (the preamble
  states the rule). The decision above that "a new correcting entry needs the Update lead-in too"
  is withdrawn, and with it the gate's date-first-head pattern and its `lode-dozi` and `lode-wtk2`
  allowlist entries. The three Update pointers `lode-4eyp` appended, to the `lode-rtcx` entry and
  the two CORRECTION entries, stay. `lode-llxw` also appended, on 2026-11-18, an Update pointer to
  each entry corrected by an Update-headed entry: the `lode-g387`, `lode-p8zl`, `lode-2m89` and
  `lode-s09w` entries, and the eval-harness entry (for `lode-887o`). Each carries the correcting
  ticket's id and date, not this one's.

- **The builder does not assert the harness lock is present; the residual is accepted (`lode-gro8`,
  2026-11-17).** After `lode-t76f` the only cover for the pre-first-commit window (`lode-oqr`) is the
  harness's lock on the launch worktree. On Claude Code 2.1.326 every live launch worktree carried
  it, builders at zero commits included. The live account, with what stays unestablished, is
  [agents-workflow.md](agents-workflow.md#the-builder-takes-no-worktree-lock-of-its-own-lode-t76f).
  - **Not taken: a read-only `locked` check before the first write.** The window needs a harness
    that did not lock plus a `/land` sweep before the builder's first write outside ignored paths.
    The outcome is a stopped build that a human re-dispatches, with nothing committed to lose: the
    mid-session isolation guard (`lode-6wgc`) checkpoint stops the builder ahead of its first write,
    and `trunk-write-guard.sh` stops an `Edit`/`Write` on `trunk` if the checkpoint is skipped (a
    write made through `Bash` has the checkpoints only). The builder cannot repair a miss (taking
    the lock itself reopens the lock/unlock pairing `lode-t76f` removed), so the check could only
    stop builds, on a harness behavior last recorded before the lock first appears on record
    (`lode-oqr`'s builds).
  - **Revisit trigger:** a live launch worktree seen without a `locked` line, or a fresh build that
    stops with its worktree gone while a `/land` sweep reported a full reclaim. Nothing watches for
    either.
- **A rebase pickup refreshes `land_head` and leaves `land_summary` to the reviewer; its account of
  the merge is a ticket note (`lode-jb2q`, 2026-11-17, builder call refined in technical review, not
  a maintainer ruling).** The ticket asked whether the pickup should leave `land_summary` untouched
  and said to settle that, then build. No maintainer settled it; confirming or reversing this entry
  is `lode-gcbg`.
  **Update (lode-gcbg, 2026-11-18): the maintainer confirmed this entry's three rules as built
  (the builder's decision and both review additions), so it is now a maintainer ruling.** See the
  `lode-gcbg` entry at the end of this file.
  - **Why.** `/land` builds each merge commit as `Merge land/<id>: <land_summary> (<id>)`. The
    pickup overwrote `land_summary` with a merge note, so a branch that took a pickup landed as
    "Merged trunk @ ... into the branch" and the reviewer's description of the branch never reached
    `trunk` (`c16e1f0`, `ef74569`, `7b8d5a4`). The trunk commit a pickup merged is already the
    second parent of the branch's own merge commit.
  - **Decided (builder).** The pickup's hand-off call refreshes `land_head` and passes no
    `land_summary`.
  - **Added in review: the merge note moves, it is not dropped.** Pickups had been writing which
    files conflicted and how they resolved them into `land_summary`. That was the only prose record
    of a resolution no technical reviewer sees. It now goes on the ticket through the same call,
    as `--append-notes "REBASE PICKUP: ..."`; `land-review` reads ticket notes.
  - **Added in review: one exception.** When a resolution removes or changes something
    `land_summary` states, the pickup passes a corrected summary in the same call. The pickups on
    `lode-9tj4`, `lode-ge7w` and `lode-mzuk` each kept trunk's deletion of code their branch had
    changed; a summary left alone in that case puts a description of work the branch no longer
    carries into `trunk` history. The corrected text describes the branch, not the merge.
  - **Not taken.** Appending the merge note to the reviewer's summary: a read-modify-write of a bd
    value across two calls. Writing the resolution into the pickup's own merge commit message:
    `land-review` reads the ticket, and the `lode-dozi` rule in `MISTAKES.md` expects the
    conflicting file's name there.
  - **Accepted limits.** Nothing checks the pickup's judgment that a summary went false. A ticket
    whose `land_summary` an earlier pickup already replaced keeps the merge note. A ticket that
    reaches `needs-rebase` with no `land_summary` lands under its title, `/land`'s fallback.
- **Refusal on an enrich job is terminal for that note version (`lode-ahme`, 2026-11-16,
  maintainer; split out of `lode-fc39`'s review).** Decided: option (b) plus surfacing.
  - **Today.** A `stop_reason='refusal'` surfaces as an `LLMProviderError` that is not an
    `LLMAuthError`, so `worker.run_one` falls into `except Exception` ->
    `jobs.record_job_failure` (backoff, `dead` at `retry_max_attempts`, default 5); the batch
    route reaches the same state machine through `enrich.collect_enrich_batch`'s errored arm.
    Enrich is a DERIVE job type with no dead-letter hook, so `worker.dead_letter_recovery`
    classifies it `self_healing` and `reconcile._enrich_gap_step` re-enqueues a fresh job
    (attempts back to 0) on the next scan. A deterministically declined note therefore cycles
    5 attempts -> dead -> re-enqueued indefinitely while it stays a live head version. A refusal
    is an HTTP 200: a decline before any output returns empty content, and a mid-generation
    decline bills input plus the partial output at normal rates. Haiku 5.5 (the enrichment
    default) has no server-side fallback model, so re-sending the identical prompt is expected
    to be declined again.
  - **Decision.** (1) A refusal on an enrich job is terminal for that note version: the job goes
    `dead` on the first refusal, no retry attempts. (2) `reconcile._enrich_gap_step` must not
    re-enqueue a refusal-dead enrich job until the note's head version or `ENRICH_PROMPT_VER`
    changes; dead -> re-enqueue stays as-is for every other dead enrich job (it exists for real
    outages). (3) This is a third failure class in `docs/storage.md`'s "Transient vs. permanent
    job failures" taxonomy (added there): not retryable, not operator-actionable in the
    `AuthError` sense. (4) Refusal-dead enrich jobs are listed in `lode status`'s dead-letter
    output with the refusal category, since a silently un-enriched note is a retrieval-quality
    gap.
  - **Rejected.** (a) status quo: unbounded spend re-sending a prompt that will be declined
    again. (c) permanent in the `AuthError` sense (reset to pending, re-raise, `lode work` exits
    non-zero): one declined note would fail the whole drain and never reach a terminal state.
    (d) bound only the reconcile re-enqueue: still pays 5 pointless attempts per declined
    version.
  - **Needs a structured signal.** `LLMProviderError` carries only provider/status_code/
    request_id, no stop_reason or category, so the implementation needs a field or subclass on
    the error, not string matching on the hint.
  - **Not established.** Refusal frequency on real notes was never measured, and the
    dead -> re-enqueue loop was confirmed by reading `reconcile._enrich_gap_step`, not
    reproduced end to end. Implementation: `lode-g9q3`.
  - **Update (lode-g9q3, 2026-11-18, maintainer rulings on the technical review):** the entry
    above left two gaps, settled in the entry "Enrichment refusal: provider scope and recovery
    after a model change" at the end of this file. Decision (2)'s re-open condition is widened
    to include `enrichment_llm`, and OpenAI/Azure refusals are in the terminal class.
  - **Update (lode-jxzs, 2026-11-19):** the Update bullet above says the refusal-recovery entry is
    "at the end of this file". It is not the last entry now; it sits immediately below, under the
    head "Enrichment refusal: provider scope and recovery after a model change".
  - **Update (lode-vlok, 2026-11-19):** the 2026-11-18 rulings in the entry "Refusal-dead enrich
    jobs: provider in the re-open key, externals, and the batch model" below widen decision (2)
    again: the provider identity joins the re-open key (`lode-7jcp`), and external snapshots get
    an enrich gap step under the same refusal re-open rule (`lode-xuoz`, built in `lode-4kg8`).

- **Enrichment refusal: provider scope and recovery after a model change (`lode-g9q3`,
  2026-11-18, maintainer; rulings on the `lode-ahme` technical review's notes 1 and 4).**
  - **Provider scope.** "Model refuses to enrich" is one error class with model- and
    provider-distinct ways of exposing it. The structured refusal signal on `LLMProviderError`
    (`refusal`, `refusal_category`) is provider-neutral and every provider maps its own refusal
    shape onto it: Anthropic `stop_reason='refusal'` with its category, and OpenAI/Azure's
    refusal raised in `OpenAIProvider._extract_json_payload` with the category absent.
    OpenAI/Azure refusals are therefore in the terminal class: dead on first refusal, no
    reconcile re-enqueue.
  - **Recovery after a model change.** A change of `enrichment_llm` re-opens refused items.
    The enrichment model is stored alongside the prompt version at refusal time
    (`jobs.refusal_model`, `jobs.prompt_ver`), and a refusal-dead enrich job is a gap again when
    the head version, `ENRICH_PROMPT_VER`, or the configured enrichment model differs from what
    was stored. No manual-override command.
  - **Built in** `lode-g9q3`; reflected in `docs/storage.md`'s failure taxonomy.
  - **Update (lode-vlok, 2026-11-19):** as built, only a change of `enrichment_llm.model`
    re-opens a refused item, not any change of `enrichment_llm` (found by the `lode-g9q3`
    land-review). The maintainer has since ruled that the provider identity joins the re-open key
    (`lode-7jcp`). See the entry "Refusal-dead enrich jobs: provider in the re-open key,
    externals, and the batch model" below.

- **A finished builder's leftover harness lock is accepted until the session ends; no release
  mechanism is built (`lode-lo0q`, 2026-11-18, maintainer ruling).** After `lode-t76f` the builder
  no longer unlocks. If the harness does not release the lock at agent exit, a finished builder's
  worktree stays `keep-locked` to `/land`'s sweep until the orchestrating session's process ends.
  The live account is
  [agents-workflow.md](agents-workflow.md#the-builder-takes-no-worktree-lock-of-its-own-lode-t76f).
  - **Measurement.** `/code` fan-out of 2026-11-17 on Claude Code 2.1.326: ten finished builders,
    none observed keeping the lock after completion. A reviewer saw all five then-finished builder
    worktrees unlocked mid-session, and `/land` reclaimed eight builder worktrees while the
    orchestrating session was still alive, impossible for a locked one.
  - **Decision.** Accept the leak-until-session-end and build no release mechanism. Not taken:
    (A) `/code` unlocks the builder worktree on its completion notification; (B) `/land`'s sweep
    treats a lock naming the worktree's own directory as released once HEAD is captured and the
    ticket is closed.
  - **Not established.** A rate over many fan-outs: this is one session on one harness version.
  - **Revisit trigger:** a finished builder's worktree ever seen still locked.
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
- **Agents make no LLM-provider call without maintainer approval, and approved spend runs against
  a scratch `LODE_HOME` (`lode-3xzy`, 2026-11-18, maintainer).** The rule is `CLAUDE.md` General
  Directive 10; the reasons, the approval flow and the backstop weighed are in
  [agents-workflow.md](agents-workflow.md#no-llm-provider-spend-without-maintainer-approval-lode-3xzy).
  - **Also ruled.** The `lode-g2ko` incident gets no `MISTAKES.md` entry.
  - **Open (`lode-v3xd`).** What an agent does mid-run without approval (a free probe where one
    answers the question, otherwise escalate and stop) is a builder's proposal refined in
    technical review, not a maintainer ruling. Ask-and-continue was not taken: a headless
    sub-agent has no channel to the maintainer.
  - **Departs from the ticket.** The ticket named tests marked `network` as provider spend. They
    send nothing to a provider and the offline gates run them; the directive lists the live eval
    (`LODE_RUN_LIVE_EVAL=1`) instead.
  - **Rejected.** Unsetting credentials and a fail-closed provider; no new mechanism built.
  - **Update (lode-v3xd, 2026-11-19):** the Open point above is settled: the maintainer confirmed
    the mid-run behaviour as built. See the `lode-v3xd` entry directly below for that and its
    other rulings. (Marker added 2026-11-25, `lode-px81z`.)
- **Update (lode-v3xd, 2026-11-19): the maintainer ruled on every open point of the `lode-3xzy`
  entry above.**
  - **Confirmed as built (1-6).** (1) Without approval an agent makes no provider call; it
    escalates and stops by its role's path, the note opening `ESCALATION: provider spend needed:`.
    (2) If a free probe answers the question it uses it and carries on; it escalates only when
    the work cannot be finished without the spend. (3) A sub-agent reports the need to the agent
    that briefed it. Ask-and-continue is not taken. (4) Tests marked `network` are not provider
    spend; the live eval (`LODE_RUN_LIVE_EVAL=1`, `nox -s eval`) is. (5) `lode reenrich` needs
    approval because it queues enrich calls for the next `lode work`. (6) Asking in the TUI is on
    the list.
  - **Ruled on the known limits.** (3a) Directive 10 binds the interactive main session too; there
    the maintainer's in-conversation instruction is the approval, and the scratch `LODE_HOME`
    still applies. (3b) A scratch `LODE_HOME` does not run on bare defaults and does not expose
    user data: `models/` may be symlinked to the real cache (`model_cache_dir()` is
    `$LODE_HOME/models`, verified), and `config.toml` is copied only after a scrub.
  - **The scrub.** (i) Drop every field `src/lode/config.py` marks `secret=True`, derived from the
    marking. (ii) Drop the connector fields as a group: `jira_enabled`,
    `confluence_enabled`, `jira_base_url`, `confluence_base_url`, `jira_projects` and
    `no_egress_scopes`. Widened beyond secrets because Atlassian credentials
    are env-var primary and `jira_active`/`confluence_active` are "enabled flag AND credentials
    resolve", so an enabled flag left in a copied config is a live connector to the real site
    wherever the variables are set; a base URL dropped alone does not disable Confluence (empty
    means "infer").
  - **Still accepted.** bd records no checkable author on an approval note; "a maintainer note"
    stays a convention.
  - **Changed.** `CLAUDE.md` Directive 10 and the `lode-3xzy` section of
    [agents-workflow.md](agents-workflow.md#no-llm-provider-spend-without-maintainer-approval-lode-3xzy)
    now carry 3a and 3b.
  - **Update (lode-t9h1, 2026-11-20):** 3a is extended to a sub-agent the main session briefs,
    and 3b's "does not run on bare defaults" no longer holds when the operator has no
    `~/.lode/config.toml`. See the `lode-t9h1` entry directly below.
- **Update (lode-t9h1, 2026-11-20): the maintainer ruled on four points the `lode-v3xd` rulings
  above did not cover, found in that ticket's technical review.**
  - **1. `no_egress_scopes` web rows: the scrub stays as ruled.** The field is dropped whole, and
    Directive 10 adds that a scratch run is never fed a real link (the web rows are also egress
    denials that enrich, cited Q&A and the Ask fetch tool honour; a scrubbed home has none).
    Not taken: keeping the web rows in the copy.
  - **2. `ask_tools_enabled` stays out of the scrub group** and is copied through. As the ticket
    put to the maintainer, that leaves the public-web `fetch` tool on offer to the Q&A call, with
    no host denials (point 1). Not taken: adding it to the group.
  - **3. Sub-agents (extends 3a above).** The interactive main session may quote the
    maintainer's in-conversation approval verbatim in a sub-agent's brief; the quote counts as
    approval for the spend it names. This amends "another agent's brief is not approval" for that
    one case; the scratch `LODE_HOME` rule still binds the sub-agent.
  - **4. No `~/.lode/config.toml` (qualifies 3b above).** Bare defaults are correct then, and
    Directive 10 says so.
  - **Changed.** `CLAUDE.md` Directive 10 and the `lode-3xzy` section of
    [agents-workflow.md](agents-workflow.md#no-llm-provider-spend-without-maintainer-approval-lode-3xzy).
- **Update (lode-gcbg, 2026-11-18): the maintainer confirmed the `lode-jb2q` rebase-pickup rules,
  points 1-3 as built.** The `lode-jb2q` entry above said confirming or reversing it was this
  ticket's to settle.
  - **Decided (maintainer).** (1) A rebase pickup refreshes `land_head` and leaves `land_summary` as
    the reviewer wrote it. (2) The pickup's account of its merge goes on the ticket as a
    `REBASE PICKUP` note. (3) The one exception stands: when resolving a conflict made
    `land_summary` false, the pickup passes a corrected one in the same call, and it still
    describes what the branch does, not the merge. No instruction file changes: `coding.md`'s
    rebase-pickup step 5 and the docs that point to it already say this.
  - **Not taken.** Alternatives (a)-(d) from the ticket description (no exception; the resolution
    in the pickup's merge commit message; appending to the reviewer's summary; escalating any
    resolution that drops branch content).
  - **Ruling history.** The ticket carried two contradictory notes dated 2026-11-18. One confirmed
    points 1-3. The other reversed point 3: a pickup whose resolution changed the branch's content
    would swap `needs-rebase` to `ready-for-code-review` for a `code-reviewer` to correct
    `land_summary`. The maintainer broke the tie in a `/code` session: the confirming note stands
    and the reversing one is withdrawn, so the `ready-for-code-review` route was never built.
  - **Not ruled on.** Two alternatives from the `lode-jb2q` review's note on the ticket: (e)
    `land-review` checking `land_summary` against the diff, and (f) building the merge message
    from the ticket title. Neither is built. The confirming note names only (a)-(d); the
    withdrawn one was alone in listing (e) and (f) as not taken.
  - **Still accepted.** The limits listed in the `lode-jb2q` entry stand.

- **Gates run effectively activated under `uv run --frozen`; this reverses the unactivated-gate
  stance (`lode-s09w.3`, 2026-11-18, maintainer decision, via `/challenge` on the ticket).**
  `uv run` prepends the env's `bin` to `PATH` and sets `VIRTUAL_ENV`, so every gate the cutover
  moves to `uv run --frozen nox ...` runs activated. That supersedes `lode-6874` (gates by explicit
  path, never activated) and `lode-xx90` (the reviewer, `/land`'s re-gate and `scripts/land-replay.sh`
  all unactivated, so a test that spawns a tool by bare name stays red, as `lode-p3ks` found).
  - **Accepted, not engineered around.** The maintainer took the activated gates as they come
    with `uv run` rather than keeping the unactivated stance by calling the env's `nox` by explicit
    path. The `/challenge` criticism that surfaced the reversal is on the ticket.
  - **What is lost.** A bare-name `python`/tool launch inside a test now resolves from the env's
    `bin` instead of failing, so the class of bug `lode-p3ks` caught stops being visible anywhere.
    No new guard against bare-name launches in tests was added.
  - **What is kept.** The reviewer, `/land`'s re-gate and `scripts/land-replay.sh` invoke the gates
    with the identical `uv run --frozen` form, so they cannot disagree on one tree (`lode-xx90`'s
    parity goal). `noxfile.py`'s `_venv_tool()` still resolves tools under the env whatever `PATH`
    holds, and the isolation guard still refuses a sourced `activate`, which `uv run` never needs.
  - **Rewritten to match:** the `/land` skill's re-gate prose, `coding.md` and `code-reviewer.md`'s
    gate prose, `docs/agents-workflow.md`'s "Gating from an isolated worktree", and the
    unactivated-gate pin in `tests/test_land_skill_guard_coverage.py`.
  - **Landing precondition and hand-off.** The cutover rewrites most instruction files, so it is
    built and landed only on a drained queue (no ticket `in_progress`, `ready-for-code-review`,
    `ready-for-land` or `needs-rebase`, `/code` paused). After it lands the main checkout needs
    `uv sync` once to create `./.venv`; the old `./venv` may be removed only after every session
    started before the cutover is closed, since those sessions still hold the old `./venv/bin/...`
    text.
- **A docs-index hit in a hard-split `decisions.md` entry now names the entry's Update markers
  (`lode-funp`).** The chunker hard-splits a top-level entry over `MAX_UNIT_BYTES` (16384 bytes) at
  blank-line paragraph boundaries, so an Update marker appended at the end of such an entry can sit
  in a different unit from the stale claim a query matched, and the reader who reads only that range
  sees the claim with no correction.
  - **Measured (2026-11-18).** Of 145 entries in `docs/decisions.md`, 2 exceed the limit: the
    review-architecture entry from line 389 (57,686 bytes, 21 markers) and the `/land` worktree GC
    entry from line 1351 (19,992 bytes, 1 marker). The problem was real, not a guard-only case.
  - **Decided (builder's pick, option (b) of the ticket; the measurement made it plain).**
    `scripts/docs_index_query.py` prints, under any hit that is one chunk of a split entry, a `NOTE`
    line listing every marker line number in the entry. The note is derived at output time from the
    file, so the chunker's tiling invariant (units gapless and non-overlapping, body equal to the
    line range) is untouched. The entry is found as the block between the structural lines (any
    heading, any top-level bullet) either side of the hit, and a hit is a split piece when it lies
    strictly inside that block; the test makes no assumption about how the file is chunked.
  - **Corrected at technical review, before landing.** As built, the lookup returned nothing for any
    file with an ATX heading, on the premise that `decisions.md` has none and is chunked at bullets
    directly. It has one — the H1 title on line 1 — and reaches its bullets through the heading
    unit's hard-split, so the note never printed for the one file it was written for; the fixtures
    had no title line and passed. The same premise stood in the chunker's module docstring, now
    corrected. The built version also listed only the first eight markers, which on the line-389
    entry left the thirteen newest unlocatable. A test now runs the lookup over the real file.
  - **Not taken.** (a) copying markers into sub-units breaks the tiling invariant; (c) an authoring
    rule would not cover the existing markers and rests on the author knowing the entry is
    oversized; (d) cannot know which paragraph a marker corrects.
  - **Update (lode-skv8, 2026-11-21):** "It has one" in the technical-review bullet above no longer
    holds: this file now has `##` sections as well as the H1, and entries are appended after them.
    The chunker cuts each such entry into its own unit; the rule is in the `lode-skv8` Update on
    the `lode-t6o1` entry. The lookup described here is unchanged: those units start on a
    top-level bullet, which is a structural line.
  - **Update (lode-pe38, 2026-11-23):** "The entry is found as the block between the structural
    lines" in the Decided bullet above no longer holds for one case, and "makes no assumption
    about how the file is chunked" no longer holds with it: a `##` section of this file that the
    chunker cut at the headings inside it is one entry, and the lookup asks the chunker for that
    section's range. The rule is in the `lode-pe38` Update on the `lode-t6o1` entry. No section
    of this file is cut that way today.
  - **Update (lode-tb0j, 2026-11-23):** "that the chunker cut at the headings inside it" in the
    `lode-pe38` Update above no longer holds: every `##` section of this file over
    `MAX_UNIT_BYTES` is one entry, with a heading inside it or without. The rule is in the
    `lode-tb0j` Update on the `lode-t6o1` entry. No section of this file is over the limit today.
  - **Update (lode-8cp63, 2026-11-25):** "under any hit that is one chunk of a split entry" in the
    Decided bullet above no longer names every hit that gets the `NOTE`: a hit at or after the
    first `##` of this file also gets it for the Update markers below it, up to the next `##`,
    whether or not an entry was split. The line now reads "see the Update markers at line ...".
    The rule and its limits are in the `lode-8cp63` Update on the `lode-t6o1` entry.
  - **Update (lode-nsq11, 2026-11-28):** the docs index is retired and the chunker and query
    script are deleted, so no `NOTE` is printed any more. The record is the `lode-nsq11` Update
    on the entry "docs-index: usage evaluation, verdict, and ranked agent-input alternatives"
    (`lode-a55l6`).

- **The marker gate does not exempt top-level entry heads; the over-match is accepted (`lode-hp12`,
  2026-11-19, maintainer).** `lode-llxw` ruled that a new correcting entry is not a marker and its
  head is free, and removed the one pattern in `tests/test_decisions_supersession_markers.py` that
  targeted an entry head. The remaining patterns scan every line and cannot tell a head from an
  appended marker, so a new head that itself opens with a gated keyword shape (a bold
  `Correction (id)` lead-in, say) still goes red. Decided, option (a): leave it. That red is an
  accepted over-match and the way out is to reword the head. Option (b), skipping lines that start
  `- **` at column zero, was not taken. As posed, (b) would also have let a head carry the
  all-capitals stale-flag keyword, which is banned on any line today. The ticket asked whether that
  one pattern would keep applying to heads; the ruling for (a) does not answer it. The `lode-rtcx`
  allowlist entry stays, and the module docstring records the over-match as accepted.

- **networkx is imported inside the one function that builds the graph; the callers' deferral of
  `cited_answer` and `lode.retrieval` stays, for a different reason (`lode-9voy`, 2026-11-19).**
  `lode.retrieval` imports networkx inside `graph_expand`, the one runtime use; the local `nx`
  annotation comes after that import.
  - **Measured** with `python -X importtime -c "import lode.cli; import lode.retrieval; import
    lode.cited_answer"` (cumulative), one WSL2 machine, warm bytecode cache, eight runs in the
    technical review's session: `import lode.cli` 236-276 ms; `lode.retrieval` 3-5 ms after it;
    `lode.cited_answer` 6-8 ms more, which adds only lode modules. In the same session networkx
    alone cost about 100-115 ms warm and about 670 ms on a cold first import. The build session
    saw higher figures (`lode.cited_answer` about 39 ms), not reproduced warm, probably cold-cache.
  - **Decision.** The function-local imports in `lode.cli.ask` and `lode.tui.services.ask` stay,
    for the ask stack's about 10 ms (about 4% of `import lode.cli`); their comments give the reason
    without networkx and without a figure. Hoisting would also have to change how both modules
    reach `_retrieve`: `tests/test_tui_ask.py` patches `lode.retrieval._retrieve`, and a
    module-scope `from` import would bind the original. Nothing pins this deferral: a module-scope
    import of either module would turn no test red. The imports in `cli/reembed.py` and
    `cli/models.py` carried no networkx comment and are untouched.
- **Refusal-dead enrich jobs: provider in the re-open key, externals, and the batch model
  (`lode-vlok`, 2026-11-18 rulings, recorded 2026-11-19, maintainer).** Three gaps found while
  reviewing `lode-g9q3` that the `lode-ahme` decision and the `lode-g9q3` provider-scope entry
  above left open. None blocked `lode-g9q3`'s acceptance.
  - **1. Provider is not part of the re-open key: act.** `reconcile._enrich_gap_step` compared
    `jobs.refusal_model` to `settings.enrichment_llm.model` only, so a switch of `llm_provider`
    (or the Azure endpoint) that keeps the same model string did not re-open a refused note,
    although `stale_enrichment_heads` and `lode reenrich` already treat "same model string,
    different vendor" as a change (`lode-568v.6`, `provider_identity`). Decided: store
    `provider_identity` beside `refusal_model` and compare both. Filed as `lode-7jcp`.
  - **2. External snapshots: reword the `lode status` hint only.** The refusal hint said the
    note is "not retried until the note is edited, the enrichment prompt version changes, or
    `enrichment_llm` is changed", which did not hold for an external snapshot on two of the
    three. The `lode-g9q3` land-review also found the hint overbroad for notes: only an
    `enrichment_llm.model` change re-opens, not any `enrichment_llm` change (until `lode-7jcp`
    adds provider). Decided: this item rewords the hint and nothing more, covering both
    findings. Filed as `lode-eq9t`. Giving externals a gap step was split out as `lode-xuoz`.
    There the maintainer ruled (2026-11-18) to give external snapshots an enrich gap step with
    parity to notes (dead or missing enrichment, an `ENRICH_PROMPT_VER` change, an
    `enrichment_llm` change), because refresh does not reliably re-open a dead external enrich
    job: an identical refetch mints no snapshot and a sub-threshold change carries the dead
    enrichment forward. `lode-xuoz` was closed as superseded by `lode-4kg8`, which implements
    that ruling, has landed, and also reworded the hint to cover external pages.
  - **3. The batch route stamps the model at collect time: act.** `enrich._mark_job_refused`
    records `settings.enrichment_llm.model` when the batch is collected, not the model the batch
    was submitted with (the success path stamps `annotations.model` the same way), so a change of
    `enrichment_llm.model` between submit and collect records a note refused by the old model as
    refused by the new one, which is then never sent to it. Decided: record the model the batch
    was submitted with, on both the refusal and success paths. Filed as `lode-4wgq`.
  - **Not decided here.** Whether `lode-4wgq` also records the provider identity and
    `ENRICH_PROMPT_VER` the batch was submitted with: the batch route reads both at collect time
    too, and item 3's ruling names only the model. Open in `lode-ucpu`, which blocks `lode-4wgq`.
  - **Update (lode-smpk, 2026-11-21, maintainer):** the two questions the `lode-ucpu` Update left
    open in `lode-smpk` are settled. That Update answers "Not decided here" above; find it by its
    lead-in, `**Update (lode-ucpu` (`lode-tikr` tracks where it sits).
    - **1. The provider half of the `lode-ucpu` ruling stands.** `lode-4wgq` still records the
      submit-time provider identity. In production a provider change never reaches a stamp,
      because the poll fails first. Option (c) below still needs the identity, recorded on
      lode's side at submit and readable at collect before any provider call.
    - **2. A mid-batch `llm_provider` switch: option (c).** At collect, compare the stored
      submit-time provider identity with the collect-time `provider_identity(settings)`. On a
      mismatch, dead-letter or re-enqueue the batch's jobs at once instead of polling the old
      handle with the new provider's client and burning `batch_collect_failure_budget`;
      `lode-6pjf` settles which of the two. Either way the old batch's results are discarded,
      and for OpenAI and Azure that batch was already paid for at submit. Not taken: (a) leave
      it: polls fail until `batch_collect_failure_budget` is spent, each a failed `lode work`
      pass, then the jobs are dead-lettered and re-enqueued; (b) collect with the submit-time
      provider (needs that provider's credentials still present). A move between direct OpenAI
      and Azure is not a mismatch: both are `'openai'`.
    - Decision only; the code is `lode-6pjf`'s, which depends on `lode-4wgq`. Until `lode-6pjf`
      lands, the code behaves as in (a), and `lode-4wgq`'s provider-case test must inject the
      collect-time provider.
    - **Update (lode-zqjp, 2026-11-21, maintainer):** `lode-6pjf` has landed and settled item 2's
      "dead-letter or re-enqueue" as re-enqueue. Re-enqueue was the choice of that ticket's
      build, which item 2 left open, not a maintainer ruling; the maintainer's statement, as
      recorded on `lode-zqjp`, is "smpk - yes, add the note." On a stored-vs-collect provider
      mismatch, `collect_enrich_batch` returns the batch's jobs to pending before it builds the
      provider client, and the old handle is never polled. The mechanism is in `docs/storage.md`,
      "Provider change between submit and collect".

## A stale `uv.lock` is fixed by `scripts/update-deps.sh --reconcile`, a no-upgrade mode (decided, lode-trw1)

Maintainer ruling 2026-11-21, option (a). `lode-z5ip` made `scripts/update-deps.sh` the only named
way to regenerate `uv.lock`, but the script only upgraded, so the `nox -s lock_currency` exit-1
message ("run the script") sent someone who had edited one dependency into a whole-lock upgrade.
Decided: `--reconcile` runs plain `uv lock` through the same version-diff, promote, gate and
rollback path, so only what the `pyproject.toml` edit made stale is re-resolved and every other pin
stays. The release-age cutoff ruled for the upgrade modes (`lode-3s4d`, not built when this was
written) does not apply to it, since a reconcile must not downgrade an existing pin, and it excludes
`--package`. The `lock_currency` message, `docs/stack.md`, `docs/onboarding.md` and the script
header all name it. Rejected: documenting `--package NAME` as the reconcile path (no natural NAME
for a removed dependency or a `requires-python` change), and ruling that a whole-set upgrade on
every edit is intended. Not ruled: a green reconcile files the churn-evaluation stub (`lode-i642`)
like any other green run, which for a branch that only added a dependency is a ticket with nothing
to evaluate. Open in `lode-7qo1`.
  - **Update (lode-7qo1, 2026-11-21, maintainer):** option (c). On a green `--reconcile`, the
    churn-evaluation stub files only when an existing pin moved across a minor or major (a range or
    `requires-python` edit); pure additions and removals never file in that mode, so the "Not
    ruled" sentence above no longer holds. `--reconcile` is to be run straight after the
    `pyproject.toml` edit, since a mid-branch unrelated red test rolls the lock back. The
    empty-diff no-op cost (a reconcile with nothing to change still rebuilds `./.venv` and runs
    both gates) is not ruled and is left as is. As built (not part of the ruling's text): the test
    reads the lock diff, not the edit that caused it, so an added dependency that forces an
    existing pin across a minor or major files too, as does a package that gains or loses one of
    several resolved versions; and a ticket that does file still carries the whole version diff,
    additions and removals included.

## A release-age cooldown for lock refreshes (decided, lode-3s4d)

Raised at `lode-1pnt`'s review: `scripts/update-deps.sh` took whatever was newest on PyPI, and the
2026-11-20 refresh pinned releases only hours old (backrefs 8.3.1, platformdirs 4.14.8). Nothing
was wrong with that lock, but a release pulled or found malicious days after publication would
already be hash-pinned.

Maintainer ruling 2026-11-21: a 7-day release-age cutoff, applied to the two upgrade modes
(whole-set and `--package`) only, never to `--reconcile` (`lode-trw1`), with an explicit override
for a security fix that must be taken at once. Built here: the script passes
`--exclude-newer "7 days"`; the override is `--no-cooldown`; the value lives in
[`configuration.md`](configuration.md#lock-refresh-release-age-cooldown-cooldown-in-scriptsupdate-depssh-lode-3s4d).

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

## The anthropic SDK's native OpenTelemetry tracing: leave on or disable (open, lode-sflg)

Raised 2026-11-20 at `lode-1pnt`'s review. The lock refresh moved anthropic 1.4.0 to 1.17.0, which
traces every API call through OpenTelemetry by default (`lode-4uyu`'s audit dates the feature to
1.14.0), so `opentelemetry-api` is now a locked dependency that `import anthropic` loads. Measured
against the locked environment, it is inert: no OpenTelemetry SDK is installed, so the spans are
non-recording and no trace header is added to a request. It would emit only if an SDK and exporter
were installed into lode's environment and a tracer provider registered; span content stays
metadata-only unless `ANTHROPIC_OPEN_TELEMETRY_TRACES_CONTENT_MODE=content` is also set. That path
is outside the [egress log](externals.md#egress-log-auditability). **Open** (`lode-sflg`): leave
the SDK default, or pass `open_telemetry=False` where lode constructs its Anthropic client.
  - **Update (lode-sflg, 2026-11-21, maintainer):** disable. Pass `open_telemetry=False` at every
    site lode constructs an Anthropic client, so the egress log stays the only record of what
    leaves the box. `src/lode/auth.py`'s `build_client` is the only such site (the provider module
    takes the client it is handed), and `tests/test_auth.py` pins that the constructed client has
    tracing off even with `ANTHROPIC_OPEN_TELEMETRY=true` in the environment. The option exists
    in the locked 1.17.0, so this does not wait on `lode-4uyu`'s 2.x bump, whose builder carries
    the kwarg across the construction sites it touches.
  - **Update (lode-pszk, 2026-11-21, maintainer):** floor the `anthropic` requirement at `>=2`,
    with no ceiling. After `lode-4uyu`, 2.x is the only tested SDK major, and `docs/stack.md`'s
    credential-chain order and the 2026-10-21 API version are 2.x behaviour, so a 1.x install
    would contradict documented auth behaviour: a version that demonstrably matters
    ([Dependency locking](stack.md#dependency-locking-lode-g2741)). No `<3` ceiling, since nothing
    shows 3.x breaks lode. This supersedes the ticket's "floor at the first `open_telemetry`
    release" and makes its probe unnecessary (2.12.0 accepting `open_telemetry=False` was already
    verified at `lode-4uyu`'s review).
    - **Measured at review, not part of the ruling:** anthropic 2.0.0, the lowest release the
      floor accepts, constructs a client with `open_telemetry=False` and reports tracing off, the
      same as the locked 2.12.0 (construction only, no request sent).
  - **Update (lode-ucpu, 2026-11-20, maintainer):** the "Not decided here" question is settled:
    widen `lode-4wgq` to also record `provider_identity(settings)` and `ENRICH_PROMPT_VER` as read
    at submit, on the refusal and success paths alongside the submit-time model. Neither
    collect-time window is accepted. The stamps that must name what the batch was submitted with
    are, on a refusal-dead job, `jobs.refusal_model`, `jobs.prompt_ver` and the provider stamp
    `lode-7jcp` adds beside them (not yet landed), and on a success, `annotations.model`,
    `annotations.provider`, `annotations.prompt_ver` and the done job's `jobs.prompt_ver`.
    Decision only; the code is `lode-4wgq`'s.
    - **Prompt version.** A mid-batch upgrade that bumps `ENRICH_PROMPT_VER` would otherwise
      record the old prompt's refusal as the new prompt's, and the old prompt's enrichment as
      current.
    - **Provider: the window the ticket described is not reachable as the code stands**
      (technical review, read against trunk `2f338dc7`). The ticket said a provider switch
      between submit and collect records a refusal as the new provider's and never sends the
      note to it. `collect_enrich_batch` builds its client from the collect-time settings and
      nothing records which provider minted `jobs.batch_handle`, so after an `llm_provider`
      switch the old provider's handle is polled with the new provider's client and the poll
      raises before any stamp is written. At `batch_collect_failure_budget` consecutive failures
      the jobs go dead as ordinary failures and reconcile re-enqueues them under the new
      provider. The ruling was made before this was known. Whether its provider half stands,
      and what a mid-batch provider switch should do, is open in `lode-smpk`; until that is
      decided, `lode-4wgq`'s scope is as ruled.
  - **Update (lode-smpk, 2026-11-21):** both questions are settled. The ruling is the `lode-smpk`
    Update on the `lode-vlok` entry, the entry the `lode-ucpu` Update above belongs to
    (`lode-tikr`).
- **/land SKILL.md does not carry a "search bd before filing" step; the rejected reasoning lives here
  (`lode-9t7u`, moved out of `.claude/skills/land/SKILL.md` by `lode-w18a.8`, 2026-11-20).** The
  skill keeps the one-line warning "Do not add a search-then-file step (rejected, lode-9t7u)". The
  reasoning that used to sit beside it:
  - *Rejected alternative: "search bd before filing".* The intuitive fix, and the weakest
    available. It codifies the improvised filing path instead of removing it, expanding /land's
    scope in the one direction its charter (surface, don't decide) says it should not go. It also
    aims at a step that never happened: all three filings (`lode-95yo`, `lode-3kdm`, and the
    finding that became `lode-v4rk`) created the ticket **first** and searched afterwards or not
    at all; `lode-3kdm`'s close note records a pass that "searched bd only AFTER creating". A
    search-first caveat only binds an agent already consulting the skill's filing guidance, and an
    agent improvising a filing path the skill does not sanction is, by construction, not that
    agent, so the caveat would have prevented none of the three. And it is prose discipline layered
    onto a skill file already saturated with prose, where the two dedup mechanisms this repo
    actually relies on are structural instead: `/epic-audit`'s `epic-audited` label and `/sweep`'s
    durable digest issue. Do not reintroduce a search-then-file step on the strength of this being
    re-derived as "the obvious fix"; it was considered and rejected.
- **code-reviewer.md rule inventory amended before the `lode-w18a.9` cut: repeats collapsed to one
  entry, 12 unpinned rules and 7 short pins fixed (`lode-w18a.10`, 2026-11-21, maintainer ruling).**
  `lode-w18a.5` added the approved 111-entry inventory to `tests/instruction_rules.json`; its review
  found that the list pinned retellings of one rule as separate entries (which `lode-w18a.9` may not
  delete to make a cut fit) and left distinct rules unpinned (which a cut could remove with the gate
  green). The amended list goes back to the maintainer for re-approval (`lode-9d9t`) before
  `lode-w18a.9` cuts.
  - **Decision 1: option (b), collapse each repeated rule to one entry**, pinned on the copy that
    should survive the cut. Chosen over keeping the list as approved, which would have left the
    repeats un-cuttable. Entries removed (16) and the entry that now carries each rule:
    `never-land-no-merge-close-push-trunk`, `ap-never-commit-beads-jsonl` into `never-write-trunk`
    (its phrase now runs on to the `.beads/*.jsonl` clause);
    `ready-for-code-review-label-guard` into `only-ready-for-code-review-tickets` (phrase extended
    through "I stop and report"); `ap-no-external-tracker-writes` into `no-external-tracker-write`;
    `ap-no-worktree-remove-of-own` into `never-clean-up-own-launch-worktree`;
    `gate-foreground-no-run-in-background-no-monitor`, `no-deferring-closing-message` and
    `run-every-gate-foreground-read-output` into `never-background-gate-or-end-turn-pending`;
    `technical-review-by-non-author` into `ap-never-review-own-build` (kept because the ruling also
    asks for that pin to be lengthened); `ap-no-ready-for-land-on-red-or-escalation` into
    `gates-green-before-ready-for-land` and `escalation-remove-label-add-land-escalated` (its
    phrase now starts at "**do not** mark `ready-for-land`");
    `ap-never-drive-builders-worktree` into `review-in-own-launch-worktree-not-builders`;
    `ap-no-gold-plating` into `simplest-thing-review-removes-overdesign`;
    `ap-no-skipping-code-review-or-unverified-findings` into the `code-review-*` entries and
    `no-handrolled-substitute-for-code-review`;
    `ap-no-invoking-correctness-review-workflow` into `no-correctness-review-workflow`;
    `ap-discovered-from-for-blocked-followup` into the new
    `blocked-followup-is-blocks-not-discovered-from`, pinned on step 4's copy of the rule (the
    `out-of-scope-work-own-bd-issue-deliberate-dep-type` pin stops before it);
    `ap-assuming-launch-worktree-clean` into `isolation-guard-first-action`,
    `recycled-worktree-guard-before-fetch`, `isolation-failure-stop-no-self-rescue` and
    `script-exit-127-126-bootstrap-gap-stop`. `ap-no-empty-diff-review` stays: no earlier entry pins
    it.
  - **One anti-pattern bullet is not a pure repeat, so part of it keeps a pin** (found in technical
    review). The "do not invoke the Workflow" half of the `correctness-review` bullet repeats step 4,
    but its last sentence (do not ask for pre-computed findings, do not caveat the review for the
    Workflow's absence, do not lower scrutiny) is stated nowhere else in the file. The new entry
    `ap-workflow-absence-no-caveat-no-lowered-scrutiny` pins that sentence. With it and the
    `blocks` entry above, the list is 111 entries again.
  - **Decision 2: an entry for each of the 12 unpinned distinct rules** (14 entries, since the
    "Nonzero means STOP (lode-6wgc)" line and the off-trunk merge-base clause each occur at two
    sites): the rescue ref named in the hand-off; the quick-card "flag violations" row; never
    recording a `land_head` the remote lacks; amend-the-reformat and never gating a tree still being
    edited; quoting the mermaid message instead of inventing a cause; the STOP lines; the stacked
    branch merge-base; `check-review-head.sh` exits 2 and 4; a non-Fable announced ID; flagging
    uncertainty; no separate `git fetch` before the checkout script; and the pre-`lode-0yfn` pytest
    fallback.
  - **Smaller points:** the pins of `escalation-annotate-and-dolt-push`,
    `no-dangerously-disable-sandbox-retry`, `review-head-malformed-note-not-drift`,
    `all-three-buckets-last-gate`, `env-builds-itself-no-shared-build-state`,
    `docs-nit-file-repo-relative` and `ap-never-review-own-build` are lengthened so each runs through
    the operative part of its rule. Every phrase matches exactly once in `code-reviewer.md`, outside
    any fenced block.
  - **Update (lode-w18a.11, 2026-11-21, maintainer):** the amended inventory is approved with these
    changes, built as an edit to `tests/instruction_rules.json` (`lode-w18a.10` and `lode-low0` had
    both landed). Both `Nonzero means STOP (lode-6wgc)` pins are kept (two separately pinned
    re-assert steps, worded differently). The stacked-branch merge-base keeps only
    `stacked-branch-off-trunk-merge-base-code-review`; `stacked-branch-off-trunk-merge-base-hand-pass`
    is dropped (one rule stated twice). The new `background-gate-means-listed` entry pins the list of
    means in the background-gate bullet (no `run_in_background: true`, no `Monitor`, no `&`/`nohup`,
    no closing message that defers the result), so the cut cannot drop it with the gate green. Both
    technical-review additions (`blocked-followup-is-blocks-not-discovered-from`,
    `ap-workflow-absence-no-caveat-no-lowered-scrutiny`) are accepted, and collapsing
    `technical-review-by-non-author` onto `ap-never-review-own-build` is accepted (the intro copy,
    "The split is the point: ...", then line 21 of `code-reviewer.md`, becomes cuttable). The two
    `lode-low0` rules get entries, `ruling-record-mechanism-traced-or-labelled` and
    `decision-ticket-failure-traced-before-filing`, each phrase matching once outside fenced blocks.
    The `code-reviewer.md` inventory is 113 entries (the 111 above, minus one, plus three). The two
    criteria (one entry per repeated rule, on the surviving copy; a pin runs through the operative
    part of its rule) apply to every inventory and are stated in `docs/agents-workflow.md`. No
    further re-approval is needed: closing `lode-w18a.11` unblocks `lode-w18a.9`.

## A derived page strips a bd-id-anchored link but keeps the prose parenthetical around it (decided, lode-v4k1)

Raised 2026-11-21 at `lode-cav3`'s review. `_strip_dev_asides` in `scripts/generate_derived_docs.py`
matched its maintainer-aside marker (a bd id, `show=False`, a `.py` path) over a span's raw text,
link URLs included. Most deep-link anchors into `configuration.md` and `stack.md` carry a bd id
because the headings read `(decided, lode-xxxx)`, so a link's `(url)` half was dropped as an aside
(leaving an orphaned `[label]`, unwrapped to plain text), and a prose parenthetical whose only bd
id sat inside a link URL was dropped whole. Options were (a) leave it, (b) match visible text only
and keep the link, rewriting same-page fragments, (c) keep stripping links but stop dropping the
whole parenthetical.

**Decided (maintainer, 2026-11-21): (c).** A link whose URL carries a marker is unwrapped to its
label before the aside pass, so the marker inside a URL no longer drops the surrounding prose
parenthetical. Derived user pages do not link out to unpublished maintainer docs. A parenthetical
whose visible text carries a marker is still dropped. `docs/stack.md`'s "Derived reference pages"
states this; the old orphan-`[label]` unwrap is gone because no `(url)` half is dropped any more,
which also stops it eating the brackets of backticked TOML table names such as
`[cli.theme.styles]` in `docs/settings.md`.

The generator is narrower than the ruling's sentence on maintainer docs: a link with no marker in
its URL is emitted as written, as it was before, whether or not its target is published (the theme
rows in `docs/settings.md` still link `decisions.md`).

**Not in the ruling; settled at the technical review of `lode-v4k1`.** A parenthetical that holds
nothing but a marker-URL link, such as `([storage.md](storage.md#...-lode-aor))`, is dropped whole,
as it was before this change. The ruling speaks of a prose parenthetical, and this one has no
prose. As first built it was unwrapped like any other, which ended five `docs/settings.md` rows
with `(storage.md)`, `(externals.md)`, `(stack.md)` twice, and, on the `enrichment_llm` row,
`(below)`, pointing at a "Model provenance" section the page does not carry.

## A detached `lode-ucpu` Update stays where the union merge put it (decided, lode-tikr)

Maintainer ruling 2026-11-21. `lode-ucpu`'s Update sits under the `lode-sflg` `##` section, the
second of two that `lode-1pnt` appended at EOF, instead of on the `lode-vlok` entry it answers:
`/land`'s union merge placed it after them (incident: `MISTAKES.md`, 2026-11-21). Three rulings.
**The detached Update:** leave it; `lode-smpk`'s pointer Update on the `lode-vlok` entry is the
repair. No verbatim move past `check-decisions-no-silent-rewrite.sh`, which exits 1 on a move.
**A repeat:** the detachment is recorded as a third union-driver failure mode in an Update on the
`lode-4jtc.1` entry, and the merging stages get a by-hand check (`lode-l8b7`); no post-merge gate.
**The `##` headings:** fix the attribution in the docs index's chunker, so that entries after a
`##` heading in this file are not all attributed to that heading (`lode-skv8`); the log stays
append-only. The ruling names `scripts/docs_index_query.py`; the chunker it loads is
`scripts/docs_index_chunker.py`. Decision only; the builds are `lode-l8b7` and `lode-skv8`.
  - **Update (lode-pqhhx, 2026-11-27, maintainer):** "leave it" is superseded for one case only,
    the migration of this file to one file per entry (epic `lode-ebayj`). The migration moves
    `lode-ucpu`'s Update to the entry it answers (`lode-vlok`), through a row in the override
    table of `scripts/migrate_decisions.py` (`lode-ebayj.8`). The reason recorded with the
    ruling: the guard that "leave it" rested on does not apply to a one-time migration. Read in
    the guard at review: `check-decisions-no-silent-rewrite.sh` diffs `docs/decisions.md` and
    nothing else, and the cutover (`lode-ebayj.4`) is to remove that file. By the same ruling
    `lode-smpk`'s pointer Update under the `lode-sflg` heading is kept word for word, so in the
    migrated files its "the `lode-ucpu` Update above" has no such Update above it. Wording by
    the `lode-ebayj.8` reviewer, 2026-11-28.

## The trace-before-filing and trace-before-recording rules stay scoped as built (decided, lode-51cz)

Raised 2026-11-21 at `lode-low0`'s technical review. `lode-low0` put two rules in
`.claude/agents/coding.md` and `.claude/agents/code-reviewer.md`: trace a failure in the code before
filing a ticket that asks the maintainer to decide about it, and record a claimed mechanism in this
file only once traced or labelled as the ticket's claim. The question was whether to widen them on
three points, none with an observed incident: (1) the other doors to the maintainer, `ESCALATION:`
notes on an existing ticket and the decision tickets `/epic-audit` and `/land` file; (2) records
other than this file (design docs, docstrings, commit messages); (3) claims about bd, git, the
harness or a provider API, which have no lode code path to trace.

**Decided (`lode-51cz`, 2026-11-21, maintainer):** option (a) on all three points. The `lode-low0`
rules stay scoped as built, with no widening to `ESCALATION:` notes, `/epic-audit` or `/land`
decision filings, records beyond this file, or claims with no lode code path. Reason: no incident has
been observed through any of them, and epic `lode-w18a` is cutting these same instruction files.
Revisit only on an observed incident. No build ticket.

## `/land` orders a marker-adding branch ahead of the rest of its batch; cross-batch detachment still ships (decided, lode-w7gp)

Raised 2026-11-21 at `lode-l8b7`'s technical review. `lode-l8b7` adds the by-hand check from the
`lode-tikr` ruling to `/land`'s batch merge: after the merge, confirm each Update marker still
follows the entry it corrects, and report one that does not. As built, `/land` only reports, so a
detached marker lands every time it is found and, after the push, can be repaired only by a pointer
Update (the `lode-ucpu` case). The question was whether `/land` should do more than report. The
options were (a) leave it as built, (b) kick a branch whose marker the merge detached back
`needs-rebase`, (c) order marker-adding branches ahead of the rest of the batch, and (d) report and
also write the pointer Update text as a ready patch.

**Decided (`lode-w7gp`, 2026-11-21 and 2026-11-22, maintainer):** option (c). Option (b), the
kick-back, is revisited only on an observed cross-batch incident. The maintainer's two statements
in full: on 2026-11-21, "w7gp - go with (c)"; on 2026-11-22, "endorse the revisit-(b) line." The
line endorsed is in the ticket's note on the first statement, written by the `/code` session that
took it: "(b) kick-back is not built; revisit only on an observed cross-batch incident." Once
`lode-g78l` lands, `/land`'s Section 3a orders any accepted branch that adds an Update marker to
`docs/decisions.md` ahead of the other branches in the batch; until then Section 3a has no such
rule. The mechanism is the one in the `lode-4jtc.1` entry's `lode-tikr` Update: union writes the
receiving side's lines first, so a marker merged before a same-batch EOF append stays attached to
its entry.

**Accepted limit**, as the ticket stated it for option (c): same-batch collisions only. When the
EOF append is already on `trunk` from an earlier batch (the cross-batch case), the merge still
detaches the marker; that case still ships and is reported by the `lode-l8b7` by-hand check, which
stays as built. Not every same-batch collision is covered either: see the trace below, which is
not part of the ruling.

**Not taken:** (a), (b) and (d). Neither statement gives reasons. The ticket description carries
(b)'s cost and what was not checked about it.

**Traced at technical review, not part of the ruling.** Scratch repo, this file `merge=union`,
real `git merge --no-ff` in batch order; `lode-tikr`'s review had traced the first case with
`git merge-tree`. "Last entry" means the file's last entry before the batch.

- A branch with a marker on the last entry, then a branch with an EOF append: the marker stays on
  its entry. In the other order it lands under the appended section. This is the case the ruling
  orders.
- As above, but the appending branch also adds a marker, on the last entry or on an older one.
  Both branches are then marker-adding, and the ruling does not order them. If the appending
  branch merges first, the other branch's marker on the last entry lands under the appended
  section. A branch that corrects an entry with a new entry, plus the marker the preamble's
  `lode-llxw` rule requires, has this shape.
- Two branches that each add a marker on the last entry and an EOF append: in either order, the
  second branch's marker lands under the first branch's section.

The `lode-l8b7` check still reports the last two. Not ruled on: an order between two marker-adding
branches, and how marker-first sits with Section 3a's base-before-dependent order. Both are noted
on `lode-g78l`.

Decision only; the build is `lode-g78l`, an edit to Section 3a of `.claude/skills/land/SKILL.md`.

## coding.md rule inventory amended before the `lode-w18a.12` cut (decided, lode-w18a.13)

Maintainer ruling 2026-11-23, on a review finding from `lode-w18a.6`. The `coding.md` inventory in
`tests/instruction_rules.json` (78 entries: the 77 that `lode-w18a.6` added, approved as is, and one
older) did not meet the two criteria in `docs/agents-workflow.md` (one entry per repeated rule,
pinned on the surviving copy; a pin runs through the operative part of its rule). The ruling: amend
the list, scoped as below, with no cut to `coding.md`. The alternative on the ticket was to keep the
list as approved and record the exception. The amended list goes back to the maintainer for
re-approval (`lode-9d9t`) before `lode-w18a.12` cuts; that gate is the human ticket `lode-mkmn`,
which blocks `lode-w18a.12`. The `coding.md` inventory is now 84 entries: 78, minus 18 collapsed,
plus 22 for the unpinned rules, plus 2 added in technical review.

- **Decision 1: repeats collapsed to one entry.** Removed, with the entry that carries each rule:
  `ap-reviewing-own-build` (`never-review-own-work`), `ap-working-on-trunk` (`never-edit-on-trunk`),
  `ap-committing-jsonl` (`never-write-trunk`; its `bd import` sentence has its own entry, below),
  `ap-removing-worktree-fresh-build` (`must-not-remove-worktree`), `bp-file-issues-before-coding`
  (`bd-only-tracker`, whose pin now runs through the 2-minute rule), `ap-decision-in-bd-note`
  (`design-decisions-are-doc-edits`), `handoff-clean-tree-assert` and `ap-ready-on-dirty-tree`
  (`never-hand-off-dirty-worktree`), `ap-external-tracker-writes` (`no-external-tracker-write`),
  `ap-skipping-guards` (`isolation-guard-first-action`; its bootstrap-gap and no-self-rescue halves
  have their own entries), `design-check-before-write` and `ap-design-overwrite`
  (`design-nonempty-never-write`), `ap-silent-scope-expansion` (`track-discovered-work`),
  `bp-only-blocks-gates-dispatch` and `ap-filing-blocked-as-discovered-from`
  (`blocked-followup-uses-blocks`), `ap-deps-blocks-inversion` (`never-create-deps-blocks-form`),
  `ap-ready-on-red-or-escalation` (`escalation-label-and-note` and `gates-green-before-handoff`),
  and `bp-one-task-per-session` (`one-task-per-worktree`; the ticket called this one arguable).
  Where the ticket named three copies of one rule, the survivor is the non-negotiables or step copy,
  not the anti-pattern copy: the ruling's Decision 3 calls the step copy the surviving one.
  `one-task-per-worktree` and `must-not-remove-worktree`, which the ticket listed as one group, both
  stay, because they pin different rules (one task per worktree; do not remove it).
- **Two collapsed copies are not pure repeats, so part of each keeps a pin** (added in technical
  review; the maintainer accepts or drops them at `lode-mkmn`). Step 9's clean-tree paragraph also
  says what to do when the tree is dirty at hand-off: go back to step 6 (commit, re-gate, re-push).
  The surviving non-negotiable says only "commit the remainder and re-check", so the re-gate is
  stated nowhere else; `handoff-dirty-tree-back-to-step-6` pins it. The "Working on `trunk`"
  anti-pattern bullet also forbids committing on any branch but the task's worktree branch, stated
  nowhere else; `commit-only-on-task-worktree-branch` pins that half. Run at review on a scratch
  copy of `coding.md`: with either passage removed, the gate stays green on the list as built and
  fails on this one.
- **Decision 2: 22 entries for the 16 unpinned distinct rules** (some items needed more than one):
  isolation failure is a full stop; guard-script exit 127/126 is a bootstrap gap; both `STOP
  (lode-6wgc)` lines; the rescue ref named in the report; never `git worktree unlock .`; the list of
  ways a gate must not be backgrounded; docs-nit `--file` is repo-relative and the exit-1
  duplicate-collector stop; a missing `uv`, and the pre-`lode-0yfn` pytest fallback; quoting the
  mermaid message; revert to the last green commit on escalation; flag uncertainty; never `bd
  import` the JSONL; CLAUDE.md wins; say so when the announced ID is not Sonnet; the `handoff-sha.sh`
  exit codes and the final report's contents; and the three rebase-pickup anti-pattern bullets.
  Two of those, merge never rebase, and no force-push with a re-fetch and re-merge on a rejected
  push, are pinned on the anti-pattern bullets themselves, the only copies that state them as
  prohibitions (`git rebase` and `--force` are named nowhere else in the file), so `lode-w18a.12`
  keeps both bullets. The third, escalate a genuine conflict, is pinned on the Rebase pickup
  section's copy. `lode-w18a.7` moves that section out of `coding.md`, so it repoints the `file` of
  each entry whose text it moves. At review the pins for the isolation full stop, the rescue ref,
  the final report and the two rebase bullets were lengthened to cover the whole instruction (the
  rebase pins now start at the bullet's lead, which is the prohibition).
- **Decision 3: seven short pins lengthened, two moved.** Lengthened: `never-write-trunk`,
  `trace-failure-before-decide-ticket`, `human-or-epic-ticket-stop`, `free-text-dispatch-files-issue`,
  `claim-idempotent-backstop`, `gate-buckets-builder-subset`, `escalation-label-and-note`. Moved onto
  the step copy: `ap-pushing-on-failing-gate` (now `gates-green-before-handoff`, on "Gates must be
  green before I hand off") and `ap-blocking-parallel-batch` (now
  `surface-escalation-async-never-block-batch`, on step 9's "surface it in my final message"). The
  bold-lead and heading-only pins and `bp-heartbeat` are left as built, per the ruling
  (`bd-only-tracker` is lengthened under Decision 1, above).

Every phrase matches exactly once in `coding.md` outside fenced blocks
(`tests/test_instruction_rule_inventory_gate.py` is green).

  - **Update (lode-mkmn, 2026-11-23, maintainer):** the amended inventory is re-approved with one
    addition, built by `lode-w18a.14` as an edit to `tests/instruction_rules.json`; `lode-w18a.14`
    blocks `lode-w18a.12`. Both pins added in technical review,
    `handoff-dirty-tree-back-to-step-6` and `commit-only-on-task-worktree-branch`, are kept. The new
    entry `parent-child-related-do-not-gate-dispatch` pins the clause of the "Use the right
    dependency type" best-practice bullet from "`parent-child` *groups*" through "none of those
    three block `bd ready`." That clause is the only place `coding.md` explains `parent-child` and
    `related` (`lode-c0t3`), and Decision 1 left it unpinned when it collapsed
    `bp-only-blocks-gates-dispatch`. "Declare blockers up front so `bd ready` stays honest." and
    "start fresh often" (in the "One task per session" bullet) stay unpinned, and `lode-w18a.12` may
    cut them. The `coding.md` inventory is now 85 entries.

## code/SKILL.md rule inventory amended to the two criteria, no cut (decided, lode-w18a.19)

Maintainer ruling 2026-11-24, on a review finding from `lode-w18a.18`. The `.claude/skills/code/SKILL.md`
inventory in `tests/instruction_rules.json` (175 entries, approved before the `lode-w18a.18` cut) did
not meet the two criteria in `docs/agents-workflow.md`: eight rules were pinned on two copies, three
pins stopped before the operative part, and two sentences restored at `lode-w18a.18` review had no pin.
The ruling: amend the list, with **no cut** and no second `/code` watch period. The alternative on the
ticket was to keep the list as approved and record the exception. `.claude/skills/code/SKILL.md` is
byte-identical to `trunk` (`git diff --stat` lists only `tests/instruction_rules.json` and this file).
A later cut stays possible under the amended list, filed separately. The amended list goes to the
maintainer for re-approval (`lode-9d9t`) at `lode-w18a.20`. The `code/SKILL.md` inventory is now 188
entries: 175, minus 8 collapsed, plus 21 added. 38 approved pins were lengthened and 2 were
re-anchored. The technical review changed the list as built; the "Technical review" bullet says how.

- **Decision 1: eight pairs collapsed to one entry, judged pair by pair.** The rule of `lode-w18a.11`:
  two pins only where the orchestrator acts at each site. Removed, with the entry that carries each
  rule:
  - `notes-step0-skips-phase2-never-dispatch-reviewer` (`step0-no-phase2-reviewer-for-pickup`). Step 0
    is where the orchestrator dispatches; the Notes sentence is a restatement.
  - `nits-open-successor-at-claim-any-path` (`claim-docs-nits-successor-collector`, lengthened through
    "an explicitly-named id included"). The step 2 copy is a pointer ("the claim call below ... is
    where this actually runs"); the successor is opened only at the step 3 claim, where the command
    sits. The rest of the step 2 callout keeps three pins (Decision 2): the tail of that same sentence,
    which is the only sentence in the file that says outright that an explicitly-named dispatch skips
    the threshold gate, and the two sentences after it.
  - `notes-phase2-runs-no-correctness-workflow` (`no-correctness-review-workflow`, the Phase 2 copy).
  - `phase2-reviewer-branch-derives-reclaim` (`reclaim-derived-from-ticket-id`, in the step 0 reclaim
    block, which is the only copy of the reclaim; lengthened, it now starts at "I don't need the agent
    to tell me which worktree was its own" and runs through the branch name and the derivation). The
    Phase 2 pointer keeps its own pin, `phase2-reclaim-reviewer-worktree-per-ticket`, since the
    orchestrator runs the reclaim at that site.
  - `notes-reclaim-must-not-touch-fresh-build-worktree` (`reclaim-never-touches-builder-worktree`,
    lengthened through "so it stays for `/land` to reclaim on a clean land"). The ticket did not list
    `notes-fresh-build-worktree-kept-until-land`, so it stays as built.
  - `notes-step0-push-stays-fast-forward-after-conflict` (`step0-merge-keeps-push-fast-forward`,
    lengthened through "so the push back is an ordinary fast-forward", and
    `step0-expect-merge-to-conflict`, lengthened through "and resolving it keeps the push a
    fast-forward all the same", which is where the "stays true after a conflict" half lives).
  - `notes-fan-out-within-one-invocation` (`more-parallelism-same-invocation`, the topology callout).
    That callout's other sentence, "Fan-out ... is safe and encouraged within a single invocation",
    states the same rule and has no pin.
  - `cap-one-shared-budget` (`cap-shared-across-all-dispatch-sources`, lengthened through "builders and
    reviewers are not separate pools"). The removed pin was the callout's heading words.
  - None of the eight was kept as two pins. The ticket named pairs 2 and 4 as the likeliest; at both,
    the second copy is a pointer or a restated derivation, not a site with a command of its own.
- **Re-anchored (2):** `step0-empty-sweep-is-not-error` and `step1-empty-sweep-is-not-error` pin one
  byte-identical sentence at two steps, so no phrase can match it once without a neighbour. Both pins
  stay, as the ruling asks for each to be re-anchored. Each now starts at the rule and ends in the
  element after it: step 0's at the `<a id="reclaim"></a>` line (an anchor the `#reclaim` links need
  anyway), step 1's at the first words of the next sentence's bold lead ("**Reclaim each reviewer's",
  in the same paragraph; `step1-reclaim-each-reviewer` already pins those words). Neither starts in an
  unrelated sentence. The trailing neighbour is the one cost: moving that anchor, rewording that lead,
  or putting text between the sentence and its neighbour turns the gate red for a rule that did not
  change.
- **Decision 2: 2 restored sentences and 19 further unpinned rules, 21 added entries in all.** The two
  sentences restored at `lode-w18a.18` review: `nits-successor-runs-at-the-claim-call-below` (step 2)
  and `phase2-reviewer-worktree-already-on-origin-nothing-lost` (Phase 2). Then a full pass over the
  file for rules with no pin. Added: `cap-env-reread-each-invocation`,
  `step0-prompt-checkout-land-branch-script`,
  `step0-prompt-refresh-land-head-and-rebase-pickup-note`, `reclaim-covers-every-worktree-of-ticket`,
  `step1-derived-sha-write-and-dispatch`, `step1-derive-is-backstop-resolution-time-write-is-norm`,
  `epic-debate-gate-unblock-by-debating-or-label`,
  `nits-successor-explicit-id-skips-threshold-gate-but-still-needs-it`,
  `nits-successor-never-contends-with-append-create-on-zero`, `phase1-fan-out-collect-each-result`,
  `phase1-builder-prompt-no-self-review-merge-close-push`, `phase1-builder-prompt-escalate-on-decision`,
  `phase1-builder-prompt-red-gate-fix-hand-off-only-green`,
  `phase2-prompt-checkout-land-branch-script`, `phase2-prompt-own-correctness-pass-verifies-each-finding`,
  `phase2-prompt-simplify-regate-push-swap-never-merge-close-push-trunk`,
  `phase2-give-reviewer-useful-context`, `step5-relay-per-ticket-contents`, and
  `notes-docs-nits-skill-only-relays-in-summary`. The two checkout-script entries (step 0 prompt and
  Phase 2 prompt) are two sites, each a prompt the orchestrator writes. Not pinned on purpose: rationale
  and measurements (the crash account, the `/proc/meminfo` formula numbers that the file itself says
  may lag the script, the workflow cost figures, the harness lock measurement), pointers to other docs,
  and the frontmatter description. Whether those are rules is a judgment call; the maintainer may add
  any of them at `lode-w18a.20`.
- **Decision 3: 38 pins lengthened through the operative part.** They are the 3 the ticket named, the
  6 marked "lengthened" in Decision 1, 22 found in the build's pass, and 7 found at technical review.
  The three the ticket named: `notes-ambiguous-argument-ask-user` (now through "ask the user before
  dispatching rather than guessing"), `step5-report-cap-throttle` (through "say so", and on through the
  cap value and queue drain), and `phase1-coding-launches-off-origin-trunk` (through "on its own branch
  off `origin/trunk` HEAD"). The 22: `step0-tell-it-rebase-pickup` (names `rebase-pickup.md`),
  `step0-prompt-regate-all-three-buckets`
  (the bucket list and why), `step0-dispatch-concurrently-under-cap` and
  `step1-dispatch-concurrently-under-cap` (the background dispatch and the cap),
  `reclaim-orchestrator-does-it-not-batched`, `reclaim-safe-on-both-outcomes`,
  `step2-single-resolves-pick-itself`, `step2-several-ids-independent-only`,
  `step2-nothing-survives-dispatch-nothing`, `epic-debate-gate-report-every-skip` and
  `nits-threshold-gate-report-skip` (both now start at "Keep every `BUILD`"), `cap-queue-overflow`
  (starts at "Track how many dispatched agents are still in flight"),
  `phase2-land-escalated-skip-never-resume`, `phase2-reviewer-cadence-matches-build`,
  `phase2-reclaim-reviewer-worktree-per-ticket`, and the step 5 pins
  `step5-relay-builder-escalation`, `step5-relay-reviewer-escalation`,
  `step5-fan-out-per-ticket-roll-up`, `step5-report-step0-sweep`, `step5-report-step1-sweep`,
  `step5-report-all-auto-select-skips` and `step5-reclaim-one-line-tally`. The 7 found at technical
  review: `step0-dispatch-coding-per-hit-no-isolation`, `phase1-dispatch-coding-per-task-no-isolation`
  and `phase2-dispatch-code-reviewer-no-isolation` (each now runs through "no call-site `isolation`
  option"; the Phase 1 copy is the one the file calls the reference statement for all four dispatch
  sites, and no pin covered those words there), `phase2-reviewer-code-review-medium-never-fix-comment`
  (it pinned only the parenthetical; now starts at "Run `/code-review` at effort medium against
  `trunk...HEAD` first"), `phase2-reviewer-escalates-only-on-decision-or-worse` (now starts at
  "Escalate"), `step0-prompt-mechanical-conflict-resolved` (through "resolve it directly with `Edit`
  and continue, then finish the same way") and `step2-no-argument-or-all-ready-fans-out` (through the
  fan-out across the independent, unblocked frontier). Bold-lead and heading-only pins stay as built
  (`lode-w18a.13` precedent). Many approved pins end where a source line ended; those stay where the
  rule's operative words fall inside the pin.
- **Technical review: what it changed in the list as built, and what it left for `lode-w18a.20`.**
  - Three entries the build added are dropped (24 added became 21), because each restates a rule
    another entry carries, which is what criterion 1 rules out: `fan-out-safe-within-one-invocation`
    (same callout and same rule as `more-parallelism-same-invocation`, the carrier Decision 1 names for
    pair 7), `step2-filter-before-fan-out-single-takes-top` (its two halves restate
    `step2-no-argument-or-all-ready-fans-out` and `step2-single-resolves-pick-itself`, both lengthened
    here; the `lode-w18a.18` cut removed the priority-order sentence from that callout as a repeat of
    the `--single` bullet), and `phase2-stalled-never-send-reviewer-into-unverified-worktree` (restates
    `phase2-dispatch-reviewer-only-if-both-checks-pass`, a few lines above it). None of the three
    was ever an approved entry; the maintainer may restore any of them.
  - Two of the build's new pins are lengthened: `step1-derive-is-backstop-resolution-time-write-is-norm`
    pinned a predicate with no subject and now starts at "(b), the resolution-time write in";
    `phase2-give-reviewer-useful-context` stopped inside its list and now runs through "any specific
    claim worth checking."
  - Kept, though it is the tail of the step 2 sentence whose lead Decision 1 unpinned:
    `nits-successor-explicit-id-skips-threshold-gate-but-still-needs-it`. Its "still needs this" half
    repeats the step 3 pin; its other half is the sentence the `lode-w18a.18` review relied on when it
    accepted cutting the scope parenthetical from the docs-nits callout.
  - **Left as approved: repeats outside the eight pairs the ruling named.** Removing an approved entry
    beyond the ruling's list is the maintainer's call, so these still have two entries each, and
    criterion 1 is met for the eight pairs, not for the whole file:
    `notes-no-reviewer-for-build-time-escalation` (also `phase2-land-escalated-skip-never-resume`),
    `notes-reviewer-pickup-worktree-reclaimed-by-me` (also `reclaim-immediately-either-outcome`),
    `notes-fresh-build-worktree-kept-until-land` (also `reclaim-never-touches-builder-worktree`),
    `notes-two-phases-in-order` (also `skill-launches-in-order`), and
    `notes-nothing-merges-no-self-review` (also `neither-review-is-authors` and
    `producer-never-writes-trunk`). `notes-docs-nits-skill-only-relays-in-summary`, added here, pins
    the operative sentence of the bullet whose bold lead `notes-docs-nits-relay-only` pins: one rule,
    two entries, because bold-lead pins stay as built. This list is a reading at review, not a search.
- **Not checked:** whether the pass found every unpinned rule, and whether more repeats than those
  listed above are pinned twice. Both were a read of the whole file against the pins, not a mechanical
  check, and "distinct rule" is a judgment (see Decision 2).

Every phrase matches exactly once in `.claude/skills/code/SKILL.md` outside fenced blocks
(`tests/test_instruction_rule_inventory_gate.py` is green).

  - **Update (lode-w18a.21, 2026-11-25, maintainer ruling recorded on `lode-w18a.20`):** the amended
    inventory is approved with one named amendment, built here as an edit to
    `tests/instruction_rules.json`; no further re-approval and no cut follows. The repeats listed
    above as "Left as approved" are collapsed: six `code/SKILL.md` entries are removed, each
    repeating a rule another entry still pins (each carrier was read in place in the file before
    removal, and again at technical review). Five have a main-body carrier:
    `notes-no-reviewer-for-build-time-escalation` (`phase2-land-escalated-skip-never-resume`),
    `notes-reviewer-pickup-worktree-reclaimed-by-me` (`reclaim-immediately-either-outcome`),
    `notes-fresh-build-worktree-kept-until-land` (`reclaim-never-touches-builder-worktree`; Decision
    1's "so it stays as built" for that entry no longer holds), `notes-two-phases-in-order`
    (`skill-launches-in-order`), and `notes-nothing-merges-no-self-review`
    (`neither-review-is-authors`, `producer-never-writes-trunk`). The sixth is
    `notes-docs-nits-relay-only`, whose bold lead pinned the same rule as
    `notes-docs-nits-skill-only-relays-in-summary` on the same Notes bullet; the latter stays
    because it carries the operative words ("this skill only relays that it happened"). The ruling
    names these six only: every other bold-lead pin stays as built. The three entries dropped at
    technical review stay dropped, and the `step0-empty-sweep-is-not-error` /
    `step1-empty-sweep-is-not-error` pins are accepted as re-anchored, their neighbour-text
    brittleness included. The `code/SKILL.md` inventory is now 182 entries (188 minus 6). Criterion
    1 is met for every repeat the review listed; the ruling accepts as a limit that completeness of
    the pin set and of the repeat list was judged by reading, not checked mechanically.
    `.claude/skills/code/SKILL.md` is byte-identical to `trunk`, so there is no watch period.

## Bash `git commit`/`merge`/`push` and `nox` on `trunk` ask, except under a live `/land` lock (decided, lode-21sxk)

Ruling source: `lode-8uh71` (maintainer, 2026-11-25), plus the maintainer ruling recorded on
`lode-21sxk` the same day after the first build escalated, plus a second ruling the same day
(RULING 2 on the ticket) that sent the reviewed branch back for the two amendments below.

- **Decision.** `scripts/trunk-bash-guard.sh` is a `PreToolUse(Bash)` hook that returns
  `permissionDecision: "ask"` (never `"deny"`) when a command runs `git commit`, `git merge`,
  `git push` or `nox` and the cwd's branch is `trunk`. It extends `lode-p8zl`'s `Edit|Write` guard to
  the commit and `nox -t fix` reformat that the `lode-6wgc` step-6 window leaves open. Every other
  Bash call on `trunk` stays silent, and file writes through Bash (python, sed, heredoc) stay
  uncovered by ruling. The checkpoints in `coding.md` and `code-reviewer.md` are unchanged.
- **jq.** The guard reads `tool_input.command`, so `lode-p8zl` ruling 3 (no jq) cannot hold for it;
  it follows the three older Bash guards' deny-everything-when-jq-is-missing wrapper (`lode-oii9`).
- **Lander exemption (option 1 of the escalation).** `/land` runs unattended on `trunk` in the main
  checkout and itself merges, commits `--no-verify`, pushes and re-gates there. An `ask` forces a
  prompt that the classifier does not decide, so the unattended loop would stall. Sources
  (RULING 2): the hooks doc (https://code.claude.com/docs/en/hooks) says "In auto mode, a
  PreToolUse hook's "ask" normally sends the tool call to the permission prompt, and the classifier
  doesn't decide it.", and the permission-modes doc
  (https://code.claude.com/docs/en/permission-modes) says auto mode "still shows you those prompts"
  when an ask rule or a hook forces them. Both quotes were re-read on the live pages at review.
  Neither page states in one sentence how a hook `ask` ranks against a `permissions.allow` rule in
  default mode, so the ticket's "even over `permissions.allow`" is read from those two sentences,
  not quoted. Replay of 757 past `/land` Bash calls from the main checkout: 130 matched the
  as-built guard. RULING 2 says all 130 ran between a land-lock acquire and its release; the
  review's own check by session order found 121, the other 9 being `bd` calls made after the
  release whose quoted prose mentions a command. The final guard matches 119 of the 757 and all
  119 ran between an acquire and its release, so the lock exemption covers every one. The guard is
  therefore silent when the branch is `trunk` AND
  `scripts/land-lock.sh held` reports a live lock. `held` is a new read-only subcommand; it and
  `acquire` call the same `lock_staleness` function, so the two cannot disagree about which lock is
  live. A stale lock does not exempt.
- **What the exemption covers, read off `.claude/skills/land/SKILL.md` at review.** Every
  `git commit`, `git merge`, `git push` and `nox` call the skill makes on `trunk` sits between
  Section 0's `acquire` and the pass-end release, the branch deletes and the `MISTAKES.md` commit on
  a pass that never reaches Section 4 included. The exemption lapses if such a call starts more than
  `LAND_LOCK_STALE_SECONDS` (default 1800) after the pass's last heartbeat: the pass then gets the
  `ask` and waits for a human. The most exposed calls are Section 4's reformat commit and
  `git push origin trunk`: they follow Section 3's combined re-gate with no heartbeat in between,
  so that re-gate has to finish inside the window.
- **Accepted limit.** While a land pass holds the lock, any other agent whose cwd falls back to
  `trunk` is exempt too. This bends `lode-8uh71`'s "never tell a subagent from the main session"
  point on purpose. "Holds" means the record is live, not that a pass is running: a pass that dies
  without releasing leaves the guard silent on `trunk` until the record ages out, up to
  `LAND_LOCK_STALE_SECONDS` after its last heartbeat. A record with no readable age (an empty or
  cut-off `land.lock`) never ages out: `acquire` skips every tick and `held` reports it live, so
  the guard stays silent until someone deletes the file. Not ruled on; `held` reads such a record
  as live because `acquire` does, and `acquire` does because a heartbeat's rewrite can be caught
  half-written (follow-up `lode-409kw`).
- **Quote-aware matching (RULING 2).** The first build matched quoted text and heredoc bodies like
  commands, on the reasoning that a false ask is cheap. RULING 2's replay of 2,014 past
  main-checkout Bash calls showed 40 non-`/land` asks, only 12 of them a real trunk merge, push or
  `nox`: 28 were false (14 of them in `/sweep`, which pastes ticket prose into `bd` calls). The
  matcher now ignores heredoc bodies, the contents of quoted strings and comments, except (i) a
  quoted string that is the argument of `-c` or `eval` and (ii) a heredoc body whose command line
  names bash, sh, dash or zsh. A double-quoted string holding `$(` is also kept.
  - **Changed at the second review, because blanking a string must not hide a real command.** As
    built, a blanked string vanished from the word list, so `git -C "$ROOT" commit` and
    `"$ROOT/.venv/bin/nox" -t fix` stopped asking; and a quote the scan paired wrongly (an
    apostrophe in a heredoc whose delimiter it did not recognise, a `$'it\'s'` string, a quote
    inside `"$(...)"`) blanked the command that followed. Now a string that is text is kept as
    one word, each space and separator in it replaced, so it holds its place and a quoted path or
    subcommand still reads; any heredoc delimiter is recognised; and when the scan cannot pair
    something the WHOLE command is matched unstripped rather than only the text after that point.
  - **Replay of the final guard** over the same 2,014 calls, run from a trunk checkout with no lock
    held: 15 non-`/land` asks (12 real trunk merge/push/`nox`, 2 real commits in a scratch repo
    reached by `cd $D`, 1 `python3 -c` string quoting a `nox` command) and 119 `/land` asks, the
    same calls before and after the second review's changes. The 11 `/land` calls that no longer
    ask are all `bd`, `cat`, `grep` or `bd-docs-nit.sh` calls whose quoted prose or heredoc
    mentions a command, none a real trunk write (each read at review).
  - The script header's KNOWN LIMITS lists the false asks, the misses that remain (an unknown word
    before the command, a command in backticks inside double quotes, wrong pairs that come out
    even) and which leading `cd` is followed.

  - **Update (lode-u4ea7, maintainer ruling 2026-11-25, from the second review's finding 8):**
    `git rebase` and `git cherry-pick` also ask on `trunk`, under the same contract and the same
    matcher. `git pull` stays silent on purpose: the main session pulls on `trunk` routinely and
    would be prompted constantly. The lock exemption has nothing new to cover: read at build and
    grepped at review (`.claude/`, `scripts/`), no `/land` or `/sweep` flow and no script runs
    either command (`land/SKILL.md` names `pull --rebase` only to forbid it). Limit found at
    review, run in a scratch repo: a rebase of `trunk` stopped on a conflict detaches `HEAD`, so
    the branch gate reads `HEAD` and every guarded command is silent until the rebase ends. The
    gate behaved this way before this ticket. The header's KNOWN LIMITS has the detail; whether to
    close it is `lode-3cxzs`.

  - **Update (lode-v62sn, 2026-11-25):** the "Accepted limit" bullet's reason for `acquire`'s
    reading, "a heartbeat's rewrite can be caught half-written", no longer holds. Since
    `lode-409kw` landed, `heartbeat` stages the record in a temp file and renames it over
    `land.lock`: a reader sees the old record or the new one, and a heartbeat that fails or is
    killed leaves the previous record in place. The known remaining sources of a record with no
    readable age are a hand edit and an `acquire` cut off mid-create: when this was written,
    `write_lock` made the file before filling it, and a killed `acquire` left a 0-byte `land.lock`
    (run at review). `lode-7ruca` covers that; it was open, its fix built but not landed. How
    `acquire` and `held` read such a record is unchanged and still not ruled on: the maintainer
    note on `lode-409kw` (2026-11-25) says only "No change to held/acquire's reading of an
    unreadable record is ruled".

  - **Update (2026-11-25, maintainer edit):** `lode-7ruca` landed (merge `dbbfe07f`): `acquire` now writes
    its record to a temporary file and only then creates `land.lock`, so it can no longer leave a
    partial one. A hand edit is the only known remaining source of a record with no readable age.
    The reading is still not ruled on.

  - **Update (lode-3cxzs, maintainer ruling 2026-11-25):** the MID-REBASE limit above is closed,
    option (b). When `git rev-parse --abbrev-ref HEAD` prints `HEAD`, both `trunk-bash-guard.sh`
    and `trunk-write-guard.sh` also read `rebase-merge/head-name` and `rebase-apply/head-name`
    under the checkout's own git dir (`--absolute-git-dir`: rebase state is per worktree) and treat
    `refs/heads/trunk` as trunk, so `git rebase --continue`, `git commit`, `git push`, `nox` and
    Edit/Write ask while a rebase of trunk is stopped. The cost is that they also ask during the
    maintainer's own approved rebase of trunk; the guards are Claude Code hooks, so that cost lands
    only on Claude's tool calls, which is the case to stop. Any other detached HEAD stays silent.
    Two consequences the ruling does not name, both run at review in a scratch repo. After a
    `git pull --rebase` on `trunk` that stops on a conflict (the pull itself is still silent),
    `git rebase --continue`, `git rebase --abort` and Edit/Write ask. A rebase of another branch
    that also moves `trunk` (`--update-refs` from a branch stacked on it) is silent when it starts
    and while it is stopped: the checkout was never on `trunk`.

## docs-index: usage evaluation, verdict, and ranked agent-input alternatives (open, lode-a55l6)

Raised by `lode-2e6x`, the evaluation `lode-t6o1`'s index was always owed. Nothing is built under
it. Every number below was measured on 2026-11-26 from the two instruments `lode-dozi` shipped:
`scripts/docs_index_log.py` over the invocation log, and `scripts/docs_index_usage_report.py` over
the Claude Code transcripts, plus throwaway scripts of mine over the same transcripts (not
committed; see "Method" below). The verdict, argued below: keep the index, with proposals A and B.
The decision is open.

**Data window and its limits.** The log snapshot is 342 lines, 2026-09-13 to 2026-11-26. It is
thin until the middle of November: 18 lines from 2026-09-13 to 2026-09-27, then 324 lines on the 13
days from 2026-11-14 to 2026-11-26 (about 25 a day, peak 64). So the dense window is 13 days, one
day short of the ticket's two weeks. The gap before it is the repo standing idle, not lost logging:
`trunk` has no commit from 2026-09-18 to 2026-11-13 (checked at review). The transcripts on this
machine start 2026-11-14, so every transcript figure covers those same 13 days, 1,718 transcript
files, 32,544 distinct tool calls. **One machine's traffic only**: another
maintainer's, or this one's before November, may differ. The log cannot tell producer from reviewer
from lander: `cwd` separates a launch worktree (309 lines after the fallback landed) from the main
checkout (29), and `CLAUDE_CODE_CHILD_SESSION` is `1` on all 342, so it separates nothing. The
fallback (`lode-qcp0`) landed 2026-09-13 19:39 local, so 338 of the 342 lines post-date it and a
before/after comparison has 4 lines on the before side: not measurable. This entry reports
the 342-line snapshot; probes run while writing it added a few lines to the live log.

**Method for the transcript figures.** A tool call is counted once per distinct `tool_use` id and
classified by the shipped report's own `_classify`. A Bash call is attributed to the command of its
first segment: "`git` is 21%" means 21% of all tool calls are Bash calls that start with `git`, and
a guard script is counted the same way. At review every transcript figure was re-run with a second
script and matched, to within the growth of a live corpus; a figure the review added or measured
differently is marked "at review".

**Measured usage and hit rate.**

- 342 invocations in 69 sessions; median 80 ms; median query 3 words.
- 14 of 342 returned nothing (4.1%). **All 14 are a bare bd id** (12 distinct ids). The fallback
  fired on 84 queries (25%) and none of them stayed empty. Had the tool stayed AND-only those 84 would
  have been empty too, a 29% miss rate against the observed 4%.
- A non-empty result is weak evidence of a useful one. 116 of the 342 queries (34%)
  returned exactly the 5-result default limit, and 82 of the 84 fallback queries did: an OR
  over several terms is almost always satisfiable. The log records no outcome, so relevance is
  **unmeasured**.
- 163 queries (48%) contain a bd id: 95 (28%) are a bare id and 68 mix one with words. The other
  179 (52%) contain none.
- Of the 12 zero-hit ids, 5 appear nowhere in `docs/` today, and 7 appear there now. Of the 3 of
  those I re-ran (`lode-6pjf`, `lode-vlok`, `lode-xuoz`) all return hits today, so the likely
  cause is a lookup run before the entry landed or from a worktree whose base predates it. Not
  checked: which of the 7 were that.

**Index against direct reads of `docs/*.md`.**

- The shipped report's headline is wrong. It counts a tool call once per transcript line that carries
  it, and Claude Code writes most calls on two lines, an `assistant` line and an `api-request-blob`
  line that has no timestamp and no `cwd` (5,321 classified blocks, 3,385 distinct ids: a 1.57x
  inflation), so its "819 index / 4,501 direct / 15%" is not the figure. Its main-session row is
  further off: a repeat has no `cwd`, so the report counts it as main (1,747 direct on a run at
  review, against 79 by distinct id). Its index marker also matches any command that merely names
  the script, such as a `bd` note. Both defects are filed as `lode-yt7q2` and do not wait on this
  entry's decision.
- By distinct tool-call id: **2,838 direct reads** (2,759 from worktrees or subagents, 79 from the
  main session) against **273 to about 324 index invocations**, so the index's share of docs
  lookups is **about 9% to 10%**. 324 is the log's count for the same 13 days; 273 is a transcript
  match on any segment whose command is an interpreter or `uv` and that names the script as an
  argument (at review). A strict "runs the script" match gives 205 and undercounts; the report's
  loose match gives 547 (16%) and counts commands that only name the script.
- Direct reads are `grep` 1,302, `sed` 1,036, the `Read` tool 373 (all but 2 with an offset or
  limit, so no one is reading whole docs), `awk` 84, the rest 43. 1,148 (40%) touch
  `decisions.md`, then `agents-workflow.md` 527, `stack.md` 303, `configuration.md` 249. 250 of the
  Bash reads name a bd id: the `grep -n lode-xxxx` convention that `lode-2e6x`'s ticket text
  predicted. 836 transcripts (each one agent's run; about half of them) read docs directly, a
  median 3 times and at most 23 (at review).
- Share of all tool calls: docs-direct 8.7%, index about 1%. `git` is 21%, `grep` and `sed`
  together 19%, `bd` 7%.

**Verdict: KEEP, with small changes (proposals A and B). Do not retire it and do not invest
further than that.** It earns its keep on phrase queries that carry no id to grep for: 179 of
the 342 queries (52%) contain no bd id and another 68 mix an id with words, and the fallback turns
what was a roughly 29% miss rate into about 4% on a count of results alone. It is not the main
route, and cannot become one by routing, because it does not save calls: an index pointer followed
by `sed -n` is two calls, the same as `grep -n lode-xxxx` followed by `sed -n`. What it saves is
context (no file load) and the phrase search. Judge it on those, not on call counts.

*What would falsify the verdict.* Retire if a pointer-follow measurement (proposal B) shows fewer than
about half of the non-id queries are followed by a read of the cited range. Change the verdict
upward if agents that use it finish tickets in measurably fewer tool calls, or load measurably less
`docs/` text, than agents that do not (neither is measured here; there is no per-ticket count
joined to index use).

**Ranked proposals** (expected effect per unit of build cost; each is tied to a measured signal).

- **A. Make the bd-id lookup first-class (small).** Signal: 28% of queries are a bare id and all 14
  misses are one. Do: rank an exact-token match on the id first, and on zero hits say whether
  the id exists in `bd` but has no docs entry, so the agent stops searching. Optionally print
  the `sed -n` line. The signal supports the zero-hit message only: how id hits rank was not
  measured. *Falsified if* the 7 ids that now have docs mentions turn out to
  all have been looked up before their entry existed, in which case the tool is already correct
  and only the message is worth changing.
- **B. Measure the pointer-follow rate (small, a prerequisite).** Signal: the log has no outcome, so
  hit rate says nothing about usefulness (34% of queries sit at the result cap). Do: in the report,
  for each index call, check whether one of the next few calls in the same transcript reads a range
  overlapping a cited one. It needs the report's counting fixed first (`lode-yt7q2`). *Falsified if*
  the number is not stable across two windows, or if a hand-read sample of index calls shows a
  follow is a poor stand-in for use (an answer taken from the snippet counts as no follow). Either
  way it cannot steer anything.
- **C. Fold the guard ritual into fewer calls (small to medium).** Signal: `isolation-guard.sh`
  1,159, `recycled-worktree-guard.sh` 629, `bd-dolt-push.sh` 319, `handoff-sha.sh` 298 and
  `checkout-land-branch.sh` 199 are 2,604 calls, 8.0% of all tool calls, the same size as docs
  lookup and fully deterministic. This is not an input mechanism; it is where the data shows calls
  going, and the guards are safety-critical, so it needs a debate before a build. *Falsified
  if* most of the 1,159 `isolation-guard.sh` calls are the single mandatory first one. At review
  that is narrowly so: the calls sit in 612 transcripts, so 612 are a transcript's first and about
  550 are the later re-assertions `lode-6wgc` requires. C therefore rests on the other four scripts
  (1,445 calls, 4.4% of all tool calls) and on those re-assertions. For the debate:
  `scripts/trunk-write-guard.sh` (`lode-p8zl`) already runs as a `PreToolUse` hook, which costs no
  tool call. Not checked: whether it covers what the re-assertions check.
- **D. Trim the instruction prose loaded per dispatch (medium to high; going further needs
  `lode-9d9t` reopened).** Signal: a producer loads `CLAUDE.md` and its imports (about 33 KB) plus
  `coding.md` (58 KB), a reviewer 33 KB plus 52 KB, and `/land`'s skill is 137 KB. Of the 1,383
  `Agent` dispatches in the window, 226 were `coding`, 201 `code-reviewer` and 206 `land-review`
  (at review). This is a cost per dispatch in tokens, not tool calls, and I did not measure tokens.
  `lode-w18a.2` measured a dispatch on 2026-11-15, before any trimming, and derived from it that
  `coding.md` was about 40% of a builder's starting context and `code-reviewer.md` about a third
  (recorded on `lode-w18a`). `lode-w18a` closed on 2026-11-25 having deduped these files or moved
  text out of them under `lode-9d9t`, so the sizes above are what is left. `lode-9d9t` allows
  dedupe and rules out shortening: going further needs that ruling reopened, and no open ticket
  owns it.
  *Falsified if* a token count per dispatch shows the prose is a small fraction of a dispatch.
- **E. A `decisions.md` digest or per-section summaries (low).** Signal: 40% of docs reads touch the
  7,788-line file. Against it: a generated digest costs provider calls (directive 10), a hand-kept
  one drifts from an append-only log, and a read that follows a `grep -n` of an id already
  lands on the passage. *Would become worth doing if* agents are shown to read a cited range and
  still miss its Update marker. B does not measure that: it records a follow, not what was read.
- **F. A code graph or symbol index (lowest, not recommended now).** Signal: Bash `grep`, `sed`,
  `awk`, `head`, `tail` and `cat` naming `src/` or `tests/` came to about 3,300 calls by one
  rough match with write forms left out, as the docs figure leaves them out (about 3,400 with
  them; at review), plus 286 `Read`s of `src/` and 348 of `tests/`. That is about 3,900 calls
  against 2,838 for docs, 1.4 times as many, which on call count meets the revisit trigger the
  ticket named. But nothing shows those calls fail or repeat, and the 2026-09-13 objections
  (provider calls, hooks and committed artifacts colliding with the worktree discipline) stand.
  *The "not now" is falsified if* a sample of sessions shows repeated greps for the same symbol
  inside one session.

**Open (`lode-a55l6`).** Accept KEEP, or retire the index? And which of A to F, if any, become
an epic with debated children? Proposals A and B together are the smallest useful step. If only
one is taken, B: the retire condition rests on it.

  - **Update (lode-a55l6, maintainer ruling 2026-11-26):** decided, no longer open. The index is
    KEPT PROVISIONALLY. The "Retire if" falsifier above is the condition it stands on: retire it if
    proposal B shows that fewer than about half of the id-less queries are followed by a read of the
    cited range. Proposals A, B and C become epic `lode-fg7w7`, one child each (A `lode-fg7w7.1`,
    B `lode-fg7w7.2`, which waits on `lode-yt7q2`, and C `lode-fg7w7.3`). Each is debated before
    it is built, and C's child is a debate only, with no guard changed under it. D, E and F are
    not taken. The maintainer chose this over plain KEEP so the verdict cannot outlive the
    measurement it rests on, and took C although it is outside the "agent inputs" question
    because it is the largest deterministic cost the data shows.
  - **Update (lode-vly6z, 2026-11-26):** wording only, no claim changes. Three first-person
    phrases above are reworded: "throwaway scripts of mine" (opening paragraph) means the
    evaluator's throwaway scripts, "those I re-ran" (the zero-hit ids bullet) means those re-run
    while writing this entry, and "I did not measure tokens" (proposal D) means tokens were not
    measured.
  - **Update (lode-fg7w7.2, 2026-11-27):** proposal B is built and run, and the retire condition
    is evaluated against the `lode-fg7w7` maintainer ruling of 2026-11-27 (one window, a hard
    50% line, a snippet-corrected hand read of at least 40 id-less calls, and what a follow is;
    recorded on `lode-fg7w7` and `lode-fg7w7.2`, and in that ruling's own Update marker on this
    entry).
    - **What the script counts.** `scripts/docs_index_usage_report.py` prints the raw rate. A
      call is followed when a read at one of the next 5 tool-call positions of the same
      transcript (`--window`) overlaps a range the call cited. A position is one assistant
      turn: parallel calls count once, and a read made in the index call's own turn is not a
      follow. Cited ranges are parsed from the call's recorded result: every `path:lo-hi`, and
      each Update-marker line a `NOTE` names. Paths are reduced to `docs/<name>.md`. Reads: the
      `Read` tool (no offset and no limit is the whole file), `cat`, `sed -n a,bp` with one
      range or several, `head`, `tail -n +K`, `awk` on `NR` comparisons alone, and any of the
      last four fed by `git show <ref>:docs/<name>.md`. A `grep` does not count. The
      denominator is the calls whose result cites a range. Left out, and counted: calls
      answered `No results.`, calls whose result cites nothing for another reason (a failed
      command, `--help`, output filtered away), and calls with no recorded result.
    - **Where the script departs from the ruling.** Four reads are missed, not counted: `tail
      -n K`, whose range depends on the file's length; a `sed` address written as shell
      arithmetic or a regex (15 such reads in all the transcripts, in a window or not); a path
      with no `docs/` in it after `cd docs` (seen once); and `git show <ref>:<path>` with no
      range reader after it. One is counted too widely: `cat <file> | head` counts as the whole
      file (4 such pipes in all the transcripts; 1 follow here rests on a whole-file read).
    - **The id rule.** An id query is one whose index command names a `lode-` word of 3-6
      characters. An id elsewhere in the same Bash call (`bd show lode-xxxx; <index> "words"`)
      does not make it one, unless the query is a shell variable, when the whole call is
      searched.
    - **Raw rate.** This project's transcripts from 2026-11-14, index calls made before
      `lode-fg7w7.1` landed (`--before 2026-11-27T22:36:52`, UTC): 299 calls, 264 of them
      citing a range. All queries: 139 of 264 followed (53%). **Id-less queries: 51 of 126
      followed (40%)**; 37% at window 3 and 44% at window 10. The 35 calls left out are 7
      answered `No results.`, every one an id query, and 28 that cite nothing for another
      reason, 16 of them id-less. No call lacks a recorded result.
    - **Corrected rate.** 60 of the 126 id-less cited calls were read by hand at review, drawn
      at random (Python `random.Random(20261127).shuffle` of the calls sorted by tool-call id,
      first 60). 24 are followed, as the script says (40%, the rate of the whole set). 3 more
      were answered from the result with no read: a review finding built on a returned row's
      title, a report citing a returned pointer, and a recommendation matching the one
      sentence returned. 33 are neither. No read the script missed was found among the 36 it
      calls not followed. **Corrected rate: 27 of 60 (45%).** The call-by-call classes are in
      the notes of `lode-fg7w7.2`.
    - **Verdict.** 45% is below 50%, so by the rule as ruled **the retire condition is met**,
      narrowly. Three things bear on how much weight it carries. The sampling error on 60 of
      126 is about 5 points. In 6 of the 33 the result was on topic and the next steps fit its
      having been used, but nothing in the transcript shows it; counting all 6 gives 33 of 60
      (55%). And 5 of the 60 are queries run to test the index itself (1 of them followed);
      without them it is 26 of 55 (47%). A `human` ticket (`lode-13i8j`) carries the
      confirmation and any retire.
    - **Earlier figures, superseded.** As built: 36 of 105 (34%), the id rule searching the
      whole Bash call. After the first review narrowed the id rule and read several-range
      `sed` scripts: 44 of 126 (35%), every tool call its own position and no cutoff. Counting a
      turn as one position, the `NOTE` lines and the `git show` pipe bring it to 51 of 126.
      The built hand read (24 calls, drawn under the first id rule, snippet answers not
      classified) is replaced by the one above.
  - **Update (lode-fg7w7.3, 2026-11-27):** proposal C's "Not checked: whether it covers what the
    re-assertions check" is now checked, read from the scripts: partly. See the entry "Fold the
    deterministic guard-script ritual into fewer tool calls" (`lode-fg7w7.3`) below.
  - **Update (lode-fg7w7, maintainer ruling 2026-11-27, from a `/challenge` of the epic):** the
    retire condition above is made exact, and it changes. All of it is recorded on `lode-fg7w7`
    and `lode-fg7w7.2`.
    - **One window, not two.** B is measured once, on the existing transcripts. The falsifier's
      "not stable across two windows" no longer applies, so the outcome rests on one 13-day,
      one-machine run.
    - **A hard 50% line.** Below 50% of id-less queries followed means retire; 50% or more
      means keep. There is no grey zone. B records the number as an Update marker here and files
      a `human` ticket to confirm it and, if it triggers, to carry out the retire.
    - **The snippet case.** A hand-read sample of at least 40 id-less index calls (raised from
      20; at 20 the margin is about ±11 points) is classified by hand. A call answered from the
      snippet alone counts as a follow, and the 50% line applies to that corrected rate. This
      replaces "an answer taken from the snippet counts as no follow" in proposal B.
    - **What a follow is.** The read must overlap a cited range. It can be an explicit range read
      (`sed -n a,b`, the `Read` tool with offset and limit, an `awk` `NR` range, `head` or
      `tail`), or a whole-file read (`Read` with no range, or `cat`) of a cited file. A `grep`
      alone does not count. Paths match as `docs/<file>`, whichever checkout or git ref they
      come from. The read must come within the next 5 tool-call positions, and calls made in
      parallel in one turn count as one position. A read credits every index call whose window
      it falls in and whose own cited range it overlaps; a re-query gets no special case. The
      cited ranges are every printed `path:lo-hi` plus the Update-marker lines a `NOTE` names.
      The denominator is id-less calls with at least one hit. Zero-hit calls and calls with no
      saved output are left out, and their counts are reported.
    - **A probe before the ruling.** 192 id-less calls; any read of a `docs/` range before a
      re-query counted, with no overlap check. The upper bounds were 30% at N=1, 41% at N=3, 45%
      at N=5, 52% at N=10 and 55% at N=20. At N=5 the raw rate is therefore likely below 50%, and
      the snippet correction will probably decide the verdict. The maintainer saw these numbers
      and was warned not to tune the parameters to the verdict. They were chosen for what they
      mean.
    - **Proposal A.** Its optional "print the `sed -n` line" is dropped: it would raise the follow
      rate by design. The zero-hit message checks a local `git grep` of `trunk` as well as `bd`,
      since a stale worktree base is the likely cause of the zero-hit lookups above.
  - **Update (lode-nsq11, maintainer ruling 2026-11-28 on lode-13i8j):** the index is RETIRED. The
    corrected id-less pointer-follow rate (45%, 27 of 60) is below the 50% line ruled above, and
    the maintainer confirmed the retire. Removed: the `docs_index_*.py` scripts (query, build,
    chunker, loader, log, usage report), `scripts/decisions_lookup_baseline.py` (it built on the
    usage report), their tests, `docs/docs-index.md` and its `@import` in `CLAUDE.md`, and the
    "Docs lookup index" section of `docs/agents-workflow.md`. `CLAUDE.md` and the agent files now
    point at `grep` over `docs/`. The gate in `tests/test_decisions_supersession_markers.py`
    against an Update marker the index would cut off from its entry is removed with the chunker
    it keyed on. Proposals A and B of this entry are moot; the entries above stay as the
    historical record, and their `docs_index_query.py` pointers no longer run.
    - **Decided at code review, not by the maintainer.** (1) Two links in the `lode-7l68` entry
      point at files this removes. The entry is not edited; `scripts/check_links.py` excuses the
      two links by name (`HISTORICAL_DEAD_LINKS`), following the `lode-1dmu` paragraph of this
      file's preamble, which calls a reference to a since-deleted path expected. (2) The
      `lode-t6o1`, `lode-dozi`, `lode-7l68` and `lode-funp` entries get a pointer Update to this
      one. The `lode-wtk2` and `lode-yt7q2` entries, which correct the deleted usage report, do
      not. (3) The indent rule the removed gate enforced is left standing, in an Update on this
      file's preamble.
    - **Left open (`lode-811mk`).** `lode-ebayj`'s re-measure names
      `scripts/decisions_lookup_baseline.py`, and all but one of its thresholds measure index
      lookups. The script cannot run without the usage report, so it stays removed, and what
      replaces the re-measure is the maintainer's to decide.

## docs-index usage report: count each tool call once, and classify an index call by segment (lode-yt7q2)

Fixes the two defects `lode-2e6x` found in `scripts/docs_index_usage_report.py`, independent of the
`lode-a55l6` ruling. The mechanism is the ticket's, traced there in the code and measured on the
2026-11 transcripts; this entry records the fix.

- **Each tool call is counted once.** `scan()` now counts a `tool_use` id once. Claude Code
  writes most assistant turns twice, an `assistant` line (timestamp, cwd)
  and a timestamp-less, cwd-less `api-request-blob` line, so the timestamped copy is kept and with
  it the correct day and main-versus-subagent role. A block with no id is never merged. Dedupe on
  the id rather than on the line `type` so a further format change cannot bring the repeats back.
  The dedupe spans every transcript the report scans rather than one file (changed at review):
  one subagent transcript sits under three session directories on this machine, two of the
  copies carry its calls only on `api-request-blob` lines, and a per-file dedupe left their 10
  rows in the `unknown` day and the `main` role.
- **`index` is judged per Bash segment.** A segment counts only when its command is the script
  itself, or is `python*` or `uv` and the script is the word a `python*` word runs, with only
  options between the two. `sed`, `grep`, `bd` and `cat` naming the script, and
  `test_docs_index_query.py`, no longer count. Nor does the script handed as a file to what `uv
  run` or `python` really runs (changed at review): the ticket's rule, "an interpreter or `uv`
  with the script as an argument", still counted forms such as `uv run --frozen ruff format
  scripts/docs_index_query.py` and `uv run --frozen python edit.py scripts/docs_index_query.py`,
  5 of the 285 calls it matched, none of which runs the index. The narrower rule misses `python
  -X importtime <script>` and `uv run <script>`; neither form is in the transcripts.
- **Measured after the fix** (2026-11-27, transcripts 2026-11-14 to 2026-11-27, default scope):
  280 index / 2,975 direct (9% index share), `main: index=19 direct=87`, `subagent: index=261
  direct=2888`, and no `unknown` day row. The days up to 2026-11-26 sum to 276 / 2,914. The
  `lode-a55l6` entry gives 273 / 2,838 by distinct id, measured during 2026-11-26 with the
  ticket's wider index rule.
- **Still missed (`lode-k813a`):** an index run on the same physical line as the closing quote of
  a multi-line quoted argument (`python3 -c "<several lines>"; uv run --frozen python
  scripts/docs_index_query.py "x"`). `_split_segments` splits on newlines before it honours
  quotes, so that line starts with an unmatched quote and yields no command name. 3 index runs
  in the same transcripts are lost this way, about 1%. A direct read behind such a quote is
  lost the same way; a probe for that one shape found none.
- Figures the report printed before this change are not comparable with ones printed after it.
  The `lode-dozi` and `lode-wtk2` entries each carry an Update marker saying so. The `lode-a55l6`
  entry needs none: its own text calls the report's figures wrong and gives its counts by
  distinct id.

  **Update (lode-k813a, 2026-11-26):** the "Still missed" bullet is fixed in part.
  `_split_segments` now splits at a newline only outside quotes. Measured by running the script
  from before and after the fix over the same transcripts (2026-11-14 to 2026-11-27, default
  scope) and comparing by `tool_use` id: 6 calls change class. 2 index runs behind the closing
  quote of a multi-line argument are now counted. So are 2 direct reads on a line that ended
  inside an open quote (a multi-line commit message): such a line was judged whole, as its first
  command, an in-place `sed`. 1 index row and 1 direct row that were never real are gone: a line
  of quoted `bd create` text that began with the script's path, and a `grep` of a non-docs file
  whose line ended inside an open quote and so took the docs path of the `git add` after it. The
  report printed 283 / 2,995 before and 284 / 2,996 after. The third of the 3 lost index runs is
  still missed, as is any command whose quoted text holds an escaped quote or whose quote opens
  mid-word: the newline scan follows the shell there and the `shlex` separator split does not
  (`lode-d3snk`).
  **Update (lode-htkr3, 2026-11-27):** the `lode-d3snk` Update marker that answers the last
  sentence above was appended by mistake under the next section, "Fold the deterministic
  guard-script ritual into fewer tool calls", at its end. It belongs to this entry; read it there.

## Fold the deterministic guard-script ritual into fewer tool calls (open, lode-fg7w7.3)

Proposal C of the `lode-a55l6` entry, raised as a debate under epic `lode-fg7w7`. Nothing is built
under it and no guard script is changed. A human approves a consolidation before any build ticket is
filed. Call counts are the `lode-a55l6` entry's (13-day window of local transcripts, one machine);
the saving figures below are upper bounds worked out from those counts, not measurements.

**What each script guarantees, and its call count**

| Script | Calls | Guarantee |
|---|---|---|
| `isolation-guard.sh` (`lode-ska2`) | 1,159 (612 are a transcript's first, about 550 are `lode-6wgc` re-assertions) | cwd's toplevel is under `.claude/worktrees/`; otherwise stop. Never repairs. |
| `recycled-worktree-guard.sh` (`lode-nt98`, `lode-ivth`) | 629 | cwd is inside a worktree (its own `case` repeats the isolation predicate) and HEAD is an ancestor of `origin/trunk`; otherwise it keeps the old HEAD as a `rescue/recycled-<sha>` branch and resets onto `origin/trunk`. Either way it then runs `git clean -fd` (`lode-3v1p`). |
| `checkout-land-branch.sh` (`lode-qh1m`) | 199 | fetch `land/<id>` and `trunk`, check the tip out under a name derived from this worktree's directory. Exit 1 when not in a worktree. |
| `handoff-sha.sh` (`lode-qh1m`, `lode-0a4n`) | 298 | derive HEAD, check origin's `land/<id>` is at it, write the metadata and labels in one process. |
| `bd-dolt-push.sh` (`lode-83d`) | 319 | runs `bd-dolt-push-guard.sh` first and exits 1 if it refuses (`lode-fzau`); then `bd dolt push` with backoff and `bd dolt pull` between attempts. |

The last four are 1,445 calls (4.4% of all tool calls); with the re-assertions, the ritual is about
2,000 calls.

**Does `trunk-write-guard.sh` already cover the isolation-guard re-assertions? Partly.** Read from the
scripts, not run against a real vanished worktree.

The re-assertions are two checkpoints per cycle. The first-write checkpoint runs before the first
`Edit`/`Write` (builder step 5, reviewer step 4). The commit-and-`nox` checkpoint runs before the
builder's first commit (step 6, which also covers the gate loop after it) and before the reviewer's
`nox` gate run (step 5).

- Covered: the first-write checkpoint, for the `lode-6wgc` failure (a launch worktree vanishes
  mid-session and cwd drops onto the main checkout on `trunk`). `trunk-write-guard.sh`
  (`PreToolUse(Edit|Write)`) asks on every `Edit`/`Write` while the checkout's branch is `trunk`.
  It costs no tool call and also fires on writes after the first, which a checkpoint run once does
  not.
- Covered outside a live `/land` lock only: the commit-and-`nox` checkpoint. `trunk-bash-guard.sh`
  (`lode-21sxk`, `PreToolUse(Bash)`, for commit, merge, push, rebase, cherry-pick and `nox`) asks on
  `trunk`, but is silent there for every agent while `scripts/land-lock.sh held` reports a live
  lock. That is `lode-21sxk`'s accepted limit, and it was ruled with the checkpoints kept. A pass
  that dies without releasing leaves the lock live for up to `LAND_LOCK_STALE_SECONDS` (default
  1800) after its last heartbeat. Builders run while `/land` runs, so in that window the checkpoint
  is the only stop between a builder whose worktree vanished and a commit on `trunk`.
- Not covered, the non-`trunk` gap: the hooks gate on the branch, `isolation-guard.sh` on the
  location. A cwd in the main checkout on any branch other than `trunk` (a human left it on a
  feature branch, or HEAD is detached by anything but a stopped rebase of `trunk`, which
  `lode-3cxzs` made ask) passes both hooks and fails the guard.
- Not covered, Bash file writes: file writes through Bash (python, sed, heredoc) are outside
  `trunk-bash-guard.sh` by ruling, and `lode-gro8`'s accepted residual rests on the checkpoints
  for them ("a write made through `Bash` has the checkpoints only").
- Caveat on all of the above: the hooks decide "ask", never "deny", so they stop a dispatched
  subagent only because it cannot approve; that is the `lode-p8zl` ruling, not something checked
  here.
- Not a re-assertion, and not replaced: the mandatory first call. The hooks gate only `Edit`/`Write`
  and those six Bash commands, on `trunk`; the first call stops a `lode-ska2` no-worktree dispatch
  before any of the work the hooks do not see, so it stays. Not examined: running the start guards
  from a `SubagentStart` hook, which would cost no tool call. The hooks page
  (https://code.claude.com/docs/en/hooks, read at review) says that hook cannot block and that its
  `additionalContext` goes in at the start of the subagent's conversation, so the stop would still
  rest on the agent reading it. Not checked: whether its cwd is the subagent's worktree; if it is
  the dispatcher's, `recycled-worktree-guard.sh` would reset and clean the wrong tree.

**Proposed consolidation (each can be taken alone; 2 and 4 overlap; the human picks)**

1. **Drop the two mid-session `isolation-guard.sh` re-assertions** (at most about 550 calls) and rely
   on the two trunk hooks. The two checkpoints can be dropped separately; ruling (b) touches only
   the commit-and-`nox` one. Three rulings come first. (a) The non-`trunk` gap: accept it, or widen
   both hooks to ask whenever the toplevel is not under `.claude/worktrees/` (the main session
   already gets an ask on trunk, so the added cost is asks on a non-trunk main-checkout branch);
   widening reverses `lode-p8zl` ruling 1 (gate on the branch). (b) The live-lock window:
   `lode-21sxk`'s limit was accepted with this checkpoint in place. (c) Bash file writes: the
   checkpoints are the only stop `lode-gro8`'s residual names. (b) and (c) each need an Update
   marker on their entry, and `docs/agents-workflow.md`'s `lode-6wgc` and `lode-gro8` passages
   change in step.
2. **One start-of-cycle call for the two start guards** (at most about 612 calls, one per dispatch
   that runs both): a wrapper that runs `isolation-guard.sh`, then `recycled-worktree-guard.sh`, and
   stops on the first nonzero exit. Both scripts and their tests stay, so `lode-ska2`'s request that
   they remain distinct siblings holds; only the call count changes. Not checked: whether every one
   of the 629 `recycled-worktree-guard.sh` calls directly follows an isolation call.
3. **`handoff-sha.sh` gets a `--push` option that ends by running `bd-dolt-push.sh`** (at most about
   298 calls). Needs its exit-code table extended with a push failure distinct from the write
   failures 1 to 5, since a failed push after a successful write must not look like a write that
   did not happen; the push script's own exit 1 (its guard refused) cannot pass through as it is.
   At least 21 `bd-dolt-push.sh` calls (319 less 298) have no `handoff-sha.sh` call to pair with.
   Not checked: whether each of the 298 is directly followed by a push. `/land`, `/sweep` and
   `/epic-audit` call the push script too, and the builder's escalation path writes the
   `land-escalated` label between its `handoff-sha.sh` call and its push, so `--push` must not be
   used there: the label would go unpublished.
4. **`checkout-land-branch.sh` runs `recycled-worktree-guard.sh` itself first** (at most about 199
   calls). Its callers are the reviewer, the rebase pickup and the comment groomer. In the first
   two the guard already must precede the fetch. The groomer runs no recycled guard today, so its
   share of the 199 saves nothing and its path would gain the guard's reset and `git clean -fd`.
   A second run of the script in one worktree would also reset and clean a tree that by then holds
   the cycle's work (HEAD is on `land/<id>`, not an ancestor of `origin/trunk`), so the build needs
   a rule for that.

Not proposed, the form of 2 and 3 that changes no script: chain the two scripts with `&&` in one
Bash call. `lode-fvg0` made every block in the agent files one plain command, because the harness's
worktree-isolation classifier refuses some compound shapes; `docs/agents-workflow.md` records which
as "observations, not a contract". At review `scripts/isolation-guard.sh && echo ok` was accepted from a
worktree-isolated agent on Claude Code 2.1.332; the real pairs were not tried. The exit status would
no longer say which script failed, only each script's own diagnostic would. Taking this reverses
`lode-fvg0`'s plain-call rule for those blocks and rests them on classifier behaviour.

Proposals 2 and 4 save the same call on a checkout cycle: isolation guard, recycled guard and
checkout are three calls, either proposal makes them two, and both together still make them two. So
2 and 4 together save at most about 612 calls, not 811, and a build of both must say which of them
runs the recycled guard on that path. All four together save at most about 1,460 calls (550 + 612 +
298; proposal 4 adds nothing beyond 2), 4.5% of all tool calls.

Risks to weigh: a wrapper puts two guarantees behind one exit code, so the diagnostic must say which
guard refused; and a guard folded into another script is no longer its own line in the prose, so the
instruction files' "run X, read its status" text must be reworded in step. Proposal 2 is the
largest. Proposal 1 is the only one that removes a check, and proposal 4 the only one that adds a
destructive step to a path that does not run it today.

**Open (`lode-fg7w7.3`).** Which of proposals 1 to 4, if any, are built? For proposal 1: accept the
non-`trunk` gap, or widen the hooks, and what stops a commit in the live-lock window and a Bash file
write once the checkpoints are gone? The `human`-labelled ticket `lode-htkr3` asks for this approval.
  **Update (lode-d3snk, 2026-11-27):** the escaped-quote and mid-word-quote misses above are fixed.
  The `shlex` separator split is gone; one scan decides what is quoted, and it also keeps a
  `<<` inside a quoted argument from opening a heredoc. One `<<` inside a quote still opens
  one: in a double quote after a `$(` on the same line, as in `git commit -m "$(cat <<'EOF'`,
  whose body is dropped as before. Measured by running the script from before and after the fix
  over the same transcripts (2026-11-14 to 2026-11-27, default scope) and comparing Bash calls
  by `tool_use` id: 13 calls change class, and each command was read in full. 1 index run is
  now counted (the third lost run). 9 direct rows are now counted: 8 are a `grep`, `sed`, `awk`
  or `tail` of a docs file in a command that held an escaped or nested quote, and 1 is a
  `grep -v` whose pattern names a docs path, which the classifier does not tell from a path it
  reads. 3 direct rows are gone: 2 are `bd create --description="..."` text whose quote opened
  mid-word, and 1 is a `python -c "..."` probe from this ticket's own review that held `grep`
  commands as strings. The report printed 299 / 3,124 before and 300 / 3,130 after. Not fixed:
  ANSI-C quoting is read as a single quote, so the `\'` in `$'it\'s'` closes it and a command
  after it on the same line is missed. A scan that reads it changed no call on these
  transcripts.
  **Update (lode-htkr3, 2026-11-27):** the Update marker directly above (`lode-d3snk`) does not
  belong to this section. It corrects the "Still missed" bullet of the `lode-yt7q2` entry just
  before this one, where a pointer to it has been added.
  **Update (lode-htkr3, 2026-11-27) -- DECIDED (maintainer):** proposals 2 and 3 are approved;
  proposals 1 and 4 are rejected.
  - Proposal 1 rejected: both mid-session `isolation-guard.sh` re-assertions stay. The hooks are
    not widened, so `lode-p8zl` ruling 1 (gate on the branch) stands, and the `lode-21sxk` live-lock
    limit and the `lode-gro8` Bash-write residual keep the checkpoints they were accepted with. The
    non-`trunk` gap therefore stays closed by the checkpoints, not by a hook. Saving around 550
    calls was not worth reopening those three rulings.
  - Proposal 2 approved, built as `lode-fg7w7.4`: one plain call to a wrapper that runs the two
    start guards in order and stops on the first refusal, naming the guard that refused. Both
    scripts and their tests stay separate siblings; `lode-fvg0`'s plain-call rule stands (no `&&`).
  - Proposal 3 approved, built as `lode-fg7w7.5`: `handoff-sha.sh --push`, with an exit code for
    "written, push failed" distinct from write failures 1 to 5, and not used on the builder's
    escalation path, which writes the `land-escalated` label between the handoff and the push.
  - Proposal 4 rejected: it saves no call beyond proposal 2, and it would add the recycled guard's
    reset and `git clean -fd` to the comment groomer's path.
  Upper-bound saving of what was approved: about 910 calls (612 + 298) over the measured window.
  No check is removed.

## /land's post-merge re-gate has no docs-only exemption (decided, lode-brbhf)

Maintainer ruling on `lode-6lw71`, 2026-11-28, option A. `/land` Section 3 used to skip nox for a
merge set that touched only docs, running `scripts/validate-mermaid.sh` alone. That was the
file-type reasoning `lode-31kju` ruled out for merges made directly to `trunk` (`CLAUDE.md`: the
gates run on the merged result, whatever file types the merge touches). `linkcheck` reads every
tracked markdown file, and tests under `tests/` read files under `docs/`
(`tests/test_decisions_supersession_markers.py` reads this one), so a docs-only merge set can turn
the gates red.

The ruling: every merge set that merged anything gets the full re-gate command (`nox -t fix`,
`nox -s tests`, `nox -t everything-else`, `nox -s lock_currency`), whatever file types it touches.
`scripts/validate-mermaid.sh` still runs when a merged diff touches a `docs/` diagram. The
empty-merge-set skip (`lode-0jan`) stays: with nothing merged there is nothing new to certify.

`code-reviewer.md` step 3 said a docs-only branch has no Python gate, which contradicted its
step 5 (all three buckets); it now says a docs-only branch runs step 5 in full.

`.claude/skills`, `.claude/agents`, `docs/`, `CLAUDE.md` and `AGENTS.md` were searched for another
gate exemption argued from file type. Two were found and left as they are; `coding.md` step 7 is
not one, since it already runs the builder gates for a docs-only or shell-only change. The first:
`/land` commits a `MISTAKES.md` entry directly on `trunk` and pushes it with no gate run after the
commit, on the stated ground that the file holds nothing `nox` would catch; `linkcheck` reads that
file (probed at review: a missing doc path appended to it fails the session). Whether to gate that
commit is the open decision `lode-3qi40`. The second: the `bd`-generated Session Completion block
in `CLAUDE.md` and `AGENTS.md` says "Run quality gates (if code changed)"; `bd init` regenerates
that block, and its own text puts it below repository instructions.

**Update (lode-rzcvv, 2026-11-28) -- DECIDED (maintainer):** the first exemption is closed, option
A of `lode-3qi40`. Both places in `.claude/skills/land/SKILL.md` that commit a `MISTAKES.md` entry
on `trunk` (Section 4's block and the copy under Stop and report) run `nox -t everything-else`
after the commit and before the push; nothing is pushed red. The "nothing `nox` would catch"
justification is removed from Section 4. Two details were added at technical review, not by the
ruling (which allowed amend or re-commit): a red that names `MISTAKES.md` is fixed by amending the
entry's commit only, because the Stop and report push accepts exactly one unpushed commit; a red
that names nothing in `MISTAKES.md` stops the pass unpushed, since editing the entry cannot fix it.

## Decisions migration: how an entry's status is derived (decided, lode-m4rzt)

Maintainer ruling 2026-11-28, option A of `lode-m4rzt`, raised at `/land`'s review of
`lode-ebayj.3` and built as `lode-g311h`. The rule governs the one-time migration of this file by
`scripts/migrate_decisions.py` (epic `lode-ebayj`), not the entry format after the cutover, so it is
recorded here and not in `docs/decisions/README.md` (maintainer, same day, on `lode-g311h`; the
README's 15-line cap stands).

What it replaces. The script read only an entry's bold title and counted "deferred" as decided. The
reason given, "a decision to defer is a decision", was a code comment and appeared nowhere in
`docs/`. Run on this file before the change, the script gave 9 of 168 entries `open`, and the items
of the original list at the top of this file (source lines 65 to 276 today) came out `decided`.
`lode-ebayj.3`'s ticket had asked for the reverse: anything unclear defaults to open and is listed.

The ruling. An entry that is deferred, leaning or to be revisited later is OPEN, a question title
with a "Leaning" answer included. Status reads the entry's first paragraph as well as its bold
title. The dry run lists every entry whose status differs from what its title alone gives, for a
maintainer hand check. The costs are unequal: a committed entry file is never edited, so a wrong
`decided` can be put right after the cutover only by a superseding full copy, and a wrong `open`
costs one later close. Not taken: option B (keep deferred as decided and record that rule) and
option C (set the status of about 15 entries by hand in the script).

The rule as built. A clause marked (review) was added at technical review and is reviewer wording,
not part of the ruling.

- Open wording in a title is `open`, `leaning`, `undecided` or `unsettled`, as before, and now also
  the deferral wording: `deferred`, `revisit`, `revisiting`, `tune when`, `tuning`,
  `decide whether`, `untuned`, and `revisited` after `be`, `is` or `ever`, as in "must be
  revisited". (review) Any other `revisited` does not count: an entry titled "X, revisited:
  settled" is the revisit itself.
- The first paragraph is read for the deferral wording only, never for the bare word `open`. A title
  with decided wording wins over it: "DECIDED: X. Revisit only if Y" is decided. (review) A `## `
  section's first paragraph is the one after its heading, and the paragraph is matched as one line,
  so a phrase wrapped over two source lines is found.
- A title's own open wording is never overruled. With decided wording beside it the entry is
  UNCLEAR, gets `open` and is listed, as before.
- "left open" after another word in a title names a gap that an entry closed. It is not open
  wording.
- (review) A word after `not`, `not merely` or `no longer` does not count: "rejected, not merely
  deferred" does not defer, and "deferred, not built" is open without being UNCLEAR.
- Unchanged: an Update marker that reads as a ruling turns an open entry `decided`, and Update
  markers none of which does make it UNCLEAR.

Result on this file on 2026-11-28, 168 entries, this one not counted: 35 open, 133 decided, 7 of the
open ones UNCLEAR. The listing has 34 rows, each printing the wording that matched and whether it is
in the title or the first paragraph. 30 are entries that the title alone reads as decided and that
are now open. The reviewer read the head of each: 18 are open as the ruling intends, 4 are decisions
that carry a "Revisit if" clause (open by the ruling's wording, a judgment call), and 8 look settled
(the wording is about another item, or `deferred` is the bd status name). The other 4 go the other
way and are right: each has "left open" in its title.

The script cannot set one entry's status by hand: a row found wrong needs a change to the wording
rules, or a table added for the purpose. The hand check, and how a row it finds wrong is corrected
before the cutover (`lode-ebayj.4`), are tracked in `lode-zbcyn`, a `human`-labelled ticket that
carries the reviewer's reading of each row and blocks the cutover.

**Update (lode-ebayj.12, 2026-11-29):** the paragraph above is out of date. Maintainer ruling
2026-11-28 on `lode-zbcyn`: option (a), a status table in the script. The reviewer's reading was
confirmed for the 18 rows open as the ruling intends and the 4 "left open" rows; the 8 rows that
looked settled are decided; the 4 decisions with a "Revisit if" clause stay open, since the clause is
a live trigger. `lode-ebayj.12` built the table, `STATUS_OVERRIDES`: one row per corrected entry with
its status and a reason, applied after the wording rules. A row's key is text the entry's title
starts with or carries as a whole id, and must match exactly one entry. The report lists each row
with the derived status, the new one and the reason. Run on this file at that branch's review,
before the table the listing had the same 34 rows as `lode-zbcyn` (the two highest source lines
14 further down); with it the listing has 26 rows, and the count is 27 open, 143 decided, 4 of the
open ones UNCLEAR.
