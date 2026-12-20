#!/usr/bin/env bash
set -euo pipefail

SKILL_NAME="sunshine-security"
DEFAULT_ZIP="https://github.com/dragonmainsky/sunshine-security/archive/refs/heads/main.zip"
SOURCE=""
DEST=""
REFERENCE_SOURCE=""
ALL=0
YES=0
NO_REQUESTS=0
DRY_RUN=0
KEEP_LEGACY=0
TMP_DIRS=()
PY=""
BACKUP_ROOT="${CTF_BACKUP_DIR:-$HOME/.sunshine-security/backups}"

OBSOLETE=(
    "scripts/ctfd_common.py"
    "scripts/fetch_ctf.py"
    "scripts/submit_flag.py"
    "references/TRAINING.md"
    "scripts/check_training_links.py"
)

log() { printf '[install] %s\n' "$*" >&2; }
die() { printf '[FAIL] %s\n' "$*" >&2; exit 1; }

usage() {
    cat >&2 <<'EOF'
Usage: install.sh [options]

  --source PATH    skill folder or .zip (default: download main.zip)
  --dest PATH      install root (default: detected agent skills dirs)
  --reference-source PATH  optional docs-only private reference to import
  --keep-legacy   allow an existing ctf-skill-by-sunshine to coexist
  --all            install to all default agent dirs
  --yes            assume yes (including optional requests install)
  --no-requests    skip the optional requests check
  --dry-run        print actions, change nothing
  -h, --help       show this help
EOF
}

cleanup() {
    if [ "${#TMP_DIRS[@]}" -gt 0 ]; then
        rm -rf "${TMP_DIRS[@]}"
    fi
}
trap cleanup EXIT

new_tmp() {
    local dir
    dir="$(mktemp -d)"
    TMP_DIRS+=("$dir")
    printf '%s\n' "$dir"
}

detect_python() {
    local candidate
    for candidate in python3 python; do
        if command -v "$candidate" >/dev/null 2>&1; then
            if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
                PY="$candidate"
                return 0
            fi
        fi
    done
    return 1
}

download() {
    local url="$1" out="$2"
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$url" -o "$out"
    else
        "$PY" -c 'import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])' "$url" "$out"
    fi
}

unzip_to() {
    local archive="$1" dest="$2"
    if command -v unzip >/dev/null 2>&1; then
        unzip -q "$archive" -d "$dest"
    else
        "$PY" -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$archive" "$dest"
    fi
}

check_source() {
    local dir="$1" skill_ver ctf_ver
    [ -f "$dir/SKILL.md" ] || die "source has no SKILL.md: $dir"
    [ -f "$dir/scripts/ctf.py" ] || die "source is missing scripts/ctf.py: $dir"
    skill_ver="$("$PY" -c 'import re,sys; text=open(sys.argv[1], encoding="utf-8").read(); m=re.search(r"(?m)^\s*version:\s*\"?(\d+\.\d+\.\d+)\"?\s*$", text); print(m.group(1) if m else "")' "$dir/SKILL.md")"
    ctf_ver="$("$PY" -c 'import re,sys; text=open(sys.argv[1], encoding="utf-8").read(); m=re.search(r"(?m)^VERSION = \"(\d+\.\d+\.\d+)\"\s*$", text); print(m.group(1) if m else "")' "$dir/scripts/ctf.py")"
    [ -n "$skill_ver" ] || die "source SKILL.md has no semver version: $dir"
    [ -n "$ctf_ver" ] || die "source scripts/ctf.py has no semver VERSION: $dir"
    [ "$skill_ver" = "$ctf_ver" ] || die "source version mismatch (SKILL.md $skill_ver vs ctf.py $ctf_ver): $dir"
}

resolve_source() {
    local src="$1" tmp expanded hit
    if [ -z "$src" ]; then
        tmp="$(new_tmp)"
        src="$tmp/main.zip"
        log "downloading $DEFAULT_ZIP"
        download "$DEFAULT_ZIP" "$src"
    fi

    if [ -f "$src" ]; then
        case "$src" in
            *.zip) ;;
            *) die "source is not a zip or folder: $src" ;;
        esac
        tmp="$(new_tmp)"
        expanded="$tmp/expanded"
        log "expanding $src"
        unzip_to "$src" "$expanded"
        hit="$(find "$expanded" -name SKILL.md -type f -print | head -n 1 || true)"
        [ -n "$hit" ] || die "SKILL.md not found in $src"
        check_source "$(dirname "$hit")"
        (cd "$(dirname "$hit")" && pwd)
        return 0
    fi

    [ -d "$src" ] || die "source not found: $src"
    check_source "$src"
    (cd "$src" && pwd)
}

copy_tree() {
    local src="$1" dst="$2" item name
    mkdir -p "$dst"
    for item in "$src"/* "$src"/.[!.]*; do
        [ -e "$item" ] || continue
        name="${item##*/}"
        case "$name" in
            .git|.superpowers|tests|docs|__pycache__) continue ;;
        esac
        cp -R "$item" "$dst/"
    done
    find "$dst" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
    find "$dst" -type f -name '*.pyc' -delete 2>/dev/null || true
    rm -rf "$dst/rust/sunshine-tool/target" "$dst/templates/rust-solver/target"
}

