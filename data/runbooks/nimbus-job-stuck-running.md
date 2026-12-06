# Runbook: Nimbus job stuck in RUNNING

- System: Nimbus (fictional batch scheduler)
- Last updated: 2026-10-14
- Severity guide: P2 if the job is on the critical path for the 06:00 batch cutoff, otherwise P3

## Symptoms
- Job state is RUNNING for more than 2x its median runtime.
- No new log output for 15 minutes.

## Likely causes
- Waiting on a file lock.
- Blocked by a database session (see ledgerdb-slow-query-blocking).
- Hung Nimbus agent on the job host.

## Steps
1. Run `nimbusctl status <job>` and read the last heartbeat time.
2. Tail the job log for the last output line.
3. If the heartbeat is older than 10 minutes, run `nimbusctl probe-agent <host>`.
4. If the log shows a database wait, follow the ledgerdb-slow-query-blocking runbook first.
5. If the agent is hung, run `nimbusctl kill <job> --soft` and wait 2 minutes. Use `--hard` only with the batch lead's approval.
6. Rerun with `nimbusctl rerun <job> --from-step failed`.

## Rollback
- If the rerun creates duplicate output, run `nimbusctl reconcile <job>`.

## Escalation
- Page the batch lead if the critical-path cutoff is less than 60 minutes away.
