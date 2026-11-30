---
id: awr3l
date: 2026-11-16
status: decided
supersedes: []
related: []
---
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

