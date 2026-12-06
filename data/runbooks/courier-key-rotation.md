# Runbook: Courier partner key rotation

- System: Courier (fictional file transfer service)
- Last updated: 2026-09-18
- Severity guide: P3 when planned, P2 if a key has already expired

## Symptoms
- Alert KeyExpiring fires 30 days before a partner key expires.
- Partner keys rotate every 180 days.

## Steps
1. Create a new key pair with `courierctl keygen <partner>`.
2. Send the public key to the partner through a ticket in the category "Partner Access".
3. Agree the cutover time inside the non-batch window of 10:00 to 16:00.
4. Install the key and test with `courierctl test <partner>`.
5. Keep the old key for 24 hours, then remove it.

## Rollback
- Re-enable the old key within the 24 hour window.

## Escalation
- Partner contact if they have not confirmed the new key 7 days before expiry.
