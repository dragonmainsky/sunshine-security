#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export CTF_BACKUP_DIR="$tmp/backups"

cp -R "$root" "$tmp/src"
"$tmp/src/install.sh" --source "$tmp/src" --dest "$tmp/skills" --no-requests --yes
test -f "$tmp/skills/ctf-skill-by-sunshine/SKILL.md"
test -f "$tmp/skills/ctf-skill-by-sunshine/scripts/ctf.py"
test ! -d "$tmp/skills/ctf-skill-by-sunshine/tests"

echo old > "$tmp/skills/ctf-skill-by-sunshine/scripts/fetch_ctf.py"
"$tmp/src/install.sh" --source "$tmp/src" --dest "$tmp/skills" --no-requests --yes
test ! -f "$tmp/skills/ctf-skill-by-sunshine/scripts/fetch_ctf.py"
ls -d "$tmp/backups"/ctf-skill-by-sunshine-* >/dev/null

"$tmp/src/install.sh" --source "$tmp/src" --dest "$tmp/dry" --no-requests --yes --dry-run
test ! -d "$tmp/dry"

# an old source without scripts/ctf.py must be rejected
mkdir -p "$tmp/old/scripts"
echo old > "$tmp/old/SKILL.md"
if "$tmp/src/install.sh" --source "$tmp/old" --dest "$tmp/bad" --no-requests --yes; then
    echo "old source was accepted" >&2
    exit 1
fi
test ! -d "$tmp/bad"

# a source with the wrong version must be rejected
mkdir -p "$tmp/oldver/scripts"
printf 'version: "3.0"\n' > "$tmp/oldver/SKILL.md"
printf 'VERSION = "2.9"\n' > "$tmp/oldver/scripts/ctf.py"
if "$tmp/src/install.sh" --source "$tmp/oldver" --dest "$tmp/badver" --no-requests --yes; then
    echo "wrong-version source was accepted" >&2
    exit 1
fi
test ! -d "$tmp/badver"
echo "PASS install.sh"
