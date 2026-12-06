# Evaluation questions

Fields: id, question, answerable, expected_answer, source_file.
Target is 30 questions, 5 unanswerable. Now complete: 30 questions, 5 unanswerable (Q13, Q14, Q15, Q29, Q30).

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

- id: Q16
  question: When does the NimbusAgentDown alert fire?
  answerable: yes
  expected_answer: When the agent has been unreachable for 5 minutes.
  source_file: nimbus-agent-down.md

- id: Q17
  question: A Nimbus agent restart failed twice. What do I do with the queued jobs?
  answerable: yes
  expected_answer: Reassign them to the standby host with `nimbusctl reassign --from <host> --to <standby>`. Only jobs tagged portable can be moved.
  source_file: nimbus-agent-down.md

- id: Q18
  question: One of the three Relay brokers is down. What severity is this and what should I do?
  answerable: yes
  expected_answer: P2, the cluster is degraded. Restart the broker, wait for it to resync (up to 20 minutes), and do not restart another broker until it is in sync.
  source_file: relay-broker-node-down.md

- id: Q19
  question: Two Relay brokers are down. What do I do?
  answerable: yes
  expected_answer: Declare P1 and stop producers with `relayctl pause-producers`. Page the incident commander.
  source_file: relay-broker-node-down.md

- id: Q20
  question: Applications report "too many connections" from LedgerDB. What is the first fix?
  answerable: yes
  expected_answer: Find the biggest application with `ledgerctl sessions --top 10 --by app` and close idle sessions older than 30 minutes with `ledgerctl kill-idle --older-than 30m`. Do not raise the pool maximum of 200 without DB on-call approval.
  source_file: ledgerdb-connection-pool-exhausted.md

- id: Q21
  question: Gatewayd p95 latency is above 2 seconds and node CPU is at 85%. How many nodes can I run?
  answerable: yes
  expected_answer: Scale with `gatewayctl scale --nodes 6`. The default is 4 and the maximum is 6.
  source_file: gatewayd-high-latency.md

- id: Q22
  question: How do I throttle one client that is sending too much traffic through Gatewayd?
  answerable: yes
  expected_answer: Find it with `gatewayctl top-clients`, then run `gatewayctl ratelimit set <client> 100/s`. Remove it later with `gatewayctl ratelimit clear <client>`.
  source_file: gatewayd-high-latency.md

- id: Q23
  question: How often do Courier partner keys rotate, and when is the alert?
  answerable: yes
  expected_answer: Every 180 days. The KeyExpiring alert fires 30 days before expiry.
  source_file: courier-key-rotation.md

- id: Q24
  question: When can a Courier key be cut over, and how long is the old key kept?
  answerable: yes
  expected_answer: In the non-batch window of 10:00 to 16:00. Keep the old key for 24 hours, then remove it.
  source_file: courier-key-rotation.md

- id: Q25
  question: At what point do I declare P1 when the nightly batch cutoff is at risk?
  answerable: yes
  expected_answer: At 30 minutes before the 06:00 cutoff, if the forecast still finishes after 06:00. A P2 bridge opens at 60 minutes before cutoff.
  source_file: batch-cutoff-at-risk.md

- id: Q26
  question: May I defer a Nimbus job tagged regulatory to save the batch cutoff?
  answerable: yes
  expected_answer: No. Only jobs tagged non-critical may be deferred.
  source_file: batch-cutoff-at-risk.md

- id: Q27
  question: What caused the Relay lag incident on 2026-10-03 and how long did it last?
  answerable: yes
  expected_answer: 47 minutes. A producer sent one malformed message and a partition stopped retrying it. Producers did not validate against a schema.
  source_file: 2026-10-03-relay-lag-poison-message.md

- id: Q28
  question: Why did the nightly batch miss the cutoff on 2026-11-05?
  answerable: yes
  expected_answer: The partner key expired and there was no KeyExpiring alert. The file arrived 2 hours late and the batch finished at 06:40.
  source_file: 2026-11-05-courier-partner-key-expired.md

- id: Q29
  question: How quickly must the PKI team respond to a certificate renewal ticket?
  answerable: no
  expected_answer: Not in the documents. The assistant should say it does not know.
  source_file: none

- id: Q30
  question: How many Gatewayd nodes run in the disaster recovery region?
  answerable: no
  expected_answer: Not in the documents. The assistant should say it does not know.
  source_file: none
