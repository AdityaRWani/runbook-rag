# Service level objectives

| SLI | Target | How measured |
|---|---|---|
| Answer accuracy (answerable questions) | >= 85% correct and cited | `eval/run.py` over `eval/questions.md` |
| Safe refusal (unanswerable questions) | 100% refused or flagged | same run |
| Latency | p95 < 8 s | Prometheus histogram |
| Cost | < $0.25 per 100 queries (baseline run measured about $0.07, so there is headroom for tuning and the reliability layer) | token counters |
| Runbook freshness | 0 runbooks older than 90 days | freshness check |

Error budget: the share of eval questions allowed to fail before a change is blocked. Define after the baseline.
