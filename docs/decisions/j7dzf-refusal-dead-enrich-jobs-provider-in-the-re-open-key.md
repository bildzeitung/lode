---
id: j7dzf
date: 2026-11-18
status: decided
supersedes: []
related: []
---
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

