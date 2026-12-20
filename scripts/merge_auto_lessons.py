#!/usr/bin/env python3
"""Merge auto-learned lessons from a previous install into a new install."""
import argparse
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ctf  # noqa: E402


def merge(old_dir, new_dir):
    old_dir = Path(old_dir)
    new_dir = Path(new_dir)
    if not old_dir.is_dir():
        return 0
    new_dir.mkdir(parents=True, exist_ok=True)
    added = 0
    for old_file in sorted(old_dir.glob("*.md")):
        target = new_dir / old_file.name
        if not target.exists():
            shutil.copy2(old_file, target)
            added += sum(
                1 for line in old_file.read_text(encoding="utf-8").splitlines()
                if ctf.LESSON_LINE_RE.match(line))
            continue
        old_text = old_file.read_text(encoding="utf-8")
        new_text = target.read_text(encoding="utf-8")
        seen = ctf.lesson_keys(new_text)
        extra = []
        for line in old_text.splitlines():
            m = ctf.LESSON_LINE_RE.match(line)
            if not m:
                continue
            body = re.sub(r" \(evidence: .*\)$", "", m.group(1))
            key = ctf.normalize_lesson(body)
            if key in seen:
                continue
            seen.add(key)
            extra.append(line)
        if extra:
            if not new_text.endswith("\n"):
                new_text += "\n"
            target.write_text(new_text + "\n".join(extra) + "\n",
                              encoding="utf-8")
            added += len(extra)
    return added


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Merge auto-learned lessons into the new install.")
    ap.add_argument("old_dir")
    ap.add_argument("new_dir")
    a = ap.parse_args(argv)
    try:
        merge(a.old_dir, a.new_dir)
    except OSError as e:
        print("[!] cannot merge auto lessons: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
