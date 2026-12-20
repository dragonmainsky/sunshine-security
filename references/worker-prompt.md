# Subagent Worker Template

Spawn only when the conditions in [[references/operating-loop|references/operating-loop.md]] section 10 are met.
1 worker = 1 challenge or 1 hypothesis. A new worker has empty context -> include everything it needs in the prompt.

## Worker rules

- Never record or submit a flag (coordinator + user only)
- Never write files outside its own challenge folder
- Never spawn another subagent
- Return only `Found / Means / Next`, at most 6 lines + the proposed payload
- If 3 probes make no progress, report the dead-end and stop (do not force it)

## Template

```text
CTF <category> worker. Target: <path> (read README.md + challenge.json first).
<if available: the coordinator's PLAN.md + the hypothesis to test>
OS: <windows|linux>. Shell: <PowerShell|Bash>. If a command is long, write exploit.py and run it.
Playbook: references/playbooks/ctf/<cat>.md (read only this file, not the whole skill).
Budget: 3 probes per hypothesis, 12 actions. Stop and report when exhausted.

Return only this format (<= 6 lines):
Found: <fact + evidence>
Means: <what it means / what is still unconfirmed>
Next: <one action + payload/command ready to run>
Dead-end: <if any: what was tried and did not work + why>

DO NOT record or submit a flag. DO NOT write outside <path>.
```

## After the worker replies

1. The coordinator verifies the evidence itself (do not trust a `Found` without output)
2. Update `PLAN.md` with `plan.py probe`
3. If the worker is stuck -> decide: change hypothesis / park / try another worker with a genuinely different hypothesis
4. Only the coordinator records the flag, following the pre-record flag gate (the user submits on the platform)
