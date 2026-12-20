# Writeup Template (Mode 2)

Trigger: the flag is found (confirmed/recorded by the user) or the user asks for a writeup.
English by default; technical terms may stay as-is; explain the "why" at every step.
If the user explicitly asks for Thai, translate the prose but keep code, commands, and paths unchanged.

**Sources:** write from `PLAN.md` (hypotheses + probe log), `exploit.py`, and real output — not from memory.
If PLAN.md is complete, the writeup can be written without re-solving the challenge.

## Required structure

```markdown
# [Challenge name] - [Category: Web/Reverse/Crypto/Forensics/Pwn/Misc/Mobile]

**Category:** ...
**Points:** ...
**Event/Platform:** ...
**Author:** ...

#### TL;DR
1-2 sentences: what the vulnerability/weakness was + how it was exploited, for readers in a hurry.

#### Challenge Description
> What did the challenge provide? Files / URL / netcat / hints / what was the goal?

#### Recon
What was seen during the first survey, before the vulnerability was known: files received, web pages, source, unusual responses
- Command + raw output + why this point was suspicious
- `[screenshot: describe the image]`

#### Vulnerability
root cause, not just the vulnerability name + a reproduction snippet if useful

#### Exploitation
1. Test ... because ... expected to find ...
```bash
<command>
```
2. Send payload ... because ... discard ...
```http
<request>
```

#### Getting the Flag
Final command + flag value (may be blurred if the event is still running)

#### Lessons Learned / Fix
- How this vulnerability could occur in a real system
- What production should fix (prepared statements, least privilege, disable errors, WAF as an extra layer)
- 1-3 takeaways for the next event

#### Tools Used

#### References
```

## Writing rules

- Every code block specifies its language and is genuinely rerunnable
- Do not skip steps: someone who has never solved it must be able to follow from the first observation to the flag
- Short sentences, use numbered steps
- Include `why` whenever choosing a path, not just `what`
- Category specifics: Web = HTTP req/res + modified param/cookie + class; Pwn = checksec + offset + full pwntools; Crypto = mathematical weakness + tools; Reverse = static vs dynamic + how the input is derived; Forensics = file type + tool chain; Mobile = APK triage + hook

## Pre-publish checklist

- [ ] If the event is still running, do not publish the real flag (check CTFtime rules)
- [ ] No credentials / real IPs / PII in logs or screenshots
- [ ] Do not attach challenge files if the platform forbids redistribution
- [ ] Credit the tools / writeups that helped

## After writing (mandatory)

Extract new lessons (if any) following the schema in [[references/lessons/README|references/lessons/README.md]], then save them automatically (no approval needed):

```bash
python ${SKILL_DIR}/scripts/ctf.py learn --text "Trigger -> Action" --source "web challenge"
```

- Saved directly to `references/lessons/auto/YYYY-MM.md` after validation; `--project` writes `./ctf-notes/lessons.md` only
- Use a generic source; never include a real flag / credentials / URL / hostname / real IP / PII — sensitive entries are rejected before writing
- `--ship` is a deprecated alias; playbooks are never overwritten automatically
