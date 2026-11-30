---
id: hbaz5
date: 2026-07-28
status: open
supersedes: []
related: []
---
- **Enrichment LLM: does its default having a dated-snapshot form reopen PIN-vs-DETECT?
  (lode-sdjb).** `lode-g274.5`'s enrichment-LLM decision ([configuration.md](../configuration.md#model-provenance-the-enrichment-llm-decided-lode-g2745))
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

