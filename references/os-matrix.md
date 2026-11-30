# OS-Aware Commands

ตรวจ OS ก่อนทุกงาน: `python ${SKILL_DIR}/scripts/tool_manager.py --os`

## กฎ 3 ข้อ

1. **Windows:** ใช้ PowerShell syntax หรือ Python. ห้าม bash built-in (`grep -Eo`, `export`, `cat | grep`, `&&`).
2. **Linux/macOS:** GNU coreutils / Bash ปกติ.
3. **ไม่แน่ใจ หรือคำสั่งยาวเกิน 1 บรรทัด -> เขียน `exploit.py` / `solve.py` แล้วรัน** (ทุก OS ได้ผลเหมือนกัน).

## Matrix

| งาน | Linux / WSL | Windows (PowerShell) | Python fallback (ทุก OS) |
|---|---|---|---|
| strings | `strings f \| grep -i flag` | `Select-String -Pattern flag f` | `python ${SKILL_DIR}/tools/strings.py f -p "cspp\|flag"` |
| hexdump / magic | `xxd -p f` / `hexdump -C f` | `Format-Hex f` | `python -c "print(open('f','rb').read(64).hex(' '))"` |
| grep | `grep -rEi "pat" .` | `Select-String -Path * -Pattern "pat"` | `python -c "import re,sys;..."` |
| http | `curl -s -X POST -d 'a=1' URL` | `curl.exe -s ...` | `python -c "import requests;print(requests.post(U,data={'a':1}).text)"` |
| socket | `nc host port` | `Test-NetConnection host -Port p` | `python -c "import socket;s=socket.create_connection((h,p));print(s.recv(4096))"` |
| hash | `sha256sum f` | `Get-FileHash -Algorithm SHA256 f` | `python -c "import hashlib;print(hashlib.sha256(open('f','rb').read()).hexdigest())"` |
| nested archive | `unzip` / `tar` | `Expand-Archive` / 7z | `python ${SKILL_DIR}/scripts/unzip_recursive.py nested.zip` |
| ELF runtime | รันได้เลย | รันไม่ได้ -> WSL / Docker / static analysis | `pyelftools` อ่าน header |

## หมายเหตุ Windows

- PowerShell 5 ไม่มี `&&` -> ใช้ `;` หรือรันแยกคำสั่ง
- quote ซ้อนใน `python -c` พังง่าย -> เขียนไฟล์ `.py` แทน
- path ที่มีช่องว่างต้อง quote เสมอ
- ไม่มี `strings`, `binwalk`, `tshark` โดย default -> `tool_manager.py install strings-py` หรือใช้ Python fallback
