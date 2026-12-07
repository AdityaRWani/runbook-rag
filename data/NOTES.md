# Data notes

- All systems here are fictional: Nimbus (scheduler), Relay (message queue), LedgerDB (database), Gatewayd (API gateway), Courier (file transfer).
- 16 runbooks and 5 post-incident reviews. 30 evaluation questions, 5 unanswerable.
- Two runbooks are intentionally stale (older than 90 days from 2026-12-06): relay-dlq-growth (2026-07-21) and gatewayd-certificate-expiry (2026-08-03). They are the test fixtures for the freshness check (`python src/freshness.py`, tests/test_freshness.py) and are left stale on purpose; do not re-date them. diskwatch-disk-full (2026-09-12) becomes stale on 2026-12-12, which is the check working as intended.
- Question Q12 needs two runbooks. Q27 and Q28 need post-incident reviews.
- Week 1 data is done. Next is week 2: baseline RAG.
