# Evaluation results

| Date | Change | Accuracy | Refusal | p95 latency | Cost / 100 q |
|---|---|---|---|---|---|

## Retrieval-only baseline (no LLM, 2026-12-06)
Chunk by heading, default Chroma embeddings (all-MiniLM-L6-v2), top 4. Recall@4 = 88% (22/25 answerable questions).
Misses: Q01 and Q12 (top 4 filled by chunks from one file, so the expected file is crowded out), Q28 (post-incident review outranked by a runbook).
Next: try more chunks, a per-file diversity cap, and metadata-aware queries. Then run the full evaluation with the LLM.
