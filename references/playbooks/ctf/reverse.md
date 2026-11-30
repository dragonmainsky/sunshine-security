# Reverse Engineering

**When:** ได้ binary / APK / .NET / JAR / wasm / game asset

## Ladder

1. `file`, `strings -n 6`, hash (เทียบกับ event ที่เคยเจอ)
2. `checksec` / `rabin2 -I` -> PIE? NX? canary? stripped?
3. รันตรง ๆ ดู prompt/พฤติกรรม (`ltrace`/`strace` ถ้ามี Linux)
4. หา compare: `strcmp`, `memcmp`, `strncmp`, `bcmp`, switch jump table
5. decompile ฟังก์ชันนั้น (Ghidra / r2 / IDA) -> derive transform
6. ถ้า transform ยาว -> `angr` symbolic, `z3`, หรือ emulate ด้วย `unicorn`
7. dynamic: `frida` hook ฟังก์ชัน compare / `gdb` breakpoint

## อาการ -> ทางไป

| อาการ | ทาง |
|---|---|
| `UPX!` ใน strings | `upx -d` |
| Go binary | `go:buildid` -> `redress`/`GoReSym`, หา `main.` |
| .NET | `dnSpy` / `ilspycmd` |
| Java/JAR | `jadx`, `cfr`, `procyon` |
| Flutter APK (`libapp.so` + `assets/**.bin` DPK2) | `blutter`/`reFlutter` -> `references/playbooks/ctf/mobile.md` |
| Python packaged (PyInstaller) | `pyinstxtractor` + `decompyle3` |
| anti-debug | patch `ptrace` check / ใช้ `LD_PRELOAD` |
| flag ถูก build จาก input | เขียน solver ตาม transform แล้วรันย้อน |

## Commands

```bash
file ./chall && strings -n 6 ./chall | grep -iE 'flag|pass|correct|cspp'
python ${SKILL_DIR}/tools/strings.py ./chall -p 'flag|pass|cspp'
rabin2 -I ./chall          # checksec แบบไม่ต้องมี gdb
r2 -A ./chall -q -c 'afl~main; pdf @ main'
```

Windows: ELF รันไม่ได้ -> static analyze ด้วย `pyelftools`, หรือยกไป WSL/Docker สำหรับ dynamic.

## Lessons

- `references/lessons/2026-stdio-quals.md` (Flutter APK, git history leak)
- `references/lessons/2026-cspp.md` (codec chain / pattern)
