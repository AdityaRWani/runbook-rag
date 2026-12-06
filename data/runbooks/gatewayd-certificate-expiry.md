# Runbook: Gatewayd certificate expiring or expired

- System: Gatewayd (fictional API gateway)
- Last updated: 2026-08-03
- Severity guide: P3 when expiring, P1 once expired

## Symptoms
- Alert CertExpiring fires at 14 days before expiry.
- Clients see TLS handshake failures after expiry.

## Likely causes
- Renewal was missed.

## Steps
1. List certificates with `gatewayctl certs list`.
2. Open a ticket in the category "Certificates" to ask the PKI team for a renewal.
3. Install the new certificate with `gatewayctl certs install <file>`.
4. Reload with `gatewayctl reload`. This causes no downtime.
5. Verify the new expiry date with `openssl s_client`.

## Rollback
- Run `gatewayctl certs rollback` to restore the previous certificate. This only works if the old one has not expired.

## Escalation
- Treat an expired certificate as P1 and page the incident commander.
