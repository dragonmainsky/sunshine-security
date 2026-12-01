# English-First Sunshine Security Design

## Intent

Make `sunshine-security` usable by any AI that reads English better than Thai.
English becomes the canonical language of every shipped instruction, script,
tool, test, and reference. Thai remains available only as optional conversational
output when the user explicitly asks for it.

## Goals

- Remove hardcoded Thai from all shipped files.
- Keep every CLI command, flag, path, file name, and behavior unchanged.
- Keep the skill's CTF + Security Library scope and safety rules unchanged.
- Update tests so they assert the English output.
- Reinstall the translated skill to OpenCode, Claude, and Codex and verify it.

## Non-goals

- No feature redesign, no new locale framework, no version bump.
- No translation of historical audit records under `.superpowers/`.
- No translation of old design/plan records under `docs/superpowers/`.
- No auto-solving, platform login, or unattended flag submission.

## Language policy

- Shipped content is English-only.
- Default replies, plans, writeups, lessons, menus, and errors are English.
- If the user explicitly asks for Thai, the agent may answer or write the
  writeup in Thai. This is model behavior, not a hardcoded locale path.
- Thai is never required to understand or operate the skill.

## Scope

Shipped files:

- `SKILL.md`, `README.md`
- `references/**`
- `scripts/**`
- `tools/**`
- `tests/**`
- `install.ps1`, `install.sh` if any Thai strings are found

Excluded:

- `.superpowers/**` (execution ledger)
- `docs/superpowers/**` (historical design and plan records)

## Verification

- `python scripts/skill_lint.py --strict`
- `python -m unittest discover -s tests -p "test_*.py" -v`
- `powershell -ExecutionPolicy Bypass -File tests/test_install.ps1`
- `bash tests/test_install.sh`
- Install to all three agents and run `ctf.py doctor`
- New regression test proves shipped files contain no Thai characters
