# Runbook: Gatewayd high latency

- System: Gatewayd (fictional API gateway)
- Last updated: 2026-10-22
- Severity guide: P2 if p95 latency stays above 2 seconds for 10 minutes

## Symptoms
- p95 latency above 2 seconds for 10 minutes.

## Likely causes
- Slow upstream.
- Gateway nodes short of CPU.
- One client sending very heavy traffic.

## Steps
1. Compare upstream latency with gateway latency on the dashboard.
2. If node CPU is above 80%, add nodes with `gatewayctl scale --nodes 6`. The default is 4 nodes and the maximum is 6.
3. Run `gatewayctl top-clients` to find a heavy client.
4. Limit that client with `gatewayctl ratelimit set <client> 100/s`.

## Rollback
- Remove the limit with `gatewayctl ratelimit clear <client>`.

## Escalation
- Notify the upstream owner if the slowness is in the upstream.
