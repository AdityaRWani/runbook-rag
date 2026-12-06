# Post-incident review: Relay lag from a poison message

- Date: 2026-10-03
- Severity: P2
- Duration: 47 minutes
- Systems: Relay, payments feed consumers (fictional)

## Impact
Messages on one topic were delayed by up to 40 minutes. No data was lost.

## Cause
A producer sent one malformed message. A single partition stopped because the consumer retried it forever. Producers did not validate messages against a schema.

## Resolution
The malformed message was moved to the dead letter queue and the partition resumed.

## Actions
- Add schema validation at the producer. Due 2026-11-15.
- Lower the RelayLagHigh alert threshold from 20,000 to 10,000 messages.
