# Runbook: Nimbus job in FAILED_DEP state

- System: Nimbus (fictional batch scheduler)
- Last updated: 2026-09-30
- Severity guide: P3 unless the job is on the critical path, then P2

## Symptoms
- Job state is FAILED_DEP.
- An upstream job failed, or an expected file has not arrived.

## Likely causes
- Upstream job failure.
- Late or missing input file (see courier-file-transfer-failed).

## Steps
1. Run `nimbusctl deps <job>` to find the failing upstream item.
2. Fix the upstream problem first.
3. Do not force-release a dependency unless the data owner confirms the data is complete.
4. After the upstream job succeeds, dependents release automatically within 5 minutes.
5. If they do not release, run `nimbusctl release <job>`.

## Rollback
- If a job was released by mistake, run `nimbusctl hold <job>` and tell the data owner.

## Escalation
- Contact the data owner for any file-based dependency.
