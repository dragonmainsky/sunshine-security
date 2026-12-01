# English-First Translation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Translate every shipped part of `sunshine-security` to English while keeping behavior, commands, and safety rules unchanged.

**Architecture:** Treat this as a content migration in dependency order: policy and metadata, core runtime docs, reference library, playbooks, scripts and their tests, tools, then verification and reinstall. Historical audit and design records stay untouched.

**Tech Stack:** Markdown, Python 3.10+, unittest, PowerShell/Bash installers.

**Spec:** `docs/superpowers/specs/2026-12-01-english-first-design.md`

## Global Constraints

- English is the canonical language of every shipped file.
- No hardcoded Thai in `SKILL.md`, `README.md`, `references/**`, `scripts/**`, `tools/**`, `tests/**`, or installers.
- Keep file names, CLI commands, flags, paths, version `1.0`, and behavior unchanged.
- Thai output is allowed only when the user explicitly asks for it; it is not a code path.
- Do not translate `.superpowers/**` or `docs/superpowers/**` history.
- Preserve all safety rules: no auto-solve, no unattended submission, no secrets in output.

## Review Focus

- A menu or CLI output that still contains Thai, or an English translation that changes a command or flag.
- Tests that still assert Thai strings after the output changes.
- Markdown links or code fences broken by rewriting.
- Tools scripts whose comments/output are translated but whose exploit logic changes.
- The English-first policy being contradicted by README or lesson-schema wording.

---

### Task 1: Translate the core identity and activation docs

**Files:**
- Modify: `SKILL.md`
- Modify: `README.md`
- Test: `tests/test_docs.py`

**Interfaces:**
- Consumes: existing menu names, activation lines, CTFd opt-in wording.
- Produces: English `SKILL.md` and `README.md`; `metadata.language: en`; English menu labels used by later tests.

- [ ] **Step 1: Rewrite `SKILL.md` in English**

Keep the existing section order and activation block. Translate the pre-flight,
rules, mode descriptions, menu, library rules, file map, playbook index, tools,
and final checklist. Change frontmatter `metadata.language` from `th` to `en`.
Keep these exact command names and paths unchanged:
`ctf.py`, `plan.py`, `start`, `board`, `next`, `flag`, `status`, `writeup`,
`learn`, `doctor`, `library`, `ctfd`, `references/**`, `scripts/**`, `tools/`.

Add this policy sentence in the activation/rules area:

```text
Reply in English by default. If the user explicitly asks for Thai, answer or
write the writeup in Thai, but keep all commands and file paths unchanged.
```

Use this menu:

```text
1) CTF: next challenge
2) CTF: queue / start challenge
3) Security Library: choose domain
4) Search playbooks + reference
5) Record flag / writeup
6) Record lesson
7) System check
```

- [ ] **Step 2: Rewrite `README.md` in English**

Translate the overview, features, install, quickstart, CTFd, library, lessons,
and troubleshooting sections. Keep all commands, URLs, paths, and flags exactly.
Replace Thai-writeup-only wording with English-first wording and the Thai-on-request
policy. Keep the CTFd warning that submission requires confirmation and `--yes`.

- [ ] **Step 3: Update `tests/test_docs.py` assertions**

Replace Thai menu and wording assertions with the English equivalents:

```python
for item in ("1) CTF: next challenge",
             "2) CTF: queue / start challenge",
             "3) Security Library: choose domain",
             "4) Search playbooks + reference",
             "5) Record flag / writeup",
             "6) Record lesson",
             "7) System check"):
    self.assertIn(item, self.text)
```

Change `test_natural_language_trigger` to assert `solve this CTF` and
`security task`. Change `test_ctfd_is_opt_in` to assert `confirm` or
`confirmation` in `README.md`. Change `test_readme_has_install_and_menu` to
assert `1) CTF: next challenge`. Leave
`test_operating_loop_documents_lesson_capture` unchanged until Task 2.

- [ ] **Step 4: Run the docs tests**

Run: `python -m unittest tests.test_docs -v`
Expected: PASS. The operating-loop assertion still matches its untranslated file
and moves to Task 2.

- [ ] **Step 5: Commit**

```bash
git add SKILL.md README.md tests/test_docs.py
git commit -m "docs: make core skill docs english-first"
```

### Task 2: Translate the reference library

**Files:**
- Modify: `references/operating-loop.md`
- Modify: `references/writeup-template.md`
- Modify: `references/worker-prompt.md`
- Modify: `references/TOOLS.md`
- Modify: `references/os-matrix.md`
- Modify: `references/lessons/README.md`
- Modify: `references/lessons/2026-cspp.md`
- Modify: `references/lessons/2026-stdio-quals.md`
- Modify: `references/lessons/2026-tctt.md`
- Test: `tests/test_docs.py`

