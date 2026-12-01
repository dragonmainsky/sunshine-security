# OS-Aware Commands

Check the OS before every task: `python ${SKILL_DIR}/scripts/tool_manager.py --os`

## Three rules

1. **Windows:** use PowerShell syntax or Python. Never use bash built-ins (`grep -Eo`, `export`, `cat | grep`, `&&`).
2. **Linux/macOS:** GNU coreutils / normal Bash.
3. **Unsure, or a command longer than 1 line -> write `exploit.py` / `solve.py` and run it** (same result on every OS).

## Matrix

| Task | Linux / WSL | Windows (PowerShell) | Python fallback (all OS) |
|---|---|---|---|
| strings | `strings f \| grep -i flag` | `Select-String -Pattern flag f` | `python ${SKILL_DIR}/tools/strings.py f -p "cspp\|flag"` |
| hexdump / magic | `xxd -p f` / `hexdump -C f` | `Format-Hex f` | `python -c "print(open('f','rb').read(64).hex(' '))"` |
| grep | `grep -rEi "pat" .` | `Select-String -Path * -Pattern "pat"` | `python -c "import re,sys;..."` |
| http | `curl -s -X POST -d 'a=1' URL` | `curl.exe -s ...` | `python -c "import requests;print(requests.post(U,data={'a':1}).text)"` |
| socket | `nc host port` | `Test-NetConnection host -Port p` | `python -c "import socket;s=socket.create_connection((h,p));print(s.recv(4096))"` |
| hash | `sha256sum f` | `Get-FileHash -Algorithm SHA256 f` | `python -c "import hashlib;print(hashlib.sha256(open('f','rb').read()).hexdigest())"` |
| nested archive | `unzip` / `tar` | `Expand-Archive` / 7z | `python ${SKILL_DIR}/scripts/unzip_recursive.py nested.zip` |
| ELF runtime | run directly | cannot run -> WSL / Docker / static analysis | `pyelftools` reads the header |

## Windows notes

- PowerShell 5 has no `&&` -> use `;` or run commands separately
- Nested quotes in `python -c` break easily -> write a `.py` file instead
- Always quote paths containing spaces
- `strings`, `binwalk`, `tshark` are not present by default -> `tool_manager.py install strings-py` or use the Python fallback
