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
| Flutter APK (`libapp.so` + `assets/**.bin` DPK2) | `blutter`/`reFlutter` -> [[references/playbooks/ctf/mobile\|references/playbooks/ctf/mobile.md]] |
| Python packaged (PyInstaller) | `pyinstxtractor` + `decompyle3` |
| anti-debug | patch the `ptrace` check / use `LD_PRELOAD` |
| flag is built from input | write a solver that reverses the transform |
| key format + no useful strings | state machine: dump the DFA transition table, DFS the accepting path |
| custom VM bytecode + runner | map the dispatch loop, write a disassembler, invert the checks |
| JIT/MBA soup in a stripped ELF | simplify symbolically (z3), solve the linear system mod 2^32 |

## Commands

```bash
file ./chall && strings -n 6 ./chall | grep -iE 'flag|pass|correct|cspp'
python ${SKILL_DIR}/tools/strings.py ./chall -p 'flag|pass|cspp'
rabin2 -I ./chall          # checksec without gdb
r2 -A ./chall -q -c 'afl~main; pdf @ main'
```

Windows: an ELF cannot run -> static analysis with `pyelftools`, or move it to WSL/Docker for dynamic work.

## Lessons

- [[references/lessons/2026-stdio-quals|references/lessons/2026-stdio-quals.md]] (Flutter APK, git history leak)
- [[references/lessons/2026-cspp|references/lessons/2026-cspp.md]] (codec chain / pattern)

## Auto Lessons

- Custom VM bytecode -> recover the opcode table from the interpreter dispatcher, write a disassembler/emulator, and trace the check; if the check is a chain of invertible rounds, invert from the target constants instead of brute-forcing, then forward-check and confirm against the real binary
- A stripped ELF decodes an in-memory JIT blob and gates the input on MBA equations -> decode the blob statically, verify its embedded checksum, disassemble, then symbolically emulate the instruction stream with z3 over the input bytes instead of hand-simplifying each MBA identity
- MBA-obfuscated checks -> decode any XOR/LCG-obfuscated blob statically, verify with the program own checksum, disassemble, then emulate symbolically with z3 (one BitVec per input byte, cmp+jne pairs as equalities, printable constraint) instead of brute-forcing
- Anti-debug (ptrace TRACEME / TracerPid check) seen in strings -> prefer pure static analysis when the check is self-contained; anti-debug hints at what the binary protects and dynamic tracing can be skipped entirely
- Table-driven FSM validator -> dump the transition table from .rodata (0xff = reject), model next_state = table[state*256+char], and DFS over the documented input format instead of brute-forcing; a unique accepted string confirms the model
- Validator error messages that leak internal terms (e.g. transition state) -> treat them as architecture hints during triage and pick the cheapest static path before any dynamic run
