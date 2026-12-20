import ast
import importlib.util
import py_compile
import sys
import tempfile
import time
import unittest
from pathlib import Path

from tests.helpers import ROOT, run

TEMPLATE = ROOT / "templates" / "python-solver"
SOLVER = TEMPLATE / "solver.py"
README = TEMPLATE / "README.md"


def load_solver():
    spec = importlib.util.spec_from_file_location("sunshine_solver", SOLVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PythonTemplateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_solver_compiles_and_uses_stdlib_only(self):
        self.assertTrue(SOLVER.exists())
        py_compile.compile(str(SOLVER), doraise=True)
        tree = ast.parse(SOLVER.read_text(encoding="utf-8"))
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module.split(".")[0])
        non_stdlib = modules - set(sys.stdlib_module_names)
        self.assertEqual(non_stdlib, set(), non_stdlib)

    def test_help_lists_safety_flags(self):
        r = run(SOLVER, "--help")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for flag in ("--dry-run", "--timeout", "--delay"):
            self.assertIn(flag, r.stdout)

    def test_dry_run_reads_input_without_solving(self):
        sample = self.base / "input.bin"
        sample.write_bytes(b"abc")
        r = run(SOLVER, str(sample), "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("dry-run", r.stdout.lower())
        self.assertIn("3 bytes", r.stdout)

    def test_solve_honors_deadline(self):
        solver = load_solver()
        with self.assertRaises(TimeoutError):
            solver.solve(b"\x00" * 200000, deadline=time.monotonic() - 1)

    def test_missing_input_file_fails_cleanly(self):
        r = run(SOLVER, str(self.base / "nope.bin"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("nope.bin", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_readme_documents_manual_submit_only(self):
        self.assertTrue(README.exists())
        text = README.read_text(encoding="utf-8").lower()
        self.assertIn("dry-run", text)
        self.assertIn("never submit", text)
        self.assertIn("never store flags", text)


if __name__ == "__main__":
    unittest.main()
