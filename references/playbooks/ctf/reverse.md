# Reverse Engineering

**When:** you have a binary / APK / .NET / JAR / wasm / game asset

## Ladder

1. `file`, `strings -n 6`, hash (compare against past events)
2. `checksec` / `rabin2 -I` -> PIE? NX? canary? stripped?
3. Run it directly to see the prompt/behavior (`ltrace`/`strace` on Linux)
4. Find the comparison: `strcmp`, `memcmp`, `strncmp`, `bcmp`, switch jump table
5. Decompile that function (Ghidra / r2 / IDA) -> derive the transform
6. If the transform is long -> `angr` symbolic, `z3`, or emulate with `unicorn`
7. Dynamic: `frida` hook the compare function / `gdb` breakpoint

## Symptom -> path

| Symptom | Path |
|---|---|
| `UPX!` in strings | `upx -d` |
| Go binary | `go:buildid` -> `redress`/`GoReSym`, look for `main.` |
| .NET | `dnSpy` / `ilspycmd` |
| Java/JAR | `jadx`, `cfr`, `procyon` |
| Flutter APK (`libapp.so` + `assets/**.bin` DPK2) | `blutter`/`reFlutter` -> `references/playbooks/ctf/mobile.md` |
| Python packaged (PyInstaller) | `pyinstxtractor` + `decompyle3` |
| anti-debug | patch the `ptrace` check / use `LD_PRELOAD` |
| flag is built from input | write a solver that reverses the transform |

## Commands

```bash
file ./chall && strings -n 6 ./chall | grep -iE 'flag|pass|correct|cspp'
python ${SKILL_DIR}/tools/strings.py ./chall -p 'flag|pass|cspp'
rabin2 -I ./chall          # checksec without gdb
r2 -A ./chall -q -c 'afl~main; pdf @ main'
```

Windows: an ELF cannot run -> static analysis with `pyelftools`, or move it to WSL/Docker for dynamic work.

## Lessons

- `references/lessons/2026-stdio-quals.md` (Flutter APK, git history leak)
- `references/lessons/2026-cspp.md` (codec chain / pattern)
