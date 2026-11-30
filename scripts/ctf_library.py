#!/usr/bin/env python3
"""Private reference library: import docs, index them, and search locally.

The imported documents are reference data. They are never bundled into the
public skill or committed to the repository.
"""
import json
import os
import re
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

SKIP_DIRS = {"scripts", "__pycache__", ".git", ".superpowers"}
SKIP_NAMES = {"jaillbrak.md", ".ds_store"}
NAME_RE = re.compile(r"(?m)^name:\s*['\"]?([^'\"\n]+)")
DESC_RE = re.compile(r"(?m)^description:\s*['\"]?([^'\"\n]+)")
FRONTMATTER_RE = re.compile(r"(?s)^---\s*\n(.*?)\n---\s*(?:\n|$)")


def home_dir() -> Path:
    env = os.environ.get("SUNSHINE_SECURITY_HOME")
    return Path(env).expanduser() if env else Path.home() / ".sunshine-security"


def library_dir() -> Path:
    return home_dir() / "library" / "hex"


def _is_skipped(rel: Path) -> bool:
    folded = [part.casefold() for part in rel.parts]
    if any(part in SKIP_DIRS for part in folded):
        return True
    name = rel.name.casefold()
    if name in SKIP_NAMES:
        return True
    if name == "license":
        return False
    if name.startswith("license."):
        return Path(name).suffix not in (".md", ".txt")
    return not name.endswith(".md")


def _frontmatter(text: str):
    text = text.lstrip("\ufeff")
    block = FRONTMATTER_RE.match(text)
    if not block:
        return "", ""
    body = block.group(1)
    name = NAME_RE.search(body)
    desc = DESC_RE.search(body)
    return ((name.group(1).strip() if name else ""),
            (desc.group(1).strip() if desc else ""))


def _build_index(dest: Path, source: Path) -> list[dict]:
    entries = []
    for doc in sorted(dest.rglob("*.md")):
        rel = doc.relative_to(dest)
        if rel.as_posix() == "SOURCE.md":
            continue
        try:
            text = doc.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            text = ""
        name, desc = _frontmatter(text)
        fallback = rel.parent.name if rel.name == "SKILL.md" else rel.stem
        entries.append({
            "name": name or fallback,
            "description": desc,
            "path": rel.as_posix(),
        })
    payload = {
        "source": str(source),
        "imported": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "entries": entries,
    }
    (dest / "index.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return entries


def import_docs(source: Path, dest: Path | None = None) -> dict:
    source = Path(source).expanduser().resolve()
    if not source.is_dir():
        raise ValueError("source is not a directory: %s" % source)
    dest = Path(dest).expanduser().resolve() if dest else library_dir()
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".hex-import-", dir=dest.parent))
    copied = skipped = 0
    try:
        for path in source.rglob("*"):
            rel = path.relative_to(source)
            if path.is_dir():
                continue
            if path.is_symlink() or _is_skipped(rel):
                skipped += 1
                continue
            target = tmp / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            copied += 1
        (tmp / "SOURCE.md").write_text(
            "# Private use only — do not redistribute\n\n"
            "Source: %s\n"
            "Imported: %s\n\n"
            "This directory is a private, local reference only. It is not part "
            "of the sunshine-security repository and must not be published or "
            "shared. Scripts and payloads from the source were not copied; use "
            "documented commands and write your own reviewed code instead.\n"
            % (source, datetime.now().strftime("%Y-%m-%d %H:%M")),
            encoding="utf-8")
        entries = _build_index(tmp, source)
        if dest.exists():
            shutil.rmtree(dest)
        os.replace(tmp, dest)
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return {
        "copied": copied,
        "skipped": skipped,
        "entries": len(entries),
        "dest": str(dest),
    }


def load_index(dest: Path | None = None) -> list[dict]:
    dest = Path(dest).expanduser().resolve() if dest else library_dir()
    path = dest / "index.json"
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if isinstance(data, dict):
        return data.get("entries", [])
    return data if isinstance(data, list) else []


def _entry_text(dest: Path, entry: dict) -> str:
    path = dest / entry.get("path", "")
    if not path.exists():
        return ""
    try:
        return path.read_text(encoding="utf-8", errors="ignore").casefold()
    except OSError:
        return ""


def search(query: str, limit: int = 20, dest: Path | None = None) -> list[dict]:
    q = (query or "").strip().casefold()
    if not q:
        return []
    dest = Path(dest).expanduser().resolve() if dest else library_dir()
    hits = []
    for entry in load_index(dest):
        hay = " ".join(str(entry.get(k, "")) for k in
                       ("name", "description", "path")).casefold()
        if q in hay or q in _entry_text(dest, entry):
            hits.append(entry)
            if len(hits) >= limit:
                break
    return hits


def status(dest: Path | None = None) -> dict:
    dest = Path(dest).expanduser().resolve() if dest else library_dir()
    if not dest.exists():
        return {"exists": False, "docs": 0, "entries": 0,
                "size_mb": 0.0, "source": ""}
    docs = list(dest.rglob("*.md"))
    size = sum(p.stat().st_size for p in dest.rglob("*") if p.is_file())
    source = ""
    meta = dest / "index.json"
    if meta.exists():
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
            source = data.get("source", "") if isinstance(data, dict) else ""
        except (OSError, json.JSONDecodeError):
            pass
    return {
        "exists": True,
        "docs": len(docs),
        "entries": len(load_index(dest)),
        "size_mb": round(size / (1024 * 1024), 4),
        "source": source,
    }
