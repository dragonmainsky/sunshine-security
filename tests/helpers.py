import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_RE = re.compile(r"<!-- state: (\[.*?\]) -->", re.S)


def copy_skill(dst: Path) -> Path:
    """Copy the skill tree (minus VCS/runtime dirs) and return its ctf.py."""
    shutil.copytree(
        ROOT, dst,
        ignore=shutil.ignore_patterns(
            ".git", ".superpowers", ".obsidian", "__pycache__", "target"))
    return dst / "scripts" / "ctf.py"


def run(script: Path, *args: str, cwd: Path | None = None,
        env: dict | None = None):
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(cwd) if cwd else None,
        text=True, encoding="utf-8", capture_output=True, check=False,
        env=env,
    )


def read_state(out: Path):
    text = (out / "STATE.md").read_text(encoding="utf-8")
    return json.loads(STATE_RE.search(text).group(1))
