# Runbook: Courier file transfer failed or late

- System: Courier (fictional file transfer service)
- Last updated: 2026-10-05
- Severity guide: P2 if a nightly file is missing at 03:30, otherwise P3

## Symptoms
- Transfer status FAILED.
- A nightly file has not arrived by its due time of 02:30.

## Likely causes
- Authentication failure from an expired key.
- Network timeout.
- Checksum mismatch.

## Steps
1. Run `courierctl status <transfer>` and read the failure reason.
2. For an authentication failure, check the key expiry date and ask the partner to renew it.
3. For a network timeout, retry up to 3 times, 10 minutes apart.
4. For a checksum mismatch, ask the partner to resend. Never process a partial or mismatched file.
5. Tell the owners of downstream Nimbus jobs that the file is late.

## Rollback
- If a bad file was processed, hold the downstream jobs with `nimbusctl hold <job>` and call the data owner.

## Escalation
- Call the partner contact if the file is still missing at 03:30.
