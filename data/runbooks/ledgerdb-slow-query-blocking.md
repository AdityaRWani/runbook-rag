# Runbook: LedgerDB slow queries and blocking

- System: LedgerDB (fictional relational database)
- Last updated: 2026-10-28
- Severity guide: P2 if application timeouts are visible to users

## Symptoms
- Queries take longer than 30 seconds.
- Lock wait alert fires.
- Applications report timeouts.

## Likely causes
- A long-running reporting query holding locks.
- A batch transaction holding locks.

## Steps
1. Run `ledgerctl blockers` to find the head blocker session.
2. Check its query text and age.
3. If the head blocker is a reporting query older than 20 minutes, ask the reporting team, then run `ledgerctl kill-session <id>`.
4. If the head blocker belongs to a batch job, do not kill it. Check the Nimbus job and call the DB on-call.
5. Run `ledgerctl blockers` again to confirm it is empty.

## Rollback
- A killed session's transaction rolls back automatically. Rollback time is about the same as the work already done.

## Escalation
- DB on-call if the head blocker is a batch job or the rollback takes longer than 10 minutes.
