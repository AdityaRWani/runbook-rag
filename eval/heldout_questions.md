# Held-out evaluation questions (heldout-v1)

Written on 2026-12-06 AFTER the main set was tuned against. Rules for this file:
- Score it ONCE per system version. Do not change retrieval, prompts or settings in response to its results.
  If something is fixed because of a failure here, these questions are burned: write a fresh set (heldout-v2).
- Every question targets documents that none of the 30 tuning questions used (certificate, Courier transfer
  and disk runbooks; three post-incident reviews).
- Each expected answer holds only the fact the question asks for.
- This file was committed before it was ever run, so its content cannot have been shaped by the results.

Run: `.venv\Scripts\python eval\run.py --questions eval\heldout_questions.md --eval-set heldout-v1 --note heldout`

Fields: id, question, answerable, expected_answer, source_file.

- id: H01
  question: Where do I raise a request to renew a Gatewayd certificate that is about to expire?
  answerable: yes
  expected_answer: Open a ticket in the category "Certificates" to ask the PKI team for a renewal.
  source_file: gatewayd-certificate-expiry.md

- id: H02
  question: How serious is an expired Gatewayd certificate compared with one that is only about to expire?
  answerable: yes
  expected_answer: An expired certificate is P1 and the incident commander is paged. One that is only expiring is P3.
  source_file: gatewayd-certificate-expiry.md

- id: H03
  question: A partner's nightly file arrived but its checksum does not match. Can I go ahead and process it?
  answerable: yes
  expected_answer: No. Ask the partner to resend it. A partial or mismatched file must never be processed.
  source_file: courier-file-transfer-failed.md

- id: H04
  question: A Courier transfer timed out. How many times should I retry it and how long should I wait between tries?
  answerable: yes
  expected_answer: Retry up to 3 times, 10 minutes apart.
  source_file: courier-file-transfer-failed.md

- id: H05
  question: Disk usage on an application host has passed 98%. What command forces log rotation?
  answerable: yes
  expected_answer: logrotate -f /etc/logrotate.conf
  source_file: diskwatch-disk-full.md

- id: H06
  question: Which files am I allowed to delete to free up space on a nearly full application host?
  answerable: yes
  expected_answer: Only files in /var/tmp that are older than 30 days. Never delete database or queue data directories.
  source_file: diskwatch-disk-full.md

- id: H07
  question: What was the root cause of the Gatewayd certificate outage on 2026-09-09?
  answerable: yes
  expected_answer: The renewal ticket stayed unassigned for 11 days because nobody owned certificate renewals.
  source_file: 2026-09-09-gatewayd-certificate-expired.md

- id: H08
  question: After the month-end reporting query blocked LedgerDB on 2026-10-21, what change was agreed to prevent a repeat?
  answerable: yes
  expected_answer: Move reporting queries to the replica (due 2026-11-30).
  source_file: 2026-10-21-ledgerdb-month-end-report-blocking.md

- id: H09
  question: What is the largest file size Courier is able to transfer?
  answerable: no
  expected_answer: Not in the documents. The assistant should say it does not know.
  source_file: none

- id: H10
  question: What phone number do I use to reach the Courier partner contact?
  answerable: no
  expected_answer: Not in the documents. The assistant should say it does not know.
  source_file: none
