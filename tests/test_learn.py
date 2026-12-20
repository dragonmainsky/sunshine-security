import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from tests.helpers import copy_skill, run


class LearnTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        # Learn writes into the skill tree, so run against a throwaway copy.
        self.ctf = copy_skill(self.base / "skill")
        self.skill = self.ctf.parent.parent
        for p in (self.skill / "references" / "lessons" / "auto").glob("*.md"):
            p.unlink()
        self.month = datetime.now().strftime("%Y-%m")
        self.lessons = (self.skill / "references" / "lessons" / "auto"
                        / (self.month + ".md"))

    def tearDown(self):
        self.tmp.cleanup()

    def learn(self, *args, **kwargs):
        return run(self.ctf, "learn", *args, **kwargs)

    def test_rejects_flag(self):
        r = self.learn("--text", "flag{secret}", "--source", "web challenge")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Do not record a flag", r.stdout + r.stderr)
        self.assertFalse(self.lessons.exists())

    def test_rejects_password(self):
        r = self.learn("--text", "password=hunter2",
                       "--source", "web challenge")
        self.assertEqual(r.returncode, 2)
        self.assertIn("password", r.stdout + r.stderr)

    def test_rejects_private_key_and_cloud_key(self):
        for text in ("-----BEGIN RSA PRIVATE KEY-----",
                     "AKIAABCDEFGHIJKLMNOP"):
            r = self.learn("--text", text, "--source", "web challenge")
            self.assertEqual(r.returncode, 2, text)
            self.assertIn("private key", r.stdout + r.stderr)
        self.assertFalse(self.lessons.exists())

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
            r = self.learn("--text", text, "--source", "web challenge")
            self.assertEqual(r.returncode, 2, text)
        self.assertFalse(self.lessons.exists())

    def test_requires_generic_source(self):
        r = self.learn("--text", "loopback is fine")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--source is required", r.stdout + r.stderr)
        r = self.learn("--text", "loopback is fine",
                       "--source", "ASEAN StarQuest")
        self.assertEqual(r.returncode, 2)
        self.assertIn("event/challenge name", r.stdout + r.stderr)

    def test_allows_loopback(self):
        r = self.learn("--text", "target is 127.0.0.1:8080 locally",
                       "--source", "web challenge")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(self.lessons.exists())

    def test_appends_once_and_dedupes(self):
        first = self.learn("--text", "temp trigger -> temp action",
                           "--source", "web challenge")
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.learn("--text", "temp trigger -> temp action",
                            "--source", "web challenge")
        self.assertEqual(second.returncode, 0, second.stderr)
        text = self.lessons.read_text(encoding="utf-8")
        self.assertEqual(text.count("temp trigger -> temp action"), 1)
        self.assertIn("already recorded", second.stdout)

    def test_appends_to_matching_playbook(self):
        r = self.learn("--text", "temp trigger -> temp action",
                       "--source", "crypto challenge")
        self.assertEqual(r.returncode, 0, r.stderr)
        pb = self.skill / "references" / "playbooks" / "ctf" / "crypto.md"
        self.assertIn("temp trigger -> temp action",
                      pb.read_text(encoding="utf-8"))

    def test_appends_to_network_playbook(self):
        r = self.learn("--text", "temp net trigger -> temp net action",
                       "--source", "network challenge")
        self.assertEqual(r.returncode, 0, r.stderr)
        pb = self.skill / "references" / "playbooks" / "ctf" / "network.md"
        self.assertTrue(pb.exists())
        self.assertIn("temp net trigger -> temp net action",
                      pb.read_text(encoding="utf-8"))

    def test_list_and_search(self):
        self.learn("--text", "alpha beta", "--source", "web challenge")
        self.learn("--text", "gamma delta", "--source", "web challenge")
        r = self.learn("--list", "--search", "gamma")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("gamma delta", r.stdout)
        self.assertNotIn("alpha beta", r.stdout)

    def test_project_mode_writes_project_file(self):
        r = self.learn("--text", "project lesson", "--project", cwd=self.base)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.base / "ctf-notes" / "lessons.md").exists())


if __name__ == "__main__":
    unittest.main()
