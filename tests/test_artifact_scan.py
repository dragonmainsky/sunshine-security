import base64
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from tests.helpers import ROOT, run

SCRIPT = ROOT / "scripts" / "artifact_scan.py"


class ArtifactScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def make_apk(self):
        path = self.base / "sample.apk"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("AndroidManifest.xml",
                       "prefix " + "FLAG{utf16_hit}" + " suffix")
            # Rewrite the entry as UTF-16LE bytes to mimic Android manifests.
            z.writestr("assets/blob.txt",
                       base64.b64encode(b"FLAG{base64_hit}"))
            z.writestr("assets/control.txt", "nothing to see here")
            z.comment = b"FLAG{comment_hit}"
        # Replace the manifest bytes with UTF-16LE by rebuilding the archive.
        with zipfile.ZipFile(path, "r") as z:
            entries = {name: z.read(name) for name in z.namelist()}
            comment = z.comment
        with zipfile.ZipFile(path, "w") as z:
            for name, data in entries.items():
                if name == "AndroidManifest.xml":
                    data = ("prefix FLAG{utf16_hit} suffix").encode("utf-16-le")
                z.writestr(name, data)
            z.comment = comment
        return path

    def test_scans_utf16_base64_and_zip_comment(self):
        apk = self.make_apk()
        r = run(SCRIPT, str(apk), "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads(r.stdout)
        hits = {(h["source"], h["encoding"], h["match"]) for h in data["hits"]}
        self.assertIn(("AndroidManifest.xml", "utf-16-le", "FLAG{utf16_hit}"),
                      hits)
        self.assertIn(("assets/blob.txt", "base64", "FLAG{base64_hit}"), hits)
        self.assertIn(("<zip-comment>", "utf-8", "FLAG{comment_hit}"), hits)
        self.assertNotIn("nothing to see here", json.dumps(data))

    def test_scans_utf16be_plain_file_and_custom_pattern(self):
        plain = self.base / "plain.bin"
        plain.write_bytes("FLAG{be_hit}".encode("utf-16-be"))
        r = run(SCRIPT, str(plain), "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads(r.stdout)
        self.assertTrue(any(h["encoding"] == "utf-16-be"
                            and h["match"] == "FLAG{be_hit}"
                            for h in data["hits"]), data)

        secret = self.base / "note.txt"
        secret.write_text("token secret_12345 here", encoding="utf-8")
        r = run(SCRIPT, str(secret), "--pattern", r"secret_[0-9]+", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual([h["match"] for h in data["hits"]], ["secret_12345"])

    def test_scans_directory_and_reports_no_hits(self):
        (self.base / "clean.txt").write_text("nothing here", encoding="utf-8")
        r = run(SCRIPT, str(self.base), "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["hits"], [])
        self.assertGreaterEqual(data["scanned"], 1)

    def test_human_output_lists_hits(self):
        apk = self.make_apk()
        r = run(SCRIPT, str(apk))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("FLAG{utf16_hit}", r.stdout)
        self.assertIn("AndroidManifest.xml", r.stdout)


if __name__ == "__main__":
    unittest.main()
