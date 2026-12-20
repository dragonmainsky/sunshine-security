#!/usr/bin/env python3
"""stego_carve.py - appended-data detection, carving and ZIP triage.

A file can lie about where it ends: PNG stops at IEND, JPEG at EOI, while a
ZIP reader parses backwards from the end-of-central-directory and happily
reads a ZIP glued after an image. This tool finds that trailer, carves it,
repairs a zeroed ZIP header and triages the entries inside.

Zero dependencies, read-only except for the explicit output paths.

Usage:
    python scripts/stego_carve.py scan badge.png --json
    python scripts/stego_carve.py carve badge.png carved.zip
    python scripts/stego_carve.py repair broken.zip fixed.zip
    python scripts/stego_carve.py list nested.zip --min-size 50 --grep flag
    python scripts/stego_carve.py extract nested.zip ./out --content-regex 'flag\\{'
"""
import argparse
import json
import re
import struct
import sys
import zipfile
from pathlib import Path, PurePosixPath

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8"
MAGICS = (
    (b"PK\x03\x04", "zip"),
    (b"PK\x05\x06", "zip-empty"),
    (b"7z\xbc\xaf\x27\x1c", "7z"),
    (b"Rar!\x1a\x07", "rar"),
    (b"\x1f\x8b", "gzip"),
    (b"BZh", "bzip2"),
    (b"\xfd7zXZ", "xz"),
    (b"\x78\x9c", "zlib"),
    (b"\x78\xda", "zlib"),
    (b"\x7fELF", "elf"),
    (b"%PDF", "pdf"),
)
ZIP_HEADER = b"PK\x03\x04"


def magic_name(data):
    for magic, name in MAGICS:
        if data.startswith(magic):
            return name
    return "unknown" if data else "none"


def png_end(data):
    """Return the offset just past IEND, or None if the stream is broken."""
    if not data.startswith(PNG_MAGIC):
        return None
    off = len(PNG_MAGIC)
    while off + 12 <= len(data):
        length = struct.unpack(">I", data[off:off + 4])[0]
        kind = data[off + 4:off + 8]
        off += 12 + length
        if kind == b"IEND":
            return off if off <= len(data) else None
    return None


def jpeg_end(data):
    """Return the offset just past the EOI that starts a trailer, if any."""
    if not data.startswith(JPEG_MAGIC):
        return None
    candidates = []
    pos = data.find(b"\xff\xd9")
    while pos != -1:
        candidates.append(pos + 2)
        pos = data.find(b"\xff\xd9", pos + 2)
    for end in candidates:
        if magic_name(data[end:]) not in ("none", "unknown"):
            return end
    return candidates[-1] if candidates else None


def scan(path):
    data = path.read_bytes()
    if data.startswith(PNG_MAGIC):
        fmt, end = "png", png_end(data)
    elif data.startswith(JPEG_MAGIC):
        fmt, end = "jpeg", jpeg_end(data)
    else:
        fmt, end = "unknown", None
    if end is None:
        end = len(data) if fmt == "unknown" else end
    trailer = data[end:] if end is not None else b""
    return {
        "path": str(path),
        "format": fmt,
        "logical_size": end if end is not None else len(data),
        "file_size": len(data),
        "trailer_size": len(trailer),
        "magic": magic_name(trailer),
    }, trailer


def safe_parts(name):
    """Return archive path parts, or None when the entry escapes the root."""
    p = PurePosixPath(name.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts:
        return None
    parts = [part for part in p.parts if part not in ("", ".")]
    # Reject Windows drive-relative names like C:evil.txt.
    if not parts or any(":" in part for part in parts):
        return None
    return parts


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Find, carve and triage data appended to files.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("scan", help="report the logical end and trailer")
    p.add_argument("file")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("carve", help="write the trailer to a new file")
    p.add_argument("file")
    p.add_argument("out")

    p = sub.add_parser("repair", help="restore a zeroed ZIP local header")
    p.add_argument("file")
    p.add_argument("out")

    p = sub.add_parser("list", help="list ZIP entries with filters")
    p.add_argument("archive")
    p.add_argument("--min-size", type=int, default=0)
    p.add_argument("--grep", default=None)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("extract", help="extract entries safely")
    p.add_argument("archive")
    p.add_argument("outdir")
    p.add_argument("--content-regex", default=None,
                   help="only extract entries whose bytes match this regex")
    p.add_argument("--max-size", type=int, default=64 * 1024 * 1024,
                   help="skip entries larger than this many bytes")

    a = ap.parse_args(argv)

    if a.cmd == "scan":
        info, _ = scan(Path(a.file))
        if a.json:
            print(json.dumps(info))
        else:
            print("format: %s" % info["format"])
            print("logical end: %d of %d bytes"
                  % (info["logical_size"], info["file_size"]))
            print("trailer: %d bytes, magic: %s"
                  % (info["trailer_size"], info["magic"]))
        return 0

    if a.cmd == "carve":
        _, trailer = scan(Path(a.file))
        if not trailer:
            print("[!] no trailer to carve", file=sys.stderr)
            return 1
        Path(a.out).write_bytes(trailer)
        print("[ok] carved %d bytes -> %s" % (len(trailer), a.out))
        return 0

    if a.cmd == "repair":
        data = bytearray(Path(a.file).read_bytes())
        if len(data) < 4:
            print("[!] file too small", file=sys.stderr)
            return 1
        data[0:4] = ZIP_HEADER
        Path(a.out).write_bytes(bytes(data))
        print("[ok] restored PK\\x03\\x04 header -> %s" % a.out)
        return 0

    archive = Path(a.archive)
    if not zipfile.is_zipfile(archive):
        print("[!] not a ZIP archive: %s" % archive, file=sys.stderr)
        return 1

    if a.cmd == "list":
        with zipfile.ZipFile(archive) as z:
            entries = [{"name": i.filename, "size": i.file_size}
                       for i in z.infolist() if not i.is_dir()
                       and i.file_size >= a.min_size
                       and (a.grep is None or a.grep in i.filename)]
        if a.json:
            print(json.dumps(entries))
        else:
            for e in entries:
                print("%8d  %s" % (e["size"], e["name"]))
        return 0

    if a.cmd == "extract":
        outdir = Path(a.outdir)
        root = outdir.resolve()
        rx = re.compile(a.content_regex.encode()) if a.content_regex else None
        written = skipped = 0
        with zipfile.ZipFile(archive) as z:
            for info in z.infolist():
                if info.is_dir() or info.file_size > a.max_size:
                    continue
                parts = safe_parts(info.filename)
                target = outdir.joinpath(*parts) if parts else None
                if target is None or not target.resolve().is_relative_to(root):
                    print("[!] blocked unsafe path: %s" % info.filename,
                          file=sys.stderr)
                    skipped += 1
                    continue
                with z.open(info) as fh:
                    data = fh.read(a.max_size + 1)
                if len(data) > a.max_size:
                    skipped += 1
                    continue
                if rx is not None and not rx.search(data):
                    skipped += 1
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                written += 1
        print("[ok] extracted %d, skipped %d -> %s"
              % (written, skipped, outdir))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
