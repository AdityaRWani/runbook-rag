# Service level objectives

Two kinds of SLO, because quality and availability are measured differently.

## Offline (measured by the evaluation set, `eval/run.py`)
| SLI | Target |
|---|---|
| Answer accuracy (answerable questions: correct and cited) | 85% or more |
| Safe refusal (unanswerable questions refused, nothing invented) | 100% |

## Online (measured by Prometheus, see `ops/` and `dashboards/`)
| SLI | Target | Metric |
|---|---|---|
| Availability: requests handled by the model path (answered or refused) | 99% | `rag_requests_total{outcome}` |
| Latency p95 | under 8 s | `rag_request_latency_seconds` |
| Cost per 100 queries | under $0.25 (a real run measured about $0.08) | `rag_cost_dollars_total` |
| Runbook freshness | 0 runbooks older than 90 days (a missing date also counts) | `rag_stale_runbooks`, alert `RagStaleRunbooks`; list them with `python src/freshness.py` |

Error budget: the availability SLO of 99% leaves 1% of requests. Burn rate = (1 - availability) / 0.01, so a burn rate of 1 spends the budget exactly on schedule. Alerts use two windows that must agree, so a short blip does not page: fast burn (14.4x over 5 min and 1 h, pages) and slow burn (6x over 30 min and 6 h, ticket). See `ops/prometheus/alerts.yml`.

Definitions: a **fallback** (model path failed, runbook excerpts returned instead) counts against availability even though the user still gets something useful. A **refusal** counts as available: saying "I don't know" is correct behaviour.

## Failure behaviour (tested in `tests/test_reliability.py`)
| Failure | Behaviour |
|---|---|
| Model timeout, network error, rate limit, 5xx | Up to 3 attempts, exponential backoff with jitter (0.5 s base), 10 s per attempt, 20 s total deadline |
| Auth error or bad request | Not retried (it will not fix itself); fallback |
| 3 consecutive failed requests | Circuit breaker opens for 30 s: the model is skipped, runbook excerpts are returned; then one trial request |
| Estimated cost above $0.01 for one query | Model skipped, excerpts returned |
| Process spend budget exhausted ($1.00 default) | Model skipped, excerpts returned |
| Vector index missing | Error outcome with a clear message; no crash |
| Nothing retrieved | Refusal without calling the model |

Limits: the breaker and budget are per process and reset on restart. Spend uses the configured token prices, so it is an estimate.
