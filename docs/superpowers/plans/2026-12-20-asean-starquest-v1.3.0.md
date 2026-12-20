# Plan: ASEAN StarQuest upgrade (v1.3.0)

Source: approved conversation plan, 2026-12-20. Scope: Option C (hybrid), networking as a new 8th playbook.

## Global constraints

- Skill rules stay: in-scope only, rate-limit-safe, no auto-solve/auto-submit, never store flags/credentials/secrets, redact real IPs/hosts.
- Line limits (strict lint): SKILL.md <= 175 (warn > 157), playbooks <= 85 (warn > 76), references <= 260.
- Versions must match: SKILL.md frontmatter, scripts/ctf.py VERSION, rust/sunshine-tool/Cargo.toml, README badge.
- Helpers are zero-dependency Python (stdlib only), cross-platform, no network, no execution.
- TDD: every helper/template has a test that failed first.

## Tasks

1. **artifact_scan.py** - ZIP/APK/archive scanner for flag-shaped strings in utf-8, utf-16-le, utf-16-be, base64, zip comment; `--pattern`, `--json`, directory recursion, size limits.
   Test: tests/test_artifact_scan.py (RED first).
2. **stego_carve.py** - appended-data tool: `scan` (PNG IEND / JPEG EOI trailer, magic, size), `carve`, `repair` (zeroed PK header), `list` (size/name filters), `extract` (content regex, traversal-safe).
   Test: tests/test_stego_carve.py (RED first).
3. **templates/python-solver/** - stdlib solver skeleton: argparse, `--dry-run`, `--timeout`, `--delay`, logging, manual-submit only, never stores flags.
   Test: tests/test_python_template.py (RED first).
4. **network.md playbook** - aggregate-first triage, TLS keylog, DNS covert channels, HTTP/2 + gRPC, UDP custom protocols, timing channels. Wire into SKILL.md index, PLAYBOOK_CATS, tests.
5. **ASEAN case study** - references/lessons/2026-asean-starquest.md, sanitized, category-organized, techniques + dead ends.
6. **decoy-protocol.md** - literal hints, fingerprint first, corroborate twice, split flags, exact casing, submit immediately, prove broken challenges. Pointer from weird-case.md.
7. **Playbook sections + docs** - web/forensics/crypto/reverse/mobile/misc section additions, TOOLS.md, README.md.
8. **Version + lint wiring** - bump 1.3.0 everywhere, skill_lint check_scripts, test_docs playbook list, test_learn network category.
9. **Verify** - pytest, skill_lint --strict, cargo test/clippy/fmt, installer tests.
10. **Release** - commit, tag v1.3.0, push, GitHub release, sync local install, re-apply Thai/Obsidian extension, doctor.
