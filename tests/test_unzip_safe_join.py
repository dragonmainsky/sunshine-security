import importlib.util
import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT

SPEC = importlib.util.spec_from_file_location(
    "unzip_recursive", ROOT / "scripts" / "unzip_recursive.py")
UNZIP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(UNZIP)


class SafeJoinTests(unittest.TestCase):
    def test_archive_members_stay_inside_base(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir) / "base"
            base.mkdir()
            names = (
                "../evil.txt",
                "/abs.txt",
                r"C:\evil.txt",
                r"D:evil.txt",
                r"\\server\share\evil.txt",
            )
            for name in names:
                with self.subTest(name=name):
                    try:
                        target = Path(UNZIP.safe_join(str(base), name))
                    except ValueError:
                        continue
                    self.assertTrue(
                        target.resolve().is_relative_to(base.resolve()),
                        "%s escaped to %s" % (name, target))


if __name__ == "__main__":
    unittest.main()
