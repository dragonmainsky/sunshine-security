# Lessons — schema and storage rules

A lesson is a reusable heuristic, not a story. New lessons live in the library only — never stuff them back into `SKILL.md` or a playbook automatically.

## Three-level library

| Location | When to use |
|---|---|
| `references/lessons/` | Examples shipped with the skill (read-only) |
| `~/.sunshine-security/lessons/YYYY-MM.md` | Private library (default; survives updates) |
| `./ctf-notes/lessons.md` | Shareable project notes (`--project`) |

Record through the single entry point (ask the user before saving every time):

```bash
python ${SKILL_DIR}/scripts/ctf.py learn --text "Trigger -> Action" --source "event/challenge"
python ${SKILL_DIR}/scripts/ctf.py learn --text "..." --project
python ${SKILL_DIR}/scripts/ctf.py learn --list [--search TEXT]
```

Lessons are written in English by default. Thai is allowed only when the user explicitly asks for it.

## Rules

1. 1 entry = 1 line: `- YYYY-MM-DD | Trigger -> Action (evidence: event/challenge)`
2. Must have an **observable trigger** (what you see that makes you use it), not "watch out for X"
3. Never include a real flag, credentials (password/token/secret), private key/cloud key, email address, non-loopback IP, or PII — `ctf.py learn` checks and rejects these
4. A duplicate technique -> **merge into the existing entry**, do not add a new line (the recorder dedupes)
5. Playbooks reference this file only at the file level + a one-line digest; read the details only after you run out of ideas

## Adding a new shipped example

Create `references/lessons/YYYY-event.md` and add one line to the related playbook:

```markdown
- `references/lessons/2027-xxx.md` (short note on what it contains)
```

Never edit `SKILL.md` to add a lesson.
