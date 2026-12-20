import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from tests.helpers import ROOT, read_state, run

CTF = ROOT / "scripts" / "ctf.py"


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.out = self.base / "challenges"
        self.chal = self.base / "001 demo"
        self.chal.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_start_reads_challenge_json(self):
        (self.chal / "challenge.json").write_text(json.dumps({
            "name": "Demo", "category": "web", "value": 100,
            "description": "flag{...}",
        }), encoding="utf-8")
        r = run(CTF, "start", "--dir", str(self.chal), "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stderr)
        row = read_state(self.out)[0]
        self.assertEqual((row["name"], row["cat"], row["points"]),
                         ("Demo", "web", 100))
        self.assertTrue((self.chal / "PLAN.md").exists())

    def test_start_does_not_duplicate_queue_row(self):
        (self.chal / "challenge.json").write_text(json.dumps({
            "name": "Demo", "category": "web", "value": 100,
        }), encoding="utf-8")
        r = run(CTF, "start", "--dir", str(self.chal), "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = read_state(self.out)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "001")

    def test_start_without_metadata_requires_name(self):
        empty = self.base / "unknown"
        empty.mkdir()
        r = run(CTF, "start", "--dir", str(empty), "--out", str(self.out))
        self.assertEqual(r.returncode, 2)
        self.assertIn("--name", r.stdout + r.stderr)

    def test_start_zip_extracts_and_adopts(self):
        zpath = self.base / "demo.zip"
        with zipfile.ZipFile(zpath, "w") as z:
            z.writestr("README.md", "flag{...}\n")
        r = run(CTF, "start", "--zip", str(zpath), "--name", "zipdemo",
                "--cat", "misc", "--points", "50", "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stderr)
        row = read_state(self.out)[0]
        self.assertTrue(Path(row["dir"]).exists())
        self.assertTrue((Path(row["dir"]) / "README.md").exists())

    def test_menu_has_both_modes(self):
        r = run(CTF, "--out", str(self.out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("CTF: next challenge", r.stdout)
        self.assertIn("Security Library: choose domain", r.stdout)


class PrivacyIpTests(unittest.TestCase):
    def test_rust_module_paths_are_not_ipv6_addresses(self):
        from scripts import ctf as ctf_mod
        for text in ("std::fs::read", "std::io::Read",
                     "std::process::exit", "rust::solver"):
            self.assertIsNone(ctf_mod.non_loopback_ip(text), text)

    def test_real_ipv6_and_ipv4_are_still_detected(self):
        from scripts import ctf as ctf_mod
        self.assertEqual(ctf_mod.non_loopback_ip("addr 203.0.113.9"),
                         "203.0.113.9")
        self.assertEqual(ctf_mod.non_loopback_ip("addr dead::beef"),
                         "dead::beef")
        self.assertIsNone(ctf_mod.non_loopback_ip("127.0.0.1 and ::1"))


if __name__ == "__main__":
    unittest.main()
