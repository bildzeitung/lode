---
id: b46nv
date: 2026-06-17
status: open
supersedes: []
related: []
---
- **Rerank model + threshold tuning.** The rerank *stage* ships in v1 ([retrieval.md](../retrieval.md))
  with a default local cross-encoder behind a toggle; choosing/tuning the model and cutoffs — and
  A/B'ing rerank vs none — waits until there's a real corpus to evaluate against. Don't tune
  pre-data.