**Interfaces:**
- Consumes: menu and policy wording from Task 1.
- Produces: English operating loop, writeup template, worker prompt, tool index,
  OS matrix, and lesson schema/examples.

- [ ] **Step 1: Translate `references/operating-loop.md`**

Translate every heading, rule, example, and note. Keep budget notation
`[H2/3 P3/3 A11/20 | noinfo 0]`, the `ctf.py`/`plan.py` commands, and the
8-line update limit. Include the exact phrase `ask before saving` in the lesson
rule so the docs test can assert it.

- [ ] **Step 2: Translate `references/writeup-template.md`**

Keep the headings `#### TL;DR`, `#### Recon`, `#### Vulnerability`,
`#### Exploitation`, and `#### Getting the Flag` unchanged. Translate the
guidance around them. Add one line: if the user asks for Thai, translate the
prose but keep code, commands, and paths unchanged.

- [ ] **Step 3: Translate `references/worker-prompt.md`, `TOOLS.md`, and `os-matrix.md`**

Translate prose and descriptions only. Keep tool names, package names, commands,
OS labels, and URLs unchanged.

- [ ] **Step 4: Translate the lesson schema and examples**

Translate `references/lessons/README.md` and the three lesson files. Keep the
Trigger -> Action -> Evidence structure, event names, and technical terms.
State that lessons are written in English by default; Thai is allowed only when
the user explicitly asks for it.

- [ ] **Step 5: Update the operating-loop assertion**

Change `test_operating_loop_documents_lesson_capture` to assert
`ask before saving` and `ctf.py learn`.

- [ ] **Step 6: Run docs and lesson tests**

Run: `python -m unittest tests.test_docs tests.test_learn -v`
Expected: PASS. `test_docs.py` must find `ask before saving`, and `test_learn`
still matches the untranslated CLI output until Task 4.

- [ ] **Step 7: Commit**

```bash
git add references tests/test_docs.py
git commit -m "docs: translate reference library to english"
```

### Task 3: Translate the CTF playbooks

**Files:**
- Modify: `references/playbooks/ctf/web.md`
- Modify: `references/playbooks/ctf/reverse.md`
- Modify: `references/playbooks/ctf/crypto.md`
- Modify: `references/playbooks/ctf/forensics.md`
- Modify: `references/playbooks/ctf/pwn.md`
- Modify: `references/playbooks/ctf/misc.md`
- Modify: `references/playbooks/ctf/mobile.md`

**Interfaces:**
- Consumes: English terminology and menu labels from Tasks 1-2.
- Produces: English playbooks with unchanged commands, payloads, and tool names.

- [ ] **Step 1: Translate each playbook heading and prose**

Translate headings, hints, decision tables, and descriptions. Preserve code
blocks, payloads, URLs, flags, file paths, tool names, and command syntax exactly.
Do not add or remove techniques.

- [ ] **Step 2: Check playbook links and fences**

Run: `python scripts/skill_lint.py --strict`
Expected: PASS. If lint reports a missing path, fix the English link text rather
than renaming the target.

- [ ] **Step 3: Commit**

```bash
git add references/playbooks/ctf
git commit -m "docs: translate ctf playbooks to english"
```

### Task 4: Translate scripts and their tests

**Files:**
- Modify: `scripts/ctf.py`
- Modify: `scripts/plan.py`
- Modify: `scripts/skill_lint.py`
- Modify: `tests/test_ctf_core.py`
- Modify: `tests/test_ctf_actions.py`
- Modify: `tests/test_learn.py`
- Modify: `tests/test_library_cli.py`

**Interfaces:**
- Consumes: English menu and error wording from Tasks 1-3.
- Produces: English CLI output and tests; unchanged command names, flags, exit
  codes, file formats, and JSON keys.

- [ ] **Step 1: Translate `scripts/ctf.py` user-facing strings**

Translate `MENU_ITEMS`, start/status/flag/learn/doctor messages, and help text
that is still Thai. Keep argparse names and flags unchanged. The menu must match
the English list in Task 1 exactly.

- [ ] **Step 2: Translate `scripts/plan.py` templates and messages**

Translate PLAN.md section headings, budget messages, next-action hints, and
argparse help. Keep keys such as `flag_format`, `goal`, `status`, `hyps`,
`probes`, `noinfo`, and `submits` unchanged.

