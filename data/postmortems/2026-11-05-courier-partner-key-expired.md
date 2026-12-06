# Post-incident review: Courier file missing after partner key expired

- Date: 2026-11-05
- Severity: P1
- Duration: nightly batch finished at 06:40, 40 minutes after the cutoff
- Systems: Courier, Nimbus (fictional)

## Impact
The partner's nightly file arrived 2 hours late. Downstream jobs started late and the batch missed the 06:00 cutoff.

## Cause
The partner key expired. The KeyExpiring alert did not exist, so nobody renewed it.

## Resolution
A new key was installed and the transfer was resent.

## Actions
- Add the KeyExpiring alert at 30 days before expiry.
- Write the key rotation runbook.
