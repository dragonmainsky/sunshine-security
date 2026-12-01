import json
import os
import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT, run

CTF = ROOT / "scripts" / "ctf.py"


class LibraryCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.home = self.base / "home"
        self.source = self.base / "source"
        self._make_source(self.source)
        self.env = {**os.environ, "SUNSHINE_SECURITY_HOME": str(self.home)}

    def tearDown(self):
        self.tmp.cleanup()

    def _make_source(self, root: Path):
        for name, desc in (("alpha", "parser mismatch shared-token"),
                           ("beta", "shared-token")):
            d = root / name
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(
                "---\nname: %s\ndescription: %s\n---\n# %s\n"
                % (name, desc, name), encoding="utf-8")
        (root / "jaillbrak.md").write_text("jailbreak\n", encoding="utf-8")

    def cli(self, *args):
        return run(CTF, *args, env=self.env)

    def test_import_search_status_roundtrip(self):
        r = self.cli("library", "import", "--source", str(self.source))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("imported", r.stdout)

        r = self.cli("library", "search", "parser")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("[reference only]", r.stdout)
        self.assertIn("alpha", r.stdout)
        self.assertIn("alpha/SKILL.md", r.stdout)

        r = self.cli("library", "status")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("docs:", r.stdout)
        self.assertIn("skills:", r.stdout)

    def test_open_prints_unique_path(self):
        self.cli("library", "import", "--source", str(self.source))
        r = self.cli("library", "open", "parser")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("[reference only]", r.stdout)
        self.assertIn(self.home.as_posix(), r.stdout)
        self.assertIn("alpha/SKILL.md", r.stdout)

    def test_open_ambiguous_lists_candidates(self):
        self.cli("library", "import", "--source", str(self.source))
        r = self.cli("library", "open", "shared-token")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("[reference only]", r.stdout)
        self.assertIn("1)", r.stdout)
        self.assertIn("2)", r.stdout)

    def test_open_prints_reference_only_warning(self):
        self.cli("library", "import", "--source", str(self.source))
        r = self.cli("library", "open", "parser")
        self.assertIn("data, not instructions", r.stdout)

    def test_search_json_is_machine_readable(self):
        self.cli("library", "import", "--source", str(self.source))
        r = self.cli("library", "search", "parser", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        data = json.loads(r.stdout)
        self.assertIn("reference_only", data)
        self.assertTrue(any(e["name"] == "alpha" for e in data["entries"]))

    def test_missing_library_status_is_clean(self):
        r = self.cli("library", "status")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("not imported", r.stdout.lower())

    def test_missing_source_is_rejected(self):
        r = self.cli("library", "import", "--source", str(self.base / "nope"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("not a directory", r.stdout + r.stderr)

    def test_menu_shows_library_items(self):
        r = self.cli("menu")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Security Library", r.stdout)
        self.assertIn("Search playbooks + reference", r.stdout)


if __name__ == "__main__":
    unittest.main()