- [ ] **Step 3: Translate `scripts/skill_lint.py` errors and warnings**

Translate every `err()` and `warn()` message. Keep path names, counts, and exit
behavior unchanged. Preserve the flag-literal masking behavior.

- [ ] **Step 4: Update test assertions**

Replace:
- `CTF: ทำข้อถัดไป` with `CTF: next challenge`
- `Security Library: เลือกหมวด` with `Security Library: choose domain`
- `ค้นหา playbook + reference` with `Search playbooks + reference`
- `ห้ามบันทึก flag` with the new English rejection message
  (use `Do not record a flag` and make `ctf.py` emit that phrase)
- `รูปแบบ` with `format`

Update `test_learn.py`, `test_ctf_core.py`, `test_ctf_actions.py`, and
`test_library_cli.py` accordingly.

- [ ] **Step 5: Run the affected tests**

Run: `python -m unittest tests.test_ctf_core tests.test_ctf_actions tests.test_learn tests.test_library_cli -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add scripts tests
git commit -m "feat: translate cli output and tests to english"
```

### Task 5: Translate tools and add the language guard

**Files:**
- Modify: `tools/README.md`
- Modify: `tools/.gitignore`
- Modify: `tools/activemq_cve_2016_3088.py`
- Modify: `tools/drupal_admin_rce.py`
- Modify: `tools/php_cgi_cve_2012_1823.py`
- Modify: `tools/proftpd_modcopy_cve_2015_3306.py`
- Modify: `tools/wordpress_admin_rce.py`
- Modify: `tools/sambacry_cve_2017_7494.py`
- Create: `tests/test_language.py`

**Interfaces:**
- Consumes: English policy and translated runtime docs.
- Produces: English tool docs/comments and a regression test that rejects Thai
  characters in shipped files.

- [ ] **Step 1: Translate tool prose and messages**

Translate comments, docstrings, help strings, and status output in `tools/**`.
Do not change requests, payloads, CVE logic, argument names, defaults, or control
flow.

- [ ] **Step 2: Add the language regression test**

Create `tests/test_language.py`:

```python
import re
import unittest
from pathlib import Path

from tests.helpers import ROOT

THAI = re.compile(r"[\u0E00-\u0E7F]")
SKIP_PARTS = {".git", ".superpowers", "__pycache__", "docs"}


class LanguageTests(unittest.TestCase):
    def test_shipped_files_have_no_thai(self):
        offenders = []
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            if any(part in SKIP_PARTS for part in path.parts):
                continue
            if path.suffix not in {".md", ".py", ".ps1", ".sh", ".json", ".txt"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if THAI.search(text):
                offenders.append(path.relative_to(ROOT).as_posix())
        self.assertEqual(offenders, [], "Thai text remains in: %s" % offenders)
```

- [ ] **Step 3: Run the guard and syntax checks**

Run: `python -m unittest tests.test_language -v`
Expected: PASS.

Run: `python -m py_compile tools/*.py scripts/*.py`
Expected: exit 0.

- [ ] **Step 4: Commit**

```bash
git add tools tests/test_language.py
git commit -m "chore: translate tools and guard english-only shipped files"
```

### Task 6: Verify and reinstall

**Files:**
- No product file changes expected.

**Interfaces:**
- Consumes: all translated files.
- Produces: a verified working install in three agent directories.

- [ ] **Step 1: Run lint and the full suite**

Run: `python scripts/skill_lint.py --strict`
Expected: PASS, 0 errors, 0 warnings.

Run: `python -m unittest discover -s tests -p "test_*.py" -v`
Expected: all tests pass.

- [ ] **Step 2: Run installer tests**

Run: `powershell -ExecutionPolicy Bypass -File tests/test_install.ps1`
Expected: PASS install.ps1.

Run: `bash tests/test_install.sh`
Expected: PASS install.sh.

- [ ] **Step 3: Reinstall all three agents**

Run:

```powershell
.\install.ps1 -Source . -Yes -NoRequests
.\install.ps1 -Source . -Dest "$HOME\.codex\skills" -Yes -NoRequests
```

Expected: doctor reports `15 ok, 0 warn, 0 fail` for OpenCode, Claude, and Codex.

- [ ] **Step 4: Verify the installed copy is English**

Run:

```powershell
python "$HOME\.config\opencode\skills\sunshine-security\scripts\ctf.py" menu
```

Expected: English menu with `CTF: next challenge` and `Security Library: choose domain`.

- [ ] **Step 5: Commit any remaining changes**

```bash
git status --short
git add -A
git commit -m "test: verify english-first install"
```

If there are no changes, skip the commit.
