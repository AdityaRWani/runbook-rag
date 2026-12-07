# Evaluation results

Numbers live in machine-readable files that the report reads:
- `eval/history.csv`: one row per full evaluation run (LLM answers, graded).
- `eval/retrieval_experiments.json`: file-level retrieval experiments (free, no LLM).
- `eval/section_experiments.json`: section-level retrieval experiments (free, no LLM).
- `eval/source_sections.json`: which file::section holds each answer (retrieval annotation only).

This page is the narrative: what was tried, what happened, why.

## Run 1: baseline (2026-12-06, eval set v1)
Top 4 chunks by similarity. Accuracy 64%, refusal 100%, p95 2.6 s.
Nine failures. Three were real retrieval misses (Q01, Q12, Q28), one a real omission (Q19), and five were over-specified expected answers (Q02, Q03, Q06, Q25, Q27): the assistant answered the question asked, but my expected answer also demanded extra facts. I trimmed those five and called the result eval set v2. History keeps the v1 row, so the change is visible. The comparison between run 1 (v1) and run 2 (v2) is therefore not exactly like for like.

## Retrieval experiment 1: number of chunks and per-file cap
At k = 4 the chunks came from only 1.4 distinct files on average, because one file's sections filled the top 4. Larger k helps (88% to 96% by k = 8) but grows the context 1.9x. A per-file cap (max 2 chunks per file) reaches 96% file recall at nearly the baseline context size (907 vs 864 characters). Q12, which needs two specific files, is missed by every variant.

## Run 2: per-file cap (2026-12-06, eval set v2)
Accuracy 80%, refusal 100%, p95 2.7 s, cost $0.08 per 100 queries. Citations were right on all 25 answerable questions. The five failures:

| Q | Cause | Type |
|---|---|---|
| Q10 | Correct severity (P1); expected answer also demanded "page the incident commander", which the question did not ask | Eval flaw, left as is |
| Q28 | Right cause (expired partner key), but expected answer also demanded details the answer did not give; the answer quoted only the review title | Mostly eval flaw, thin retrieval |
| Q18 | Correct severity, then claimed there were no remediation steps: the Steps section was not retrieved | Real, caused by the cap |
| Q19 | Left out "page the incident commander": the Escalation section was not retrieved | Real, caused by the cap |
| Q12 | Needs two files; the LedgerDB runbook was never retrieved. The assistant correctly said it could not give those steps | Real retrieval miss |

The cap fixed one problem and created another: it kept the right file but could cut out its answer-bearing sections. File recall cannot see this.

Decision: Q10 and Q28 are not edited. The expected answers were already changed once after seeing results; more tuning against the same questions would make the score meaningless. A held-out set of new questions should be used for future scoring.

## Retrieval experiment 2: section-level recall
New metric: section recall (every labelled file::section chunk is in the retrieved set). Current setting scores 76%. Adding the key sections (Overview, Symptoms, Steps, Escalation) of the top-ranked file raises it to 92% for +456 characters of context. Adding top 2 files gives no further gain; top 3 reaches 96% for 2.3x the baseline context. Q12 is still missed.
Caveat: the labels are mine and conservative (an answer can be correct from a different section; Q25 passed the full run although its labelled Steps chunk was missing).
Available now as an opt-in: `RAG_EXPAND_FILES=1`. Not yet scored with the LLM.

## Next
1. Score `RAG_EXPAND_FILES=1` with a full LLM run.
2. Sub-query retrieval for questions that span two systems (Q12).
3. Write 10 held-out questions and score them once, untouched.

## Run 3: section expansion (2026-12-06, eval set v2)
Accuracy 92%, refusal 100%, p95 3.1 s, cost $0.09 per 100 queries. Q18 and Q19 (the failures this fix targeted) now pass, and Q10 passes too (the extra Escalation section now reaches the model). Two failures remain: Q12 (real retrieval miss: the LedgerDB runbook is never retrieved) and Q28 (over-specified expected answer, left as is).
Caveat: the fix was designed after seeing Q18 and Q19, so this score is on the set it was tuned on. Section expansion is now the default (`RAG_EXPAND_FILES=1`).

## Week 4: reliability layer
Retries (transient errors only), circuit breaker, per-query and per-process spend caps, fallback to runbook excerpts, Prometheus metrics, Grafana dashboard and burn-rate alert rules. 11 failure-injection tests pass. In a simulated stress run: at 40% model errors retries absorbed nearly everything (1 fallback in 40 requests); at 100% errors the breaker opened after the first few failures and every later request received excerpts. Verified in a running stack: all dashboard queries and alert rules evaluate, the fast-burn alert fires during the simulated outage, the breaker panel shows OPEN. A missing line in the first screenshot was a 5m burn rate of exactly 0 hiding on the axis, not a bad expression; the panel now keeps a zero line visible and uses fixed series colours.

## Held-out set (heldout-v1): scored once on 2026-12-07
`eval/heldout_questions.md`: 10 questions (8 answerable, 2 unanswerable) about documents none of the 30 tuning questions used: the certificate, Courier transfer and disk runbooks and three post-incident reviews. Each expected answer holds only the fact asked. All expected facts were checked against the source documents before committing, and the unanswerable questions were checked for near-miss text (a phone number for the "partner contact", which the runbook mentions but never gives).
Rules: scored once per system version, committed before its first run (this commit is the pre-registration), and no retrieval or prompt change is made in response to its results. If a failure here is fixed, those questions are burned and a fresh set (heldout-v2) is needed. The 92% on the tuned set is the number to compare it with: the gap is the overfitting.

### Result
Accuracy 100% (8 of 8 answerable, each correct and citing the right file), refusal 100% (2 of 2), p95 3.4 s, cost $0.07 per 100 queries. Scored once, no change made before or after.
Reading it: no overfitting gap was found (92% tuned, 100% held-out), but this is 8 answerable questions, so one miss would have moved it 12 points. It shows the section-expansion fix did not only help the questions it was designed on. It does not show 100% accuracy in general. The held-out questions were also easier than the tuned set (each asks for one fact in one file; none spans two systems like Q12). These questions are now used; a harder heldout-v2 is needed before the next scored change.

## Week 5: runbook freshness
`src/freshness.py` flags runbooks whose "Last updated" date is over 90 days old (boundary: 90 days is fresh, 91 is stale) or missing or invalid (not fresh: we cannot vouch for it). Post-incident reviews are exempt: they describe a past event. On 2026-12-07 it finds exactly the 2 planted stale runbooks (relay-dlq-growth, 139 days; gatewayd-certificate-expiry, 126 days) and exits 1. The service reports `stale_sources` for every answer (the cited runbooks, or the retrieved ones when nothing is cited), exposes `rag_stale_runbooks`, and the `RagStaleRunbooks` ticket alert fires after 5 minutes. 6 new tests (17 in all). The answer text, retrieval and prompts are unchanged, so no re-score was needed. It warns; it does not hide a stale runbook from answers, because a stale runbook can still be right and the person on call should decide.
