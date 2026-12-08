# Public release checklist

Tick each item before switching the repo from private to public. Nothing here is automated; the last step is a manual decision.

## 1. Content scan (done 2026-12-07, repeat after any later change)
- [x] No real client, employer or bank names in code, data, docs or history
- [x] No credentials, tokens or private keys (`.env.example` holds placeholders only)
- [x] All systems in `data/` are fictional (Nimbus, Relay, LedgerDB, Gatewayd, Courier); see `data/NOTES.md`
- [ ] Re-run: search the working tree and `git log -p` for the employer name, the client bank name, email addresses and `sk-` style keys
- [ ] Open every file under `docs/` and `report/` once and read it as a stranger would

## 2. Security
- [x] Prometheus and Grafana published on 127.0.0.1 only (`ops/docker-compose.yml`)
- [ ] Grafana admin password in compose is not a real password you use elsewhere
- [ ] `src/serve.py` binds 0.0.0.0 so the Prometheus container can scrape it; README says to run it on a trusted machine only (add this line if missing)
- [ ] The API key is read from the environment, never committed; confirm `.gitignore` covers `.env`
- [ ] Turn on GitHub secret scanning and push protection after the repo is public

## 3. Honesty of claims
- [ ] README states held-out results come from a small question set (30 dev, held-out set size stated) and are a smoke test, not a benchmark
- [ ] README says the data is synthetic and the system has not run against real incidents
- [ ] Numbers in README, `eval/RESULTS.md`, `report/` and `docs/index.html` agree with `eval/history.csv`
- [ ] The stale-runbook fixtures are explained (two runbooks are stale on purpose)

## 4. Repo hygiene
- [x] MIT licence present, name matches
- [ ] README top section answers: what it is, one screenshot, how to run in 5 commands
- [ ] `requirements.txt` installs on a clean virtualenv and `pytest` passes there
- [ ] Screenshots current; retake the Prometheus alert screenshot to show the stale-runbook alert
- [ ] Commit email: history uses `aditya.wani@yahoo.com`, the same address as the CV and LinkedIn. Accept it, or rewrite history first (a force push is a separate, explicit decision)
- [ ] Repo description and topics set (rag, sre, observability, prometheus, claude, runbooks)

## 5. Go public (your decision)
- [ ] GitHub, Settings, Danger Zone, Change visibility, Public
- [ ] Remove "Keep the repo private until..." from `CLAUDE.md`
- [ ] Add the project to the CV (Projects line) and cover letter template with the link
- [ ] Add the link to LinkedIn: Featured, Projects section, and post 2 from `temp/linkedin_profile_update.md` in the ai-job-search repo
- [ ] Pin the repo on your GitHub profile
