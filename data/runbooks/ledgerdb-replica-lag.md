# Runbook: LedgerDB replica lag

- System: LedgerDB (fictional relational database)
- Last updated: 2026-11-15
- Severity guide: P3, P2 if lag is above 600 seconds

## Symptoms
- Replica lag above 120 seconds.
- Read-only dashboards show stale data.

## Likely causes
- Long-running transaction on the primary.
- Network problem between primary and replica.

## Steps
1. Run `ledgerctl replica-status`.
2. Check for a long-running transaction on the primary.
3. Check the network path between the two hosts.
4. If lag is above 600 seconds, route reads to the primary with `ledgerctl read-route primary`. Keep this for at most 30 minutes, and only while primary CPU stays below 70%.

## Rollback
- Run `ledgerctl read-route replica` once lag is below 60 seconds.

## Escalation
- DB on-call if lag is still above 600 seconds after 30 minutes.
