---
id: r1qnc
date: 2026-11-18
status: decided
supersedes: []
related: []
---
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

