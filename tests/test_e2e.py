import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from tests.helpers import ROOT, copy_skill, read_state, run

CTF = ROOT / "scripts" / "ctf.py"
PLAN = ROOT / "scripts" / "plan.py"


class E2ETests(unittest.TestCase):
    def test_full_local_flow(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            out = tmp / "challenges"
            chal = tmp / "001 demo"
            chal.mkdir()
            (chal / "README.md").write_text("flag{...}\n", encoding="utf-8")
            env = {**os.environ, "CTF_NOTES_DIR": str(tmp / "notes")}
            month = datetime.now().strftime("%Y-%m")

            r = run(CTF, "start", "--dir", str(chal), "--name", "demo",
                    "--cat", "misc", "--points", "100", "--out", str(out))
            self.assertEqual(r.returncode, 0, r.stderr)

            r = run(CTF, "board", "--out", str(out), "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["summary"]["total"], 1)

            r = run(CTF, "next", "--out", str(out), "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["row"]["id"], "001")

            r = run(PLAN, "hyp", "--challenge", str(chal), "--out", str(out),
                    "--text", "dummy hypothesis")
            self.assertEqual(r.returncode, 0, r.stderr)

            r = run(PLAN, "probe", "--challenge", str(chal), "--out", str(out),
                    "--hyp", "1", "--action", "cat README.md",
                    "--result", "flag{ok}", "--new-info", "yes",
                    "--flag", "flag{ok}")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(read_state(out)[0]["status"], "solved")

            r = run(CTF, "writeup", "--challenge", str(chal))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((chal / "WRITEUP.md").exists())

            skill_ctf = copy_skill(tmp / "skill")
            r = run(skill_ctf, "learn", "--text",
                    "sweep README first -> flag", "--source", "misc challenge")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(
                (tmp / "skill" / "references" / "lessons" / "auto"
                 / (month + ".md")).exists())

            r = run(CTF, "doctor", cwd=tmp, env=env)
            self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