while [ $# -gt 0 ]; do
    case "$1" in
        --source)
            [ $# -ge 2 ] || die "--source needs a value"
            SOURCE="$2"; shift 2 ;;
        --source=*)
            SOURCE="${1#*=}"; shift ;;
        --dest)
            [ $# -ge 2 ] || die "--dest needs a value"
            DEST="$2"; shift 2 ;;
        --dest=*)
            DEST="${1#*=}"; shift ;;
        --reference-source)
            [ $# -ge 2 ] || die "--reference-source needs a value"
            REFERENCE_SOURCE="$2"; shift 2 ;;
        --reference-source=*)
            REFERENCE_SOURCE="${1#*=}"; shift ;;
        --keep-legacy)
            KEEP_LEGACY=1; shift ;;
        --all)
            ALL=1; shift ;;
        --yes)
            YES=1; shift ;;
        --no-requests)
            NO_REQUESTS=1; shift ;;
        --dry-run)
            DRY_RUN=1; shift ;;
        -h|--help)
            usage; exit 0 ;;
        *)
            usage; die "unknown option: $1" ;;
    esac
done

detect_python || die "Python 3.10+ not found"

SOURCE_DIR="$(resolve_source "$SOURCE")"
log "source: $SOURCE_DIR"

OPENCODE_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills"
CLAUDE_DIR="$HOME/.claude/skills"
PROJECT_DIR="$(pwd)/.opencode/skills"

if [ -n "$DEST" ]; then
    TARGETS=("$DEST")
elif [ "$ALL" = 1 ]; then
    TARGETS=("$OPENCODE_DIR" "$CLAUDE_DIR" "$PROJECT_DIR")
else
    TARGETS=()
    for dir in "$OPENCODE_DIR" "$CLAUDE_DIR" "$PROJECT_DIR"; do
        if [ -d "$dir" ]; then
            TARGETS+=("$dir")
        fi
    done
    if [ "${#TARGETS[@]}" -eq 0 ]; then
        TARGETS=("$OPENCODE_DIR")
    fi
fi

for target in "${TARGETS[@]}"; do
    installed="$target/$SKILL_NAME"
    backup=""
    if [ -e "$target/ctf-skill-by-sunshine" ]; then
        if [ "$KEEP_LEGACY" = 1 ]; then
            log "legacy ctf-skill-by-sunshine kept (--keep-legacy): $target/ctf-skill-by-sunshine"
        else
            die "legacy ctf-skill-by-sunshine detected: duplicate triggers; remove it or use --keep-legacy"
        fi
    fi

    if [ "$DRY_RUN" = 1 ]; then
        log "DRY: create $target"
        if [ -e "$installed" ]; then
            log "DRY: backup $installed -> $BACKUP_ROOT"
        fi
        if [ -d "$installed/references/lessons/auto" ]; then
            log "DRY: preserve references/lessons/auto"
        fi
        log "DRY: install $installed"
        continue
    fi

    mkdir -p "$target"
    if [ -e "$installed" ]; then
        stamp="$(date +%Y%m%d-%H%M%S)"
        mkdir -p "$BACKUP_ROOT"
        backup="$BACKUP_ROOT/$SKILL_NAME-$stamp"
        i=1
        while [ -e "$backup" ]; do
            backup="$BACKUP_ROOT/$SKILL_NAME-$stamp-$i"
            i=$((i + 1))
        done
        log "backup $installed -> $backup"
        mv "$installed" "$backup"
    fi

    log "installing $installed"
    copy_tree "$SOURCE_DIR" "$installed"
    if [ -n "$backup" ] && [ -d "$backup/references/lessons/auto" ]; then
        merge_script="$installed/scripts/merge_auto_lessons.py"
        if [ -f "$merge_script" ] && "$PY" "$merge_script" \
            "$backup/references/lessons/auto" \
            "$installed/references/lessons/auto"; then
            log "auto lessons preserved from previous install"
        else
            log "auto lessons merge failed (backup kept at $backup)"
        fi
    fi

    for rel in "${OBSOLETE[@]}"; do
        if [ -e "$installed/$rel" ]; then
            rm -f "$installed/$rel"
            log "removed obsolete $rel"
        fi
    done

    if [ "$NO_REQUESTS" = 0 ]; then
        if "$PY" -c 'import requests' >/dev/null 2>&1; then
            log "requests: installed"
        else
            do_install=0
            if [ "$YES" = 1 ]; then
                do_install=1
            elif [ -t 0 ]; then
                printf 'requests is missing. Install it with pip --user? (y/N) ' >&2
                answer=""
                read -r answer || true
                case "$answer" in
                    y|Y|yes|YES) do_install=1 ;;
                esac
            fi
            if [ "$do_install" = 1 ]; then
                log "installing requests (pip --user)"
                "$PY" -m pip install --user requests
            else
                log "requests missing (optional): python -m pip install --user requests"
            fi
        fi
    fi

    log "running doctor"
    if ! "$PY" "$installed/scripts/ctf.py" doctor; then
        log "doctor reported a problem (review the checks above)"
    fi

    if [ -n "$REFERENCE_SOURCE" ]; then
        log "importing private reference"
        if ! "$PY" "$installed/scripts/ctf.py" library import --source "$REFERENCE_SOURCE"; then
            log "reference import failed"
        fi
    fi
done

if [ "$DRY_RUN" = 1 ]; then
    log "dry run complete; nothing changed"
else
    log "ready: type sunshine_CTF in your agent"
fi
