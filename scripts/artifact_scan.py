#!/usr/bin/env python3
"""artifact_scan.py - hunt flag-shaped strings inside files and archives.

Scans plain files, ZIP/APK/JAR archives (entries + zip comment) and whole
directories for a regex pattern in several encodings: UTF-8, UTF-16LE,
UTF-16BE and base64-wrapped blobs. Zero dependencies, read-only, no network.

Usage:
    python scripts/artifact_scan.py target.apk
    python scripts/artifact_scan.py ./challenge --json
    python scripts/artifact_scan.py note.txt --pattern 'secret_[0-9]+'
"""
import argparse
import base64
import binascii
import json
import re
import sys
import zipfile
from pathlib import Path

DEFAULT_PATTERN = r"[A-Za-z][A-Za-z0-9_]{1,24}\{[^}\r\n]{3,200}\}"
B64_RE = re.compile(rb"[A-Za-z0-9+/=_-]{16,}")
ENCODINGS = ("utf-8", "utf-16-le", "utf-16-be")
DEFAULT_MAX_SIZE = 64 * 1024 * 1024


def _text_hits(source, encoding, text, pattern):
    return [{"source": source, "encoding": encoding, "match": m.group(0)}
            for m in pattern.finditer(text)]


def scan_blob(source, data, pattern, max_size):
    """Return hits for one blob: three text encodings plus base64 blobs."""
    if len(data) > max_size:
        return []
    hits = []
    for enc in ENCODINGS:
        try:
            text = data.decode(enc)
        except UnicodeDecodeError:
            text = data.decode(enc, errors="ignore")
        hits.extend(_text_hits(source, enc, text, pattern))
    for blob in B64_RE.findall(data):
        padded = blob.replace(b"-", b"+").replace(b"_", b"/")
        padded += b"=" * (-len(padded) % 4)
        try:
            decoded = base64.b64decode(padded, validate=False)
        except (binascii.Error, ValueError):
            continue
        try:
            text = decoded.decode("utf-8")
        except UnicodeDecodeError:
            continue
        hits.extend(_text_hits(source, "base64", text, pattern))
    return hits


def scan_zip(path, pattern, max_size):
    hits = []
    with zipfile.ZipFile(path) as z:
        if z.comment:
            hits.extend(scan_blob("<zip-comment>", z.comment, pattern,
                                  max_size))
        for info in z.infolist():
            if info.is_dir() or info.file_size > max_size:
                continue
            try:
                with z.open(info) as fh:
                    data = fh.read(max_size + 1)
            except (RuntimeError, zipfile.BadZipFile, OSError):
                continue
            if len(data) > max_size:
                continue
            hits.extend(scan_blob(info.filename, data, pattern, max_size))
    return hits


def scan_path(path, pattern, max_size):
    """Return (files_scanned, hits) for a file or a directory tree."""
    files = [path] if path.is_file() else sorted(
        p for p in path.rglob("*") if p.is_file())
    hits, scanned = [], 0
    for f in files:
        scanned += 1
        try:
            if zipfile.is_zipfile(f):
                hits.extend(scan_zip(f, pattern, max_size))
            else:
                if f.stat().st_size > max_size:
                    continue
                with open(f, "rb") as fh:
                    data = fh.read(max_size + 1)
                hits.extend(scan_blob(str(f), data, pattern, max_size))
        except OSError as exc:
            print("[!] skip %s: %s" % (f, exc), file=sys.stderr)
    seen, unique = set(), []
    for h in hits:
        key = (h["source"], h["encoding"], h["match"])
        if key not in seen:
            seen.add(key)
            unique.append(h)
    return scanned, unique


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Scan files/archives for flag-shaped strings.")
    ap.add_argument("path", help="file, archive or directory to scan")
    ap.add_argument("--pattern", default=DEFAULT_PATTERN,
                    help="regex to search for (default: flag-shaped)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--max-size", type=int, default=DEFAULT_MAX_SIZE,
                    help="skip blobs larger than this many bytes")
    a = ap.parse_args(argv)

    target = Path(a.path)
    if not target.exists():
        print("[!] not found: %s" % target, file=sys.stderr)
        return 2
    try:
        pattern = re.compile(a.pattern)
    except re.error as exc:
        print("[!] bad --pattern: %s" % exc, file=sys.stderr)
        return 2

    scanned, hits = scan_path(target, pattern, a.max_size)
    if a.json:
        print(json.dumps({"scanned": scanned, "hits": hits}))
    else:
        print("[i] scanned %d file(s), %d hit(s)" % (scanned, len(hits)))
        for h in hits:
            print("%s [%s] %s" % (h["source"], h["encoding"], h["match"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
