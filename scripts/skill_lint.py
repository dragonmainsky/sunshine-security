#!/usr/bin/env python3
"""skill_lint.py - health check for the Sunshine CTF skill.

Catches the three ways this skill decays:
  1. bloat        (SKILL.md grows, lessons get pasted back into it)
  2. broken refs  (docs point at files that do not exist)
  3. leaks / dupes (flag literals, repeated bullets)

Usage:
    python scripts/skill_lint.py [--strict]
    python scripts/skill_lint.py --json

Exit: 0 clean (warnings allowed), 1 errors (or warnings with --strict).
"""
import argparse
import json
import re
import sys
from pathlib import Path

if sys.platform == "win32":
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8")
        except Exception:
            pass

ROOT = Path(__file__).resolve().parent.parent
LIMITS = {"SKILL.md": 170}
LIMITS_PLAYBOOK = 80
LIMITS_REFERENCE = 260

PATH_RE = re.compile(r"\b(?:references|scripts|tools)/[A-Za-z0-9_./<>*\-]+")
FLAG_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9_]{1,24}\{[^}\n]{3,100}\}")
PLACEHOLDER_RE = re.compile(r"^[.\s<>?xX*]+$")
BULLET_RE = re.compile(r"^\s*[-*]\s+(.+)$")

errors, warnings, info = [], [], []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def rel(p: Path):
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)


def md_files():
    files = [ROOT / "SKILL.md"]
    files += sorted((ROOT / "references").rglob("*.md"))
    return [f for f in files if f.exists()]


def check_frontmatter():
    p = ROOT / "SKILL.md"
    if not p.exists():
        err("SKILL.md missing")
        return
    text = p.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        err("SKILL.md: must start with YAML frontmatter (---)")
        return
    fm = text.split("---", 2)[1]
    for key in ("name:", "description:"):
        if key not in fm:
            err("SKILL.md frontmatter: missing %s" % key)
    m = re.search(r'^\s*version:\s*"?([\d.]+)"?', fm, re.M)
    ver = m.group(1) if m else None
    info.append("version: %s" % (ver or "?"))
    if ver != "1.0":
        err("SKILL.md frontmatter: version must be 1.0 (found %s)" % (ver or "?"))


def check_budgets():
    total = 0
    for f in md_files():
        n = len(f.read_text(encoding="utf-8").splitlines())
        total += len(f.read_bytes())
        name = rel(f)
        if name == "SKILL.md":
            limit = LIMITS["SKILL.md"]
        elif "/playbooks/" in name:
            limit = LIMITS_PLAYBOOK
        else:
            limit = LIMITS_REFERENCE
        if n > limit:
            err("%s: %d lines exceeds limit %d (move content to lessons/playbook)" % (name, n, limit))
        elif n > limit * 0.9:
            warn("%s: %d lines near limit %d" % (name, n, limit))
    info.append("markdown total: %.1f KB" % (total / 1024))


def _optional_runtime_tool(raw: str) -> bool:
    if not raw.startswith("tools/"):
        return False
    try:
        from tool_manager import PRESETS
    except ImportError:
        try:
            from scripts.tool_manager import PRESETS
        except ImportError:
            return False
    name = Path(raw).name
    for preset_name, info in PRESETS.items():
        if name in (info.get("name"), preset_name, preset_name + ".py"):
            return True
    return False


def check_paths():
    for f in md_files():
        text = f.read_text(encoding="utf-8")
        for m in PATH_RE.finditer(text):
            raw = m.group(0).rstrip(".,);:`'\"")
            if any(t in raw for t in ("<", "*", "YYYY", "NNN", "...", "xxx", "XXX")):
                continue
            if _optional_runtime_tool(raw):
                continue
            target = ROOT / raw
            if not target.exists():
                err("%s: references a missing file -> %s" % (rel(f), raw))


def check_flags():
    for f in md_files():
        text = f.read_text(encoding="utf-8")
        hits = [h for h in FLAG_RE.findall(text)
                if not PLACEHOLDER_RE.match(h.split("{", 1)[1].rstrip("}"))]
        if not hits:
            continue
        name = rel(f)
        if name == "SKILL.md":
            err("SKILL.md: contains %d flag literals -> mask as FLAG{...}" % len(hits))
        elif "/lessons/" in name:
            warn("%s: contains %d flag-like literals (old archive — mask if still live)" % (name, len(hits)))
        else:
            warn("%s: contains %d flag-like literals" % (name, len(hits)))


def check_dupes():
    seen = {}
    for f in md_files():
        for line in f.read_text(encoding="utf-8").splitlines():
            m = BULLET_RE.match(line)
            if not m:
                continue
            body = m.group(1).strip()
            if len(body) < 30:
                continue
            key = re.sub(r"[^a-z0-9]+", "", body.lower())[:46]
            if not key:
                continue
            seen.setdefault(key, set()).add(rel(f))
    dup = {k: v for k, v in seen.items() if len(v) > 1}
    if dup:
        for k, v in list(dup.items())[:10]:
            warn("duplicate bullet in %s: %s..." % (", ".join(sorted(v)), k[:36]))


def check_playbooks():
    pb_dir = ROOT / "references" / "playbooks"
    if not pb_dir.exists():
        err("references/playbooks missing")
        return
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    for f in sorted(pb_dir.rglob("*.md")):
        if f.name not in skill:
            err("playbook %s is not referenced in SKILL.md (index table)" % rel(f))
    if not (ROOT / "references" / "lessons" / "README.md").exists():
        err("references/lessons/README.md missing (schema for new lessons)")


def check_scripts():
    for name in ("plan.py", "ctf.py", "ctf_library.py", "ctfd_client.py",
                 "tool_manager.py", "unzip_recursive.py", "skill_lint.py"):
        if not (ROOT / "scripts" / name).exists():
            err("scripts/%s missing" % name)


def check_installers():
    for name in ("install.ps1", "install.sh"):
        if not (ROOT / name).exists():
            err("%s missing" % name)


def check_removed_features():
    removed = ("fetch_ctf", "submit_flag", "training.md",
               "check_training_links")
    for f in md_files():
        text = f.read_text(encoding="utf-8").lower()
        for term in removed:
            if term in text:
                err("%s: contains a removed feature -> %s" % (rel(f), term))


def main():
    global warnings
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="warnings become errors")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    check_frontmatter()
    check_budgets()
    check_paths()
    check_flags()
    check_dupes()
    check_playbooks()
    check_scripts()
    check_installers()
    check_removed_features()

    if a.strict and warnings:
        errors.extend(warnings)
        warnings = []

    if a.json:
        print(json.dumps({"errors": errors, "warnings": warnings, "info": info}, ensure_ascii=False, indent=2))
    else:
        for i in info:
            print("[info] " + i)
        for w in warnings:
            print("[warn] " + w)
        for e in errors:
            print("[FAIL] " + e)
        print("\n%s — %d errors, %d warnings" % ("FAIL" if errors else "PASS", len(errors), len(warnings)))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
