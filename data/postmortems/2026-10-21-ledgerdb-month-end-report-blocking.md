# Post-incident review: LedgerDB blocked by a month-end report

- Date: 2026-10-21
- Severity: P2
- Duration: 1 hour 10 minutes
- Systems: LedgerDB, Nimbus (fictional)

## Impact
Application queries timed out. Two batch jobs finished 50 minutes late.

## Cause
A month-end reporting query ran on the primary database and held locks for more than 20 minutes.

## Resolution
After the reporting team approved, the session was killed with `ledgerctl kill-session`. Locks cleared and the batch jobs resumed.

## Actions
- Move reporting queries to the replica. Due 2026-11-30.
