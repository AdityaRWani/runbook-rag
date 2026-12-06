# Runbook: Gatewayd 5xx error spike

- System: Gatewayd (fictional API gateway)
- Last updated: 2026-11-20
- Severity guide: P1 if the 5xx rate is above 10% for 10 minutes, P2 if above 2% for 5 minutes

## Symptoms
- 5xx rate above 2% for 5 minutes.

## Likely causes
- One failing upstream service.
- Gateway node overload or exhausted connection pool.
- A recent deployment.

## Steps
1. Open the Gatewayd dashboard and check whether the errors come from one upstream.
2. If one upstream, turn on its circuit breaker with `gatewayctl breaker on <upstream>` and notify the owner.
3. If all upstreams are affected, check node CPU and the connection pool. Restart one node at a time with `gatewayctl restart --node <N>`, with 5 minutes between nodes.
4. If a deployment went out in the last 60 minutes, roll it back.

## Rollback
- Turn the breaker off with `gatewayctl breaker off <upstream>` after the upstream recovers.

## Escalation
- Declare P1 and page the incident commander when the 5xx rate is above 10% for 10 minutes.
