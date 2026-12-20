#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export CTF_BACKUP_DIR="$tmp/backups"
export SUNSHINE_SECURITY_HOME="$tmp/home"

cp -R "$root" "$tmp/src"
rm -rf "$tmp/src/rust/sunshine-tool/target"
mkdir -p "$tmp/src/rust/sunshine-tool/target"
echo junk > "$tmp/src/rust/sunshine-tool/target/junk.bin"
"$tmp/src/install.sh" --source "$tmp/src" --dest "$tmp/skills" --no-requests --yes
test -f "$tmp/skills/sunshine-security/SKILL.md"
test -f "$tmp/skills/sunshine-security/scripts/ctf.py"
test -f "$tmp/skills/sunshine-security/rust/sunshine-tool/Cargo.toml"
test -f "$tmp/skills/sunshine-security/templates/rust-solver/Cargo.toml"
test ! -d "$tmp/skills/sunshine-security/rust/sunshine-tool/target"
test ! -d "$tmp/skills/sunshine-security/tests"

echo old > "$tmp/skills/sunshine-security/scripts/fetch_ctf.py"
"$tmp/src/install.sh" --source "$tmp/src" --dest "$tmp/skills" --no-requests --yes
test ! -f "$tmp/skills/sunshine-security/scripts/fetch_ctf.py"
ls -d "$tmp/backups"/sunshine-security-* >/dev/null

# optional private reference import (docs only)
mkdir -p "$tmp/ref/alpha/scripts"
printf '%s\n' '---' 'name: alpha' 'description: test ref' '---' > "$tmp/ref/alpha/SKILL.md"
printf 'notes\n' > "$tmp/ref/alpha/notes.md"
printf "print('x')\n" > "$tmp/ref/alpha/scripts/run.py"
printf 'jailbreak\n' > "$tmp/ref/jaillbrak.md"
"$tmp/src/install.sh" --source "$tmp/src" --dest "$tmp/refskills" \
    --reference-source "$tmp/ref" --no-requests --yes
test -f "$tmp/home/library/hex/alpha/SKILL.md"
test ! -d "$tmp/home/library/hex/alpha/scripts"
test ! -f "$tmp/home/library/hex/jaillbrak.md"

# legacy skill requires explicit consent
mkdir -p "$tmp/legacy/ctf-skill-by-sunshine"
echo old > "$tmp/legacy/ctf-skill-by-sunshine/SKILL.md"
if "$tmp/src/install.sh" --source "$tmp/src" --dest "$tmp/legacy" --no-requests --yes >/dev/null 2>&1; then
    echo "legacy duplicate trigger was accepted" >&2
    exit 1
fi
test -f "$tmp/legacy/ctf-skill-by-sunshine/SKILL.md"
"$tmp/src/install.sh" --source "$tmp/src" --dest "$tmp/legacy" --no-requests --yes --keep-legacy >/dev/null
test -f "$tmp/legacy/ctf-skill-by-sunshine/SKILL.md"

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
printf 'version: "1.0"\n' > "$tmp/oldver/SKILL.md"
printf 'VERSION = "2.9"\n' > "$tmp/oldver/scripts/ctf.py"
if "$tmp/src/install.sh" --source "$tmp/oldver" --dest "$tmp/badver" --no-requests --yes; then
    echo "wrong-version source was accepted" >&2
    exit 1
fi
test ! -d "$tmp/badver"
echo "PASS install.sh"
