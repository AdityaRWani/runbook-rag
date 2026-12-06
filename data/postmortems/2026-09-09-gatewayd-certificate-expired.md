# Post-incident review: Gatewayd certificate expired

- Date: 2026-09-09
- Severity: P1
- Duration: 38 minutes
- Systems: Gatewayd (fictional)

## Impact
Clients saw TLS handshake failures on the public endpoint for 38 minutes.

## Cause
The renewal ticket stayed unassigned for 11 days. Nobody owned certificate renewals.

## Resolution
The PKI team issued an emergency certificate. It was installed with `gatewayctl certs install` and `gatewayctl reload`.

## Actions
- Assign a named owner for each certificate.
- Review the renewal ticket queue every Monday.
