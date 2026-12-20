import re
import shlex
import shutil
import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT, run


class DocsTests(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "SKILL.md").read_text(encoding="utf-8")

    def test_new_identity_and_version(self):
        self.assertRegex(self.text, r'(?m)^name:\s*"?sunshine-security"?\s*$')
        skill_ver = re.search(r'version:\s*"([\d.]+)"', self.text).group(1)
        ctf_py = (ROOT / "scripts" / "ctf.py").read_text(encoding="utf-8")
        code_ver = re.search(r'^VERSION = "([\d.]+)"', ctf_py, re.M).group(1)
        self.assertEqual(skill_ver, code_ver,
                         "SKILL.md and ctf.py versions drifted")

    def test_no_removed_features(self):
        for word in ("fetch_ctf", "submit_flag", "TRAINING.md"):
            self.assertNotIn(word, self.text)

    def test_menu_has_ctf_and_security_modes(self):
        for item in ("1) CTF: next challenge",
                     "2) CTF: queue / start challenge",
                     "3) Security Library: choose domain",
                     "4) Search playbooks + reference",
                     "5) Record flag / writeup", "6) Record lesson",
                     "7) System check"):
            self.assertIn(item, self.text)

    def test_activation_lines_are_exact(self):
        for line in ("Sunshine_AI_SKILL -> Activate",
                     "Mode : CTF",
                     "Attention. Systems check complete. All challenge queues "
                     "are now online. CTF testing protocol is active. Please "
                     "stand by for your first instruction."):
            self.assertIn(line, self.text)

    def test_playbook_index_is_complete(self):
        for name in ("web", "reverse", "crypto", "forensics", "network",
                     "pwn", "misc", "mobile"):
            self.assertIn("references/playbooks/ctf/%s.md" % name, self.text)

    def test_ctf_playbooks_live_under_ctf(self):
        for name in ("web", "reverse", "crypto", "forensics", "network",
                     "pwn", "misc", "mobile"):
            self.assertTrue(
                (ROOT / "references" / "playbooks" / "ctf" / (name + ".md")).exists())

    def test_case_study_and_decoy_protocol_are_linked(self):
        for rel in ("references/decoy-protocol.md",
                    "references/lessons/2026-asean-starquest.md"):
            self.assertTrue((ROOT / rel).exists(), rel)
            self.assertIn(rel, self.text, rel)

    def test_domain_index_has_fourteen_domains(self):
        text = (ROOT / "references" / "domains" / "INDEX.md").read_text(
            encoding="utf-8")
        for name in ("Web & API", "Network & Infrastructure",
                     "Active Directory & Identity", "Cloud & Containers",
                     "Endpoint & Malware Analysis", "DFIR & Threat Hunting",
                     "Red Team & Adversary Simulation", "Bug Bounty",
                     "AppSec & DevSecOps", "AI/LLM Security", "OT/ICS & IoT",
                     "GRC Risk & Compliance", "Cryptography & PKI",
                     "Mobile Security"):
            self.assertIn(name, text)

    def test_security_mode_has_landing_pages(self):
        self.assertTrue(
            (ROOT / "references" / "playbooks" / "security" / "README.md").exists())
        self.assertTrue((ROOT / "references" / "weird-case.md").exists())

    def test_security_readme_links_resolve(self):
        readme = ROOT / "references" / "playbooks" / "security" / "README.md"
        text = readme.read_text(encoding="utf-8")
        links = re.findall(r"\[\[([^\]|\n]+)(?:\|[^\]\n]*)?\]\]", text)
        self.assertTrue(links)
        for link in links:
            target = ROOT / link
            if not target.exists() and not target.suffix:
                target = target.with_suffix(".md")
            self.assertTrue(target.exists(), link)

    def test_natural_language_trigger(self):
        self.assertIn("solve this CTF", self.text)
        self.assertIn("security task", self.text)

    def test_line_limit(self):
        self.assertLessEqual(len(self.text.splitlines()), 170)

    def test_no_removed_features_in_references(self):
        for path in (ROOT / "references").rglob("*.md"):
            text = path.read_text(encoding="utf-8")
            for word in ("fetch_ctf", "submit_flag", "TRAINING.md"):
                self.assertNotIn(word, text, str(path))

    def test_ctfd_is_opt_in(self):
        self.assertIn("ctfd", self.text.lower())
        self.assertIn("token", self.text.lower())
        readme = (ROOT / "README.md").read_text(encoding="utf-8").lower()
        self.assertIn("ctfd", readme)
        self.assertIn("confirm", readme)
        self.assertNotIn("no automatic login / fetch / submit", readme)

    def test_operating_loop_documents_lesson_capture(self):
        text = (ROOT / "references" / "operating-loop.md").read_text(
            encoding="utf-8")
        self.assertIn("ctf.py learn", text)
        self.assertIn("automatically", text)
        self.assertIn("references/lessons/auto/", text)

    def test_operating_loop_line_limit(self):
        text = (ROOT / "references" / "operating-loop.md").read_text(
            encoding="utf-8")
        self.assertLessEqual(len(text.splitlines()), 260)

    def test_skill_lint_passes(self):
        r = run(ROOT / "scripts" / "skill_lint.py", "--strict")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_skill_lint_passes_without_runtime_tools(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            dst = Path(tmpdir) / "skill"
            shutil.copytree(
                ROOT, dst,
                ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__", "target"))
            for name in ("strings.py", "factordb.py", "jwt_tool.py",
                         "stegsolve.jar", "rockyou-10k.txt"):
                p = dst / "tools" / name
                if p.exists():
                    p.unlink()
            r = run(dst / "scripts" / "skill_lint.py", "--strict")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_readme_has_install_and_menu(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("install.ps1", text)
        self.assertIn("install.sh", text)
        self.assertIn("1) CTF: next challenge", text)

    def test_gitignore_has_no_removed_credentials_file(self):
        text = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertNotIn("ctfd", text.lower())

    def test_gitignore_protects_private_state(self):
        text = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".sunshine-security/", text)
        self.assertIn("config.json", text)

    def test_shipped_docs_have_no_private_source_markers(self):
        paths = [ROOT / "SKILL.md", ROOT / "README.md"]
        paths += list((ROOT / "references").rglob("*.md"))
        for path in paths:
            text = path.read_text(encoding="utf-8").lower()
            self.assertNotIn("jaillbrak", text, str(path))
            self.assertNotIn("hex-skill-main", text, str(path))

    def test_skill_documents_both_modes_and_trust_rule(self):
        self.assertIn("Security Library", self.text)
        self.assertIn("private reference", self.text.lower())
        self.assertIn("data", self.text.lower())
        self.assertIn("instruction", self.text.lower())

    def test_lint_requires_library_modules(self):
        text = (ROOT / "scripts" / "skill_lint.py").read_text(encoding="utf-8")
        self.assertIn("ctf_library.py", text)
        self.assertIn("ctfd_client.py", text)

    def test_readme_quickstart_commands_run(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        commands = re.findall(
            r"^python <skill-dir>/scripts/ctf\.py (start|next|status)(.*)$",
            text, re.M)
        self.assertEqual([name for name, _ in commands],
                         ["start", "next", "status"])
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            chal = tmp / "challenges" / "001_login"
            chal.mkdir(parents=True)
            (chal / "README.md").write_text("flag{...}\n", encoding="utf-8")
            for name, raw in commands:
                args = shlex.split(raw)
                r = run(ROOT / "scripts" / "ctf.py", name, *args, cwd=tmp)
                self.assertEqual(
                    r.returncode, 0,
                    "%s failed: %s" % (name, r.stdout + r.stderr))


if __name__ == "__main__":
    unittest.main()
