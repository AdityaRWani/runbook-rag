# runbook-rag

Public portfolio project: a runbook RAG assistant operated like a production service (SLOs, evaluation set, observability, cost cap).

## Rules
- All data is synthetic. Invented systems only (fictional scheduler, queue, database).
- Never include employer names, client names, real hostnames, real incident details or real people.
- Never commit secrets or API keys. Use `.env` (gitignored).
- Every change that touches retrieval or prompts must re-run `eval/run.py` and record the result in `eval/RESULTS.md`.
- SLOs live in `SLO.md`. If a target changes, say why in the commit message.
- When mentioning AI tooling in docs, name Claude Code explicitly.
- Keep the repo private until the final sensitive-content check in week 5.
