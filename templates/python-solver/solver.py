#!/usr/bin/env python3
"""solver.py - stdlib-only solver skeleton (copy into the challenge folder).

Fill in solve(). Keep it rerunnable: read the input, derive the answer,
print evidence. This template never submits anything and never stores flags.

Usage:
    python solver.py input.bin --dry-run
    python solver.py input.bin --timeout 10 --delay 1
"""
import argparse
import sys
import time
from pathlib import Path


def parse_args(argv=None):
    ap = argparse.ArgumentParser(
        description="Solver skeleton: read the artifact, derive, print evidence.")
    ap.add_argument("input", help="challenge file, capture or artifact")
    ap.add_argument("--dry-run", action="store_true",
                    help="read and describe the input only, do not solve")
    ap.add_argument("--timeout", type=float, default=60.0,
                    help="wall-clock budget in seconds (default 60)")
    ap.add_argument("--delay", type=float, default=0.0,
                    help="seconds to wait between actions against a live target")
    ap.add_argument("--verbose", action="store_true")
    return ap.parse_args(argv)


def solve(data: bytes, deadline=None) -> bytes:
    """Challenge transform goes here. Return the candidate plaintext.

    `deadline` is a time.monotonic() value; raise TimeoutError when passed.
    """
    # Example: single-byte XOR brute force.
    for key in range(256):
        if deadline is not None and time.monotonic() > deadline:
            raise TimeoutError("solve deadline exceeded")
        out = bytes(b ^ key for b in data)
        if b"{" in out and out.isascii() and all(32 <= c < 127 or c in b"\r\n" for c in out):
            return out
    return data


def main(argv=None):
    a = parse_args(argv)
    path = Path(a.input)
    if not path.exists():
        print("[!] input not found: %s" % path, file=sys.stderr)
        return 2
    data = path.read_bytes()
    if a.dry_run:
        print("[dry-run] read %d bytes from %s; not solving"
              % (len(data), path))
        print("[dry-run] first bytes: %r" % data[:32])
        return 0

    start = time.monotonic()
    try:
        result = solve(data, deadline=start + a.timeout)
    except TimeoutError:
        print("[!] exceeded --timeout %.1fs" % a.timeout, file=sys.stderr)
        return 3
    elapsed = time.monotonic() - start
    if elapsed > a.timeout:
        print("[!] exceeded --timeout %.1fs (took %.1fs)"
              % (a.timeout, elapsed), file=sys.stderr)
        return 3
    if a.delay:
        time.sleep(a.delay)
    print("[ok] solved in %.2fs" % elapsed)
    print(result.decode("utf-8", "replace"))
    print("[i] verify the format, then submit it yourself - never auto-submit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
