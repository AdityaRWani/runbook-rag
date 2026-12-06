# Runbook: Relay consumer lag high

- System: Relay (fictional message queue)
- Last updated: 2026-11-02
- Severity guide: P2 if lag is still rising after 30 minutes, otherwise P3

## Symptoms
- Alert RelayLagHigh: more than 10,000 messages behind on any topic for 10 minutes.

## Likely causes
- Slow consumer.
- Consumer crash loop.
- Poison message blocking one partition.
- Uneven partition load.

## Steps
1. Run `relayctl lag --group <group>` to see lag per partition.
2. Check the consumer processes for repeated restarts.
3. If one partition is stuck, a poison message is likely. Move it with `relayctl dlq-move --partition <N> --offset <O>`.
4. If consumers are healthy but slow, scale up with `relayctl scale <group> --replicas 8`. The maximum is 8.
5. Confirm that lag is falling within 15 minutes.

## Rollback
- When lag is below 1,000, scale back to the default of 4 replicas.

## Escalation
- Page the messaging team if lag is still rising after 30 minutes.
