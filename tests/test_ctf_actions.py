import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT, read_state, run

CTF = ROOT / "scripts" / "ctf.py"
PLAN = ROOT / "scripts" / "plan.py"


class ActionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.out = self.base / "challenges"
        self.chal = self.base / "001 demo"
        self.chal.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def start_with_readme(self, readme_text):
        (self.chal / "README.md").write_text(readme_text, encoding="utf-8")
        r = run(CTF, "start", "--dir", str(self.chal), "--name", "demo",
                "--cat", "misc", "--points", "100", "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_flag_rejects_wrong_format(self):
        self.start_with_readme("flag{...}")
        r = run(CTF, "flag", "--challenge", str(self.chal), "--value", "nope")
        self.assertEqual(r.returncode, 2)
        self.assertIn("format", r.stdout + r.stderr)
        self.assertNotIn("nope", r.stdout + r.stderr)

    def test_flag_records_solved_without_echoing_value(self):
        self.start_with_readme("flag{...}")
        r = run(CTF, "flag", "--challenge", str(self.chal), "--value", "flag{ok}")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(read_state(self.out)[0]["status"], "solved")
        self.assertNotIn("flag{ok}", r.stdout + r.stderr)

    def test_escaped_flag_format_from_operating_loop_is_accepted(self):
        self.start_with_readme("cspp{...}")
        r = run(PLAN, "open", "--challenge", str(self.chal),
                "--out", str(self.out), "--flag-format", r"cspp\{...\}")
        self.assertEqual(r.returncode, 0, r.stderr)
        plan = (self.chal / "PLAN.md").read_text(encoding="utf-8")
        self.assertIn('"flag_format": "cspp{...}"', plan)
        r = run(CTF, "flag", "--challenge", str(self.chal),
                "--value", "cspp{ok}")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_reopen_does_not_replace_valid_format_with_unknown(self):
        self.start_with_readme("cspp{...}")
        r = run(PLAN, "open", "--challenge", str(self.chal),
                "--out", str(self.out), "--flag-format", "unknown")
        self.assertEqual(r.returncode, 0, r.stderr)
        plan = (self.chal / "PLAN.md").read_text(encoding="utf-8")
        self.assertIn('"flag_format": "cspp{...}"', plan)
        r = run(CTF, "flag", "--challenge", str(self.chal),
                "--value", "cspp{ok}")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_status_shows_budget(self):
        self.start_with_readme("flag{...}")
        r = run(CTF, "status", "--challenge", str(self.chal))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("status: active", r.stdout)

    def test_writeup_creates_skeleton(self):
        self.start_with_readme("flag{...}")
        r = run(CTF, "writeup", "--challenge", str(self.chal))
        self.assertEqual(r.returncode, 0, r.stderr)
        text = (self.chal / "WRITEUP.md").read_text(encoding="utf-8")
        for heading in ("#### TL;DR", "#### Recon", "#### Vulnerability",
                        "#### Exploitation", "#### Getting the Flag"):
            self.assertIn(heading, text)


if __name__ == "__main__":
    unittest.main()
