# runbook-rag

A runbook RAG assistant, run like a production service. It answers "what do I do when X fails?" from runbooks and post-incident reviews, cites its sources, refuses when the documents do not hold the answer, and degrades to plain runbook excerpts when the model is unavailable.

All data is synthetic: fictional systems (Nimbus scheduler, Relay queue, LedgerDB, Gatewayd, Courier), no real incidents.

## Status (week 4 of 5)
| SLO | Target | Latest run |
|---|---|---|
| Answer accuracy | 85% or more | 92% (met) |
| Safe refusal | 100% | 100% (met) |
| Latency p95 | under 8 s | 3.1 s (met) |
| Cost per 100 queries | under $0.25 | $0.09 (met) |
| Availability (online) | 99% | defined and alerting configured; not yet measured on real traffic |

Latest scored run: section expansion, eval set v2, 30 questions (5 unanswerable). Results page: [`docs/index.html`](docs/index.html). Narrative: [`eval/RESULTS.md`](eval/RESULTS.md). Targets and failure behaviour: [`SLO.md`](SLO.md).

**Caveat:** the section-expansion fix was designed after seeing the failures it fixes, so 92% is measured on the questions it was tuned on. The held-out set (`eval/heldout_questions.md`, 10 questions about documents the tuning never touched) was scored once on 2026-12-07: 100% accuracy (8 of 8) and 100% refusal (2 of 2). No overfitting gap showed, but 8 questions is a small sample and they were single-fact questions, easier than the tuned set. Treat it as "the fix generalised", not as "100% accurate".

## What I found so far
- With 4 retrieved chunks, results came from only 1.4 distinct files: one file crowded out the others. A per-file cap fixed that at about half the context of simply retrieving more.
- The cap then cut out answer sections of the right file. File recall could not see this; section recall and the full evaluation did. Adding the key sections of the top file took accuracy from 80% to 92%.
- Five expected answers in my first eval set asked for more than the questions did. I trimmed them once, kept both score rows, and left the remaining over-specified one (Q28) alone rather than tune the test to the score.

## How it works
1. `src/ingest.py` splits documents by heading into 119 chunks (local Chroma store, default embeddings).
2. `src/ask.py` retrieves the top chunks (max 2 per file, plus the key sections of the top file), asks Claude to answer only from them with file citations, and refuses with a fixed phrase otherwise.
3. Reliability (`src/reliability.py`): retries with backoff for transient errors only, a circuit breaker, per-query and per-process spend caps, and a fallback that returns runbook excerpts. Prometheus metrics in `src/metrics.py`.
4. `eval/run.py` scores all questions and appends to `eval/history.csv`. `--retrieval-only` runs free, without any API call.
5. `report/build_report.py` builds the results page from the data files.

## Reliability and observability
- 17 tests (11 failure-injection, 6 freshness), no network or cost: `python -m unittest discover -s tests -v`. They cover retries, a non-retryable error, the breaker opening and recovering, both cost caps, an empty retrieval and a missing index.
- Simulated traffic (fake model, zero cost, clearly not evaluation data) walks through normal, slow, degraded, outage and recovery phases: `python src/simulate.py --duration 900`.
- Prometheus and Grafana: `docker compose -f ops/docker-compose.yml up -d`, then open Grafana on port 3000. The dashboard (`dashboards/rag-slo.json`) and alert rules (`ops/prometheus/alerts.yml`, multi-window burn rates) are provisioned automatically. Regenerate the dashboard with `python ops/gen_dashboard.py`.
- Verified here: tests; YAML and JSON validity; the metrics endpoint under injected failures; all 14 dashboard queries and all 9 rules against a live Prometheus (the fast-burn alert fires during the simulated outage); the dashboard rendering in Grafana. Series colours are fixed by meaning (answered green, fallback orange, burn rates blue and violet), and the burn panel keeps a zero line off the axis edge.

### Screenshots (simulated traffic, not evaluation data)
![Grafana SLO dashboard during a simulated outage](docs/img/dashboard-outage.jpg)
*Grafana during a simulated outage (fake model, zero cost). The circuit breaker opens, requests fall back to runbook excerpts, and the burn rates cross the alert thresholds.*

![Prometheus alerts evaluating the same run](docs/img/prometheus-dashboard-outage.jpg)
*Prometheus alerts during a simulated run: the stale-runbook alert is firing (2 runbooks past the 90-day freshness SLO, left stale on purpose as test fixtures), slow burn and p95 latency are pending.*

## Run it
```
python -m venv .venv && .venv\Scripts\pip install -r requirements.txt
copy .env.example .env        # add your API key and token prices; set a spending limit first
.venv\Scripts\python src\ingest.py
.venv\Scripts\python eval\run.py --retrieval-only
.venv\Scripts\python eval\run.py --note my-run
.venv\Scripts\python report\build_report.py
.venv\Scripts\python src\serve.py        # GET /ask?q=...  metrics on :8000
```

**Local demo only.** `serve.py` listens on all interfaces so the Prometheus container can scrape it, and has no authentication: run it on a trusted machine, not an exposed host. The compose stack publishes Prometheus and Grafana on 127.0.0.1 only, and Grafana uses the default `admin` / `admin` login, which is fine for a local demo and must be changed before any other use.

**Dependency advisories.** A scanner such as `pip-audit` currently reports five advisories against `chromadb` 1.5.9, with no fixed version published (checked 2026-12-08). They concern ChromaDB's server mode: its HTTP API with `trust_remote_code`, and its tenant permission checks. This project uses only the embedded `PersistentClient` (`src/ingest.py`, `src/ask.py`), never runs a ChromaDB server, and does not set `trust_remote_code`, so they do not apply here. Re-check and upgrade when a fix ships.

## Layout
- `data/runbooks/`, `data/postmortems/`: synthetic documents
- `eval/`: questions, runner, experiments, history, failure analysis
- `src/`: ingest, ask, reliability, metrics, service, simulator
- `tests/`: failure-injection tests
- `ops/`, `dashboards/`: Prometheus, Grafana, alert rules
- `report/`, `docs/`: results page builder and output
- `SLO.md`: service level objectives and failure behaviour

## Limits
30 questions (one question moves a score by 3 to 4 points), one author, synthetic data, one run per setting. The breaker and budget are per process. The 10-question held-out set scored 100% but is small and easy; a harder heldout-v2 is needed. Runbook freshness is checked (`python src/freshness.py`, `rag_stale_runbooks` metric and alert; answers list `stale_sources`). Next: sub-query retrieval for questions spanning two systems (Q12), and a public write-up.
