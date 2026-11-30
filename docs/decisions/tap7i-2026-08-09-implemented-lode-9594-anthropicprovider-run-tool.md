---
id: tap7i
date: 2026-08-09
status: decided
supersedes: []
related: []
---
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

