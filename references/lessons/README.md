# Lessons — schema and storage rules

A lesson is a reusable heuristic, not a story. New lessons are written to the
auto-lesson file and appended as compact lines under `## Auto Lessons` in the
matching category playbook — never edit [[SKILL|SKILL.md]] to add a lesson.

## Lesson libraries

| Location | When to use |
|---|---|
| `references/lessons/` | Examples shipped with the skill (read-only) |
| `references/lessons/auto/YYYY-MM.md` | Full auto-learned lesson history — validated and saved by `ctf.py learn` |
| `references/playbooks/ctf/<cat>.md` `## Auto Lessons` | Compact active lessons (newest 8; auto-appended by `ctf.py learn`) |
| `./ctf-notes/lessons.md` | Shareable project notes (`--project`) |

Record through the single entry point — automatically after a solve/park (no approval
needed). Non-project `learn` validates first, saves into `references/lessons/auto/`,
and appends the same sanitized line to the matching playbook (`--cat <category>` or
inferred from `--source`); `--project` stays local. `--ship` is kept as a deprecated
compatibility alias.

```bash
python ${SKILL_DIR}/scripts/ctf.py learn --text "Trigger -> Action" --source "web challenge" --cat web
python ${SKILL_DIR}/scripts/ctf.py learn --text "..." --project
python ${SKILL_DIR}/scripts/ctf.py learn --list [--search TEXT]
```

Lessons are written in English by default. Thai is allowed only when the user explicitly asks for it.

## Rules

1. 1 entry = 1 line: auto lesson `- YYYY-MM-DD | Trigger -> Action (evidence: web challenge)`; playbook `## Auto Lessons` entry `- Trigger -> Action` (no date/evidence)
2. Must have an **observable trigger** (what you see that makes you use it), not "watch out for X"
3. Never include a real flag, credentials (password/token/secret), private key/cloud key, email address, non-loopback IP, URL/hostname, event/challenge name, user folder path, or PII — `ctf.py learn` validates and rejects these before any write; non-project `learn` requires a generic lowercase `--source` (e.g. `web challenge`) plus `--cat` or an inferable category, and `skill_lint.py` privacy-scans the repo
4. A duplicate technique -> **merge into the existing entry**, do not add a new line (the recorder dedupes across auto lessons and playbook `## Auto Lessons`)
5. Playbooks reference this file at the file level + a one-line digest and carry their own compact `## Auto Lessons` section; keep newest 8 auto lines per playbook and full details in auto lessons

## Adding a new shipped example

Auto-learned lessons live in `references/lessons/auto/YYYY-MM.md` and in the matching playbook's `## Auto Lessons` section (both saved by `ctf.py learn`).
For manual examples, create `references/lessons/YYYY-event.md` and add one line to the related playbook:

```markdown
- `references/lessons/2027-xxx.md` (short note on what it contains)
```

Never edit [[SKILL|SKILL.md]] to add a lesson.
