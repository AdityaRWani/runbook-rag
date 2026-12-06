# Post-incident review: Application host disk full, logging stopped

- Date: 2026-11-14
- Severity: P3
- Duration: 3 hours
- Systems: Application host (fictional)

## Impact
No user impact. Application logs were not written for 3 hours.

## Cause
A new service shipped without a log rotation configuration. Disk usage reached 97%.

## Resolution
Old logs were compressed and logrotate was forced.

## Actions
- Add log rotation to the service template.
