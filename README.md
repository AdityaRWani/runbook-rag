# runbook-rag

A runbook RAG assistant, run like a production service.

Status: scaffold (week 1 of 5). All data is synthetic.

## What it does
Answers "what do I do when X fails?" from runbooks and post-incident reviews, cites its sources, and refuses when the answer is not in the documents.

## Plan
1. Data, evaluation set and SLOs
2. Baseline RAG
3. Evaluation harness and tuning
4. Reliability layer (timeouts, retries, fallback, cost cap, Prometheus, Grafana)
5. Post-mortem, deploy with Terraform, publish

## Layout
- `data/runbooks/` synthetic runbooks
- `data/postmortems/` synthetic post-incident reviews
- `eval/` evaluation questions and runner
- `src/` application code
- `infra/` Terraform (week 5)
- `dashboards/` Grafana exports
- `SLO.md` service level objectives

Results, cost per 100 queries and lessons learned will be added as each week completes.
