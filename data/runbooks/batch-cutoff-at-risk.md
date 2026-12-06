# Runbook: Nightly batch cutoff at risk

- System: Nimbus (fictional batch scheduler) and the nightly batch
- Last updated: 2026-11-18
- Severity guide: P2 at 60 minutes before cutoff, P1 at 30 minutes if the forecast still misses

## Symptoms
- The critical path is projected to finish after the 06:00 cutoff.

## Steps
1. At 90 minutes before cutoff, tell the batch lead.
2. At 60 minutes before cutoff, open a P2 incident bridge.
3. Get the projected finish time with `nimbusctl forecast`.
4. Defer non-critical jobs with `nimbusctl defer <job>`. Only jobs tagged non-critical may be deferred. Never defer jobs tagged regulatory.
5. Update business stakeholders every 30 minutes.
6. At 30 minutes before cutoff, if the forecast still finishes after 06:00, declare P1.

## Rollback
- Release deferred jobs with `nimbusctl release <job>` after the critical path completes.

## Escalation
- Inform the head of operations when P1 is declared.
