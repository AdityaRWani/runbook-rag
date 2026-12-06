# runbook-rag

A runbook RAG assistant, run like a production service. It answers "what do I do when X fails?" from runbooks and post-incident reviews, cites its sources, and refuses when the documents do not hold the answer.

All data is synthetic: fictional systems (Nimbus scheduler, Relay queue, LedgerDB, Gatewayd, Courier), no real incidents.

## Status (week 3 of 5)
| SLO | Target | Latest run |
|---|---|---|
| Answer accuracy | 85% or more | 80% (not met) |
| Safe refusal | 100% | 100% |
| Latency p95 | under 8 s | 2.7 s |
| Cost per 100 queries | under $0.25 | $0.08 |

Latest scored run: per-file cap, eval set v2, 30 questions (5 unanswerable). Full results page: [`docs/index.html`](docs/index.html). Narrative: [`eval/RESULTS.md`](eval/RESULTS.md).

## What I found so far
- With 4 retrieved chunks, results came from only 1.4 distinct files: one file crowded out the others. A per-file cap fixed that at about half the context of simply retrieving more.
- The cap then cut out answer sections of the right file. File recall could not see this; section recall and the full evaluation did.
- Five expected answers in my first eval set asked for more than the questions did. I trimmed them once, kept both score rows, and moved further tuning to a held-out set.

## How it works
1. `src/ingest.py` splits documents by heading into 119 chunks (local Chroma store, default embeddings).
2. `src/ask.py` retrieves the top chunks (max 2 per file), asks Claude to answer only from them with file citations, and refuses with a fixed phrase otherwise. Opt-in `RAG_EXPAND_FILES=1` adds the key sections of the top file.
3. `eval/run.py` scores all questions (accuracy, refusal, latency, cost) and appends to `eval/history.csv`. `--retrieval-only` runs free, without any API call.
4. `report/build_report.py` builds the results page from the data files.

## Run it
```
python -m venv .venv && .venv\Scripts\pip install -r requirements.txt
copy .env.example .env        # add your API key and token prices; set a spending limit first
.venv\Scripts\python src\ingest.py
.venv\Scripts\python eval\run.py --retrieval-only
.venv\Scripts\python eval\run.py --note my-run
.venv\Scripts\python report\build_report.py
```

## Layout
- `data/runbooks/`, `data/postmortems/`: synthetic documents
- `eval/`: questions, runner, experiments, history, failure analysis
- `src/`: ingest and ask
- `report/`, `docs/`: results page builder and output
- `SLO.md`: service level objectives

## Limits
30 questions (one question moves a score by 3 to 4 points), one author, synthetic data, one run per setting. Next: score section expansion with the model, sub-query retrieval for questions spanning two systems, a held-out question set, then the reliability layer (timeouts, retries, Prometheus, Grafana).
