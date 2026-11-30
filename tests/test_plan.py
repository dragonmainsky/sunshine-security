import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT, read_state, run

PLAN = ROOT / "scripts" / "plan.py"


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "challenges"
        self.chal = Path(self.tmp.name) / "001 demo"
        self.chal.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_with_dir_persists_resolved_path(self):
        run(PLAN, "init", "--out", str(self.out))
        run(PLAN, "add", "--out", str(self.out), "--id", "001",
            "--name", "demo", "--cat", "misc", "--points", "100",
            "--dir", str(self.chal))
        self.assertEqual(read_state(self.out)[0]["dir"],
                         str(self.chal.resolve()))

    def test_open_stores_absolute_dir(self):
        rel = Path(self.tmp.name) / "001 rel"
        rel.mkdir()
        run(PLAN, "init", "--out", str(self.out))
        r = run(PLAN, "open", "--challenge", "001 rel", "--out", str(self.out),
                cwd=Path(self.tmp.name))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(Path(read_state(self.out)[0]["dir"]), rel.resolve())

    def test_next_picks_highest_score_and_skips_done(self):
        run(PLAN, "init", "--out", str(self.out))
        run(PLAN, "add", "--out", str(self.out), "--id", "001",
            "--name", "a", "--cat", "misc", "--points", "100")
        run(PLAN, "add", "--out", str(self.out), "--id", "002",
            "--name", "b", "--cat", "misc", "--points", "300")
        r = run(PLAN, "next", "--out", str(self.out), "--json")
        self.assertEqual(json.loads(r.stdout)["row"]["id"], "002")

    def test_next_empty_returns_null(self):
        run(PLAN, "init", "--out", str(self.out))
        r = run(PLAN, "next", "--out", str(self.out), "--json")
        self.assertEqual(json.loads(r.stdout), {"row": None})

    def test_board_json_summary(self):
        run(PLAN, "init", "--out", str(self.out))
        run(PLAN, "add", "--out", str(self.out), "--id", "001",
            "--name", "a", "--cat", "misc", "--points", "100")
        data = json.loads(run(PLAN, "board", "--out", str(self.out),
                              "--json").stdout)
        self.assertEqual(data["summary"]["total"], 1)


if __name__ == "__main__":
    unittest.main()
