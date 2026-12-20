import re
import tempfile
import unittest
from pathlib import Path

from scripts.ctf import VERSION, doctor_checks
from tests.helpers import ROOT, run

CTF = ROOT / "scripts" / "ctf.py"


class DoctorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_doctor_flags_missing_skill_file(self):
        bad = self.base / "bad"
        bad.mkdir()
        checks = doctor_checks(bad, self.base / "notes")
        self.assertTrue(any(level == "fail" for level, _, _ in checks))

    def test_doctor_passes_real_root(self):
        checks = doctor_checks(ROOT, self.base / "notes")
        fails = [c for c in checks if c[0] == "fail"]
        self.assertFalse(fails, fails)

    def test_version_command(self):
        r = run(CTF, "version")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), VERSION)
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        skill_ver = re.search(r'version:\s*"([\d.]+)"', skill).group(1)
        self.assertEqual(VERSION, skill_ver)


if __name__ == "__main__":
    unittest.main()
