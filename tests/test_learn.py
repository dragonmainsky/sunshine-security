import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from tests.helpers import ROOT, run

CTF = ROOT / "scripts" / "ctf.py"


class LearnTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.notes = self.base / "notes"
        self.env = {**os.environ, "CTF_NOTES_DIR": str(self.notes)}
        self.month = datetime.now().strftime("%Y-%m")

    def tearDown(self):
        self.tmp.cleanup()

    def learn(self, *args, **kwargs):
        kwargs.setdefault("env", self.env)
        return run(CTF, "learn", *args, **kwargs)

    def test_rejects_flag(self):
        r = self.learn("--text", "flag{secret}")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Do not record a flag", r.stdout + r.stderr)

    def test_rejects_password(self):
        r = self.learn("--text", "password=hunter2")
        self.assertEqual(r.returncode, 2)
        self.assertIn("password", r.stdout + r.stderr)

    def test_rejects_private_key_and_cloud_key(self):
        for text in ("-----BEGIN RSA PRIVATE KEY-----",
                     "AKIAABCDEFGHIJKLMNOP"):
            r = self.learn("--text", text)
            self.assertEqual(r.returncode, 2, text)
            self.assertIn("private key", r.stdout + r.stderr)
        self.assertFalse((self.notes / (self.month + ".md")).exists())

    def test_rejects_real_ip_email_jwt_and_bare_password(self):
        cases = (
            "target server 10.20.30.40 is up",
            "contact alice@example.com for hints",
            "token eyJhbGciOiJIUzI1NiJ9."
            "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
            "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U",
            "password hunter2",
            "password is hunter2",
        )
        for text in cases:
            r = self.learn("--text", text)
            self.assertEqual(r.returncode, 2, text)
        self.assertFalse((self.notes / (self.month + ".md")).exists())

    def test_allows_loopback_and_benign_prose(self):
        for text in ("target is 127.0.0.1:8080 locally",
                     "password policy was weak"):
            r = self.learn("--text", text)
            self.assertEqual(r.returncode, 0, text)

    def test_appends_once_and_dedupes(self):
        first = self.learn("--text", "Trigger -> Action (evidence: demo)")
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.learn("--text", "Trigger -> Action (evidence: demo)")
        self.assertEqual(second.returncode, 0, second.stderr)
        text = (self.notes / (self.month + ".md")).read_text(encoding="utf-8")
        self.assertEqual(text.count("Trigger -> Action"), 1)
        self.assertIn("already recorded", second.stdout)

    def test_list_and_search(self):
        self.learn("--text", "alpha beta")
        self.learn("--text", "gamma delta")
        r = self.learn("--list", "--search", "gamma")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("gamma delta", r.stdout)
        self.assertNotIn("alpha beta", r.stdout)

    def test_project_mode_writes_project_file(self):
        r = self.learn("--text", "project lesson", "--project", cwd=self.base)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.base / "ctf-notes" / "lessons.md").exists())

    def test_default_lessons_dir_uses_sunshine_home(self):
        home = self.base / "home"
        env = {**os.environ, "SUNSHINE_SECURITY_HOME": str(home)}
        r = run(CTF, "learn", "--text", "migration probe", env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((home / "lessons").exists())


if __name__ == "__main__":
    unittest.main()
