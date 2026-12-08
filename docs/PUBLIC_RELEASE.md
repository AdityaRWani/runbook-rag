# Public release checklist

Tick each item before switching the repo from private to public. Nothing here is automated; the last step is a manual decision.

## 1. Content scan (done 2026-12-07, repeat after any later change)
- [x] No real client, employer or bank names in code, data, docs or history
- [x] No credentials, tokens or private keys (`.env.example` holds placeholders only)
- [x] All systems in `data/` are fictional (Nimbus, Relay, LedgerDB, Gatewayd, Courier); see `data/NOTES.md`
- [x] Re-run 2026-12-08: working tree and all history searched for employer, bank names, email addresses, phone, local paths and key patterns; clean (only the Yahoo address in commits and LICENSE)
- [x] `pip-audit`: 5 chromadb advisories, all server-mode only; noted in README
- [ ] Open every file under `docs/` and `report/` once and read it as a stranger would

## 2. Security
- [x] Prometheus and Grafana published on 127.0.0.1 only (`ops/docker-compose.yml`)
- [x] Grafana admin password in compose is the default admin/admin (local only); README says to change it for any other use
- [x] `src/serve.py` binds 0.0.0.0 so the Prometheus container can scrape it; README says to run it on a trusted machine only
- [ ] The API key is read from the environment, never committed; confirm `.gitignore` covers `.env`
- [ ] Turn on GitHub secret scanning and push protection after the repo is public

## 3. Honesty of claims
- [x] README states held-out results come from a small question set (10 questions, 8 scored for accuracy) and are not a benchmark
- [x] README says the data is synthetic (no real incidents)
- [ ] Numbers in README, `eval/RESULTS.md`, `report/` and `docs/index.html` agree with `eval/history.csv`
- [ ] The stale-runbook fixtures are explained (two runbooks are stale on purpose)

## 4. Repo hygiene
- [x] MIT licence present, name matches
- [ ] README top section answers: what it is, one screenshot, how to run in 5 commands
- [x] `requirements.txt` installs on a clean virtualenv and all 17 tests pass there (`python -m unittest discover -s tests`; verified 2026-12-08 in a fresh clone)
- [x] Screenshots current (retaken 2026-12-08; stale-runbook alert shown firing)
- [ ] Commit email: history uses `aditya.wani@yahoo.com`, the same address as the CV and LinkedIn. Accept it, or rewrite history first (a force push is a separate, explicit decision)
- [ ] Repo description and topics set (rag, sre, observability, prometheus, claude, runbooks)

## 5. Go public (your decision)
- [x] GitHub, Settings, Danger Zone, Change visibility, Public (done 2026-12-08)
- [x] Remove "Keep the repo private until..." from `CLAUDE.md`
- [ ] Add the project to the CV (Projects line) and cover letter template with the link
- [ ] Add the link to LinkedIn: Featured, Projects section, and post 2 from `temp/linkedin_profile_update.md` in the ai-job-search repo
- [ ] Pin the repo on your GitHub profile
