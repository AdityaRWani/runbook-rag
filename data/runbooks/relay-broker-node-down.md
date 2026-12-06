# Runbook: Relay broker node down

- System: Relay (fictional message queue)
- Last updated: 2026-11-25
- Severity guide: P2 with one broker down, P1 with two or more down

## Symptoms
- Alert RelayBrokerDown.
- The cluster has 3 brokers and tolerates the loss of 1.

## Likely causes
- Broker process crash.
- Host failure.

## Steps
1. Run `relayctl cluster-status`.
2. If 2 of 3 brokers are up, the cluster is degraded, not down. Treat it as P2.
3. Restart the failed broker with `systemctl restart relay-broker`.
4. Wait for it to rejoin. Resync can take up to 20 minutes.
5. Do not restart another broker until the first one is in sync.
6. If two brokers are down, declare P1 and stop producers with `relayctl pause-producers`.

## Rollback
- Resume producers with `relayctl resume-producers` once at least 2 brokers are in sync.

## Escalation
- Always inform the messaging team. For P1, page the incident commander.
