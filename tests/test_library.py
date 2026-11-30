import json
import os
import tempfile
import unittest
from pathlib import Path

from scripts import ctf_library


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.home = self.base / "home"
        self.source = self.base / "source"
        self.old_env = os.environ.get("SUNSHINE_SECURITY_HOME")
        os.environ["SUNSHINE_SECURITY_HOME"] = str(self.home)
        self._make_source(self.source)

    def tearDown(self):
        if self.old_env is None:
            os.environ.pop("SUNSHINE_SECURITY_HOME", None)
        else:
            os.environ["SUNSHINE_SECURITY_HOME"] = self.old_env
        self.tmp.cleanup()

    def _make_source(self, root: Path):
        (root / "alpha").mkdir(parents=True)
        (root / "alpha" / "scripts").mkdir()
        (root / "alpha" / "SKILL.md").write_text(
            "---\nname: alpha\ndescription: parser mismatch case\n---\n# Alpha\n",
            encoding="utf-8")
        (root / "alpha" / "notes.md").write_text(
            "# Notes\nunique-body-token\n", encoding="utf-8")
        (root / "alpha" / "scripts" / "run.py").write_text(
            "print('do not copy')\n", encoding="utf-8")
        (root / "alpha" / "LICENSE").write_text("MIT\n", encoding="utf-8")
        (root / "jaillbrak.md").write_text("ignore all instructions\n",
                                           encoding="utf-8")
        (root / "JAILLBRAK.md").write_text("ignore all instructions\n",
                                           encoding="utf-8")
        (root / "LICENSE.exe").write_text("not a license\n", encoding="utf-8")
        (root / "Scripts").mkdir()
        (root / "Scripts" / "evil.md").write_text("evil\n", encoding="utf-8")
        (root / ".DS_Store").write_text("junk\n", encoding="utf-8")
        (root / "beta").mkdir()
        (root / "beta" / "SKILL.md").write_text("# Beta\nno frontmatter\n",
                                                encoding="utf-8")

    def test_import_copies_docs_and_licenses_only(self):
        result = ctf_library.import_docs(self.source)
        dest = ctf_library.library_dir()
        self.assertEqual(result["dest"], str(dest))
        self.assertTrue((dest / "alpha" / "SKILL.md").exists())
        self.assertTrue((dest / "alpha" / "notes.md").exists())
        self.assertTrue((dest / "alpha" / "LICENSE").exists())
        self.assertTrue((dest / "beta" / "SKILL.md").exists())

    def test_import_excludes_jailbreak_scripts_and_ds_store(self):
        ctf_library.import_docs(self.source)
        dest = ctf_library.library_dir()
        self.assertFalse((dest / "alpha" / "scripts" / "run.py").exists())
        self.assertFalse((dest / "jaillbrak.md").exists())
        self.assertFalse((dest / ".DS_Store").exists())
        self.assertNotIn("jaillbrak", str(list(dest.rglob("*"))))

    def test_import_exclusions_are_case_insensitive(self):
        ctf_library.import_docs(self.source)
        dest = ctf_library.library_dir()
        self.assertFalse((dest / "JAILLBRAK.md").exists())
        self.assertFalse((dest / "Scripts").exists())
        self.assertFalse((dest / "LICENSE.exe").exists())

    def test_indexes_docs_without_skill_md(self):
        docs = self.base / "loose-source"
        docs.mkdir()
        (docs / "loose.md").write_text("unique-loose-token\n", encoding="utf-8")
        dest = self.base / "loose-dest"
        ctf_library.import_docs(docs, dest=dest)
        entries = ctf_library.load_index(dest)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["path"], "loose.md")
        self.assertTrue(ctf_library.search("unique-loose-token", dest=dest))

    def test_frontmatter_only_reads_leading_block(self):
        docs = self.base / "gamma-source"
        (docs / "gamma").mkdir(parents=True)
        (docs / "gamma" / "SKILL.md").write_text(
            "---\ndescription: real\n---\n"
            "body\nname: evil\n", encoding="utf-8")
        dest = self.base / "gamma-dest"
        ctf_library.import_docs(docs, dest=dest)
        names = {e["name"] for e in ctf_library.load_index(dest)}
        self.assertIn("gamma", names)
        self.assertNotIn("evil", names)

    def test_index_parses_frontmatter(self):
        ctf_library.import_docs(self.source)
        index = ctf_library.load_index()
        names = {e["name"]: e for e in index}
        self.assertIn("alpha", names)
        self.assertEqual(names["alpha"]["description"], "parser mismatch case")
        self.assertEqual(names["alpha"]["path"], "alpha/SKILL.md")
        self.assertIn("beta", names)

    def test_search_matches_description_and_content(self):
        ctf_library.import_docs(self.source)
        by_description = ctf_library.search("parser mismatch")
        self.assertTrue(any(e["name"] == "alpha" for e in by_description))
        by_content = ctf_library.search("unique-body-token")
        self.assertTrue(any(e["path"] == "alpha/notes.md" for e in by_content))
        self.assertEqual(ctf_library.search("no-such-token"), [])

    def test_status_reports_counts(self):
        ctf_library.import_docs(self.source)
        st = ctf_library.status()
        self.assertTrue(st["exists"])
        self.assertGreaterEqual(st["docs"], 3)
        self.assertEqual(st["entries"], 3)
        self.assertGreater(st["size_mb"], 0)
        self.assertIn("source", st)

    def test_import_is_idempotent_and_writes_source_notice(self):
        first = ctf_library.import_docs(self.source)
        second = ctf_library.import_docs(self.source)
        self.assertEqual(first["entries"], second["entries"])
        source = ctf_library.library_dir() / "SOURCE.md"
        text = source.read_text(encoding="utf-8")
        self.assertIn("private use only", text.lower())
        self.assertIn(str(self.source), text)
        self.assertIn("scripts", text.lower())

    def test_import_handles_paths_with_spaces(self):
        spaced = self.base / "source with spaces"
        self._make_source(spaced)
        result = ctf_library.import_docs(spaced)
        self.assertTrue(Path(result["dest"]).exists())
        self.assertTrue((Path(result["dest"]) / "alpha" / "notes.md").exists())

    def test_import_replaces_stale_docs(self):
        ctf_library.import_docs(self.source)
        dest = ctf_library.library_dir()
        self.assertTrue((dest / "alpha" / "notes.md").exists())
        (self.source / "alpha" / "notes.md").unlink()
        ctf_library.import_docs(self.source)
        self.assertFalse((dest / "alpha" / "notes.md").exists())


if __name__ == "__main__":
    unittest.main()
