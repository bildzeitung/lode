---
id: s493c
date: 2026-06-17
status: open
supersedes: []
related: []
---
- **Chunk size + overlap.** Passages are structure-aware with a token-window fallback
  ([retrieval.md](../retrieval.md#chunking-passages-are-the-retrieval-unit)); the fallback threshold
  `N` and the overlap are tuning knobs. Too small fragments context and citations; too large
  re-introduces the recall dilution chunking was meant to fix. Pick a sane default (e.g. ~256–512
  tokens) and tune against the eval harness — passages are regenerable, so re-chunking with new
  parameters is a cheap local rebuild.
