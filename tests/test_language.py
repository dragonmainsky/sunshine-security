import re
import unittest
from pathlib import Path

from tests.helpers import ROOT

THAI = re.compile(r"[\u0E00-\u0E7F]")
SKIP_PARTS = {".git", ".superpowers", "__pycache__", "docs", "target"}


class LanguageTests(unittest.TestCase):
    def test_shipped_files_have_no_thai(self):
        offenders = []
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            if any(part in SKIP_PARTS for part in path.parts):
                continue
            if path.suffix not in {".md", ".py", ".ps1", ".rs", ".sh", ".json",
                                   ".toml", ".txt"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if THAI.search(text):
                offenders.append(path.relative_to(ROOT).as_posix())
        self.assertEqual(offenders, [], "Thai text remains in: %s" % offenders)
