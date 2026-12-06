# Runbook: Nimbus agent down on a job host

- System: Nimbus (fictional batch scheduler)
- Last updated: 2026-11-08
- Severity guide: P2 if more than 10 jobs are queued on the host, otherwise P3

## Symptoms
- Alert NimbusAgentDown fires when the agent has been unreachable for 5 minutes.
- Jobs assigned to that host stay QUEUED.

## Likely causes
- Agent process crashed.
- Host is down or unreachable.

## Steps
1. Run `nimbusctl probe-agent <host>`.
2. Check that the host answers ping and SSH.
3. Restart the agent with `systemctl restart nimbus-agent`.
4. If the restart fails twice, move queued jobs to the standby host with `nimbusctl reassign --from <host> --to <standby>`. Only jobs tagged portable can be moved.

## Rollback
- Reassign jobs back only after the agent is healthy and none of those jobs is running.

## Escalation
- Call the infrastructure team if the host is unreachable.
