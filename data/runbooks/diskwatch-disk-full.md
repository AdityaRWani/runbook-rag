# Runbook: Application host disk almost full

- System: Application hosts (Linux)
- Last updated: 2026-09-12
- Severity guide: P3 above 90% usage, P2 above 98%

## Symptoms
- Alert DiskHigh: disk usage above 90%.

## Likely causes
- Logs not rotated.
- Large temporary files.

## Steps
1. Run `df -h` to find the full filesystem.
2. Find the biggest directories with `du -xh --max-depth=2 /var | sort -h | tail`.
3. Compress logs older than 7 days.
4. Delete only files in /var/tmp older than 30 days.
5. Never delete database or queue data directories.
6. If usage is above 98%, force rotation with `logrotate -f /etc/logrotate.conf`.

## Rollback
- Compressed logs can be restored with `gunzip`. Deleted files cannot be recovered.

## Escalation
- Call the infrastructure team if you cannot free at least 10% of the disk.
