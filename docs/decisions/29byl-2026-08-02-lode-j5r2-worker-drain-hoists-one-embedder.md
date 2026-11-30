---
id: 29byl
date: 2026-08-02
status: decided
supersedes: []
related: []
---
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

