# Runbook: Relay dead letter queue growing

- System: Relay (fictional message queue)
- Last updated: 2026-07-21
- Severity guide: P3, P2 if the affected topic feeds the nightly batch

## Symptoms
- Dead letter queue (DLQ) depth above 50 messages, or growing faster than 10 per minute.

## Likely causes
- Schema change by a producer.
- Transient downstream timeouts.

## Steps
1. Sample the queue with `relayctl dlq-peek --n 5`.
2. Find the common error in the samples.
3. If it is a schema error, contact the producer team. Do not replay.
4. If it is a transient timeout, replay with `relayctl dlq-replay --rate 20/s`.
5. Never replay the whole queue at once.

## Rollback
- Stop a replay with `relayctl dlq-replay --stop`.

## Escalation
- Producer team for schema errors.
