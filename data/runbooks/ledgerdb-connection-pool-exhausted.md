# Runbook: LedgerDB connection pool exhausted

- System: LedgerDB (fictional relational database)
- Last updated: 2026-11-12
- Severity guide: P2 if applications return errors, otherwise P3

## Symptoms
- Applications log "too many connections".
- The pool maximum is 200 connections.

## Likely causes
- One application leaking connections.
- Many idle sessions left open.

## Steps
1. Run `ledgerctl sessions --top 10 --by app` to find the application holding the most connections.
2. Close idle sessions older than 30 minutes with `ledgerctl kill-idle --older-than 30m`.
3. If one application is leaking, restart its instances one at a time.
4. Do not raise the pool maximum above 200 without approval from the DB on-call.

## Rollback
- None needed. Killed idle sessions reconnect on demand.

## Escalation
- DB on-call if errors continue after the idle sessions are closed.
