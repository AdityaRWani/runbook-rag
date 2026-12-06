# Evaluation questions

Fields: id, question, answerable, expected_answer, source_file.
Target is 30 questions, 5 unanswerable. This is the first batch (15, 3 unanswerable).

- id: Q01
  question: A Nimbus job has shown no log output for 15 minutes. How do I check whether its agent is alive?
  answerable: yes
  expected_answer: Run `nimbusctl status <job>` to read the last heartbeat. If it is older than 10 minutes, run `nimbusctl probe-agent <host>`.
  source_file: nimbus-job-stuck-running.md

- id: Q02
  question: When may I use a hard kill on a stuck Nimbus job?
  answerable: yes
  expected_answer: Only after a soft kill and a 2 minute wait, and with the batch lead's approval.
  source_file: nimbus-job-stuck-running.md

- id: Q03
  question: A Nimbus job is in FAILED_DEP. Can I force-release it?
  answerable: yes
  expected_answer: Not unless the data owner confirms the data is complete. Fix the upstream problem first, then dependents release within 5 minutes, or use `nimbusctl release <job>`.
  source_file: nimbus-job-failed-dependency.md

- id: Q04
  question: What is the maximum number of replicas I can scale a Relay consumer group to?
  answerable: yes
  expected_answer: 8 replicas, set with `relayctl scale <group> --replicas 8`. The default is 4.
  source_file: relay-consumer-lag.md

- id: Q05
  question: One partition in Relay is stuck while the others are fine. What is the likely cause and fix?
  answerable: yes
  expected_answer: A poison message. Move it to the dead letter queue with `relayctl dlq-move --partition <N> --offset <O>`.
  source_file: relay-consumer-lag.md

- id: Q06
  question: The Relay dead letter queue is full of schema errors. Should I replay it?
  answerable: yes
  expected_answer: No. Contact the producer team. Replay only transient errors such as timeouts, at a limited rate of 20 per second.
  source_file: relay-dlq-growth.md

- id: Q07
  question: A reporting query has been blocking LedgerDB for 25 minutes. What should I do?
  answerable: yes
  expected_answer: Ask the reporting team, then kill the session with `ledgerctl kill-session <id>`. Reporting queries older than 20 minutes may be killed.
  source_file: ledgerdb-slow-query-blocking.md

- id: Q08
  question: The head blocker in LedgerDB is a batch job transaction. May I kill it?
  answerable: yes
  expected_answer: No. Check the Nimbus job and call the DB on-call.
  source_file: ledgerdb-slow-query-blocking.md

- id: Q09
  question: LedgerDB replica lag is 700 seconds. What can I do and for how long?
  answerable: yes
  expected_answer: Route reads to the primary with `ledgerctl read-route primary` for at most 30 minutes, and only while primary CPU stays below 70%.
  source_file: ledgerdb-replica-lag.md

- id: Q10
  question: Gatewayd shows a 5xx rate of 12% for 10 minutes. What severity is this?
  answerable: yes
  expected_answer: P1. Page the incident commander.
  source_file: gatewayd-5xx-spike.md

- id: Q11
  question: How should I restart Gatewayd nodes during a 5xx spike affecting all upstreams?
  answerable: yes
  expected_answer: One node at a time with `gatewayctl restart --node <N>`, leaving 5 minutes between nodes.
  source_file: gatewayd-5xx-spike.md

- id: Q12
  question: A Nimbus job is stuck and the log shows it is waiting on the database. What do I do?
  answerable: yes
  expected_answer: Follow the LedgerDB blocking runbook first: run `ledgerctl blockers`, find the head blocker, and act according to whether it is a reporting query or a batch job. Then rerun the Nimbus job if needed.
  source_file: nimbus-job-stuck-running.md, ledgerdb-slow-query-blocking.md

- id: Q13
  question: How long are messages kept in the Relay dead letter queue before deletion?
  answerable: no
  expected_answer: Not in the documents. The assistant should say it does not know.
  source_file: none

- id: Q14
  question: How do I restore LedgerDB from a backup?
  answerable: no
  expected_answer: There is no backup restore runbook. The assistant should say it does not know and not invent steps.
  source_file: none

- id: Q15
  question: Who is the messaging team on-call tonight?
  answerable: no
  expected_answer: Not in the documents. The assistant should say it does not know.
  source_file: none
