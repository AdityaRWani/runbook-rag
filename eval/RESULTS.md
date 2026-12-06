# Evaluation results

| Date | Change | Accuracy | Refusal | p95 latency | Cost / 100 q |
|---|---|---|---|---|---|

## Retrieval-only baseline (no LLM, 2026-12-06)
Chunk by heading, default Chroma embeddings (all-MiniLM-L6-v2), top 4. Recall@4 = 88% (22/25 answerable questions).
Misses: Q01 and Q12 (top 4 filled by chunks from one file, so the expected file is crowded out), Q28 (post-incident review outranked by a runbook).
Next: try more chunks, a per-file diversity cap, and metadata-aware queries. Then run the full evaluation with the LLM.
| 2026-12-06 | baseline | 64% | 100% | 2.6s | n/a |

## Baseline analysis (2026-12-06)
First full run: accuracy 64%, refusal 100%, p95 2.6 s (see table). 9 failures:
- Retrieval failures (real): Q01, Q12, Q28. Same misses as the retrieval-only run.
- Omission (real): Q19 left out "page the incident commander".
- Over-specified expected answers (eval set flaw, not the assistant): Q02, Q03, Q06, Q25, Q27. The answers were correct on the fact asked, but my expected answers also required extra facts.
Eval set v2 (this commit) trims those five expected answers to the fact each question asks. Q01, Q12, Q19 and Q28 are unchanged. The 64% row stays in the table as the original baseline. Scores from now on use v2.
