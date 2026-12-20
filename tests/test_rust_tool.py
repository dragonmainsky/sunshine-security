import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.helpers import ROOT

CARGO = shutil.which("cargo")
RUST_DIR = ROOT / "rust" / "sunshine-tool"
TEMPLATE = ROOT / "templates" / "rust-solver"
GNU_TOOLCHAIN = "+stable-x86_64-pc-windows-gnu"


def cargo(*args: str, cwd: Path | None = None):
    return subprocess.run(
        [CARGO, *args],
        cwd=str(cwd) if cwd else None,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )


def cargo_test():
    result = cargo("test", "--manifest-path", str(RUST_DIR / "Cargo.toml"))
    if result.returncode == 0:
        return result
    if "linker `link.exe` not found" in result.stderr:
        probe = cargo(GNU_TOOLCHAIN, "--version")
        if probe.returncode == 0:
            return cargo(GNU_TOOLCHAIN, "test",
                         "--manifest-path", str(RUST_DIR / "Cargo.toml"))
    return result


class RustHelperTests(unittest.TestCase):
    def test_cargo_version_matches_skill(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        skill_ver = re.search(r'version:\s*"([\d.]+)"', skill).group(1)
        cargo_toml = (RUST_DIR / "Cargo.toml").read_text(encoding="utf-8")
        package = cargo_toml.split("[package]", 1)[1].split("[", 1)[0]
        rust_ver = re.search(r'^version\s*=\s*"([\d.]+)"', package, re.M).group(1)
        self.assertEqual(skill_ver, rust_ver,
                         "Cargo.toml and SKILL.md versions drifted")

    def test_rust_is_optional_and_documented(self):
        rust_doc = ROOT / "references" / "rust.md"
        self.assertTrue(rust_doc.exists(), "references/rust.md missing")
        text = rust_doc.read_text(encoding="utf-8")
        for needle in ("sunshine-tool", "strings", "entropy", "hexdump",
                       "cargo build --release", "templates/rust-solver",
                       "rayon", "goblin"):
            self.assertIn(needle, text, needle)

        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("rust/sunshine-tool", skill)
        self.assertIn("[[references/rust|references/rust.md]]", skill)

        tools = (ROOT / "references" / "TOOLS.md").read_text(encoding="utf-8")
        self.assertIn("references/rust.md", tools)

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("sunshine-tool", readme)
        self.assertIn("cargo test --manifest-path rust/sunshine-tool/Cargo.toml",
                      readme)

    def test_solver_template_has_release_profile(self):
        cargo_toml = (TEMPLATE / "Cargo.toml").read_text(encoding="utf-8")
        self.assertIn('name = "solver"', cargo_toml)
        for setting in ("lto = true", "codegen-units = 1",
                        'panic = "abort"'):
            self.assertIn(setting, cargo_toml)
        self.assertTrue((TEMPLATE / "src" / "main.rs").exists())

    def test_solver_template_checks(self):
        if CARGO is None:
            self.skipTest("cargo not installed")
        with tempfile.TemporaryDirectory() as tmp:
            copied = Path(tmp) / "solver"
            shutil.copytree(TEMPLATE, copied)
            result = cargo("check", "--manifest-path",
                           str(copied / "Cargo.toml"))
            self.assertEqual(result.returncode, 0,
                             result.stdout + result.stderr)

    def test_cargo_suite_passes(self):
        if CARGO is None:
            self.skipTest("cargo not installed")
        result = cargo_test()
        combined = result.stdout + result.stderr
        if result.returncode != 0 and "linker" in combined and "not found" in combined:
            self.skipTest("Rust toolchain has no usable linker here")
        self.assertEqual(result.returncode, 0, combined)
        self.assertIn("test result: ok.", result.stdout)


if __name__ == "__main__":
    unittest.main()
