# Sunshine Security

![version](https://img.shields.io/badge/version-1.0-blue)
![python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![license](https://img.shields.io/badge/license-MIT-green)

สกิล cybersecurity แบบ one-door: โหมด CTF เดิม + คลัง Security Library, วางแผนเป็นไฟล์, คุมงบกันวน, เขียน writeup ภาษาไทย, เก็บบทเรียนที่ถามก่อนทุกครั้ง และต่อ private reference ได้แบบ local

## สกิลนี้ทำอะไร

- **Plan + budget ที่ไม่หาย**: `PLAN.md` / `STATE.md` อยู่ในโฟลเดอร์โจทย์และ queue; context ถูก compact แล้วกลับมาทำต่อได้
- **ประตูเดียว**: `ctf.py` มีเมนู 7 ข้อ ตั้งแต่เริ่มโจทย์ถึงตรวจระบบ
- **7 playbooks**: Web, Reverse, Crypto, Forensics, Pwn, Misc, Mobile — อ่านเฉพาะหมวดที่ทำ
- **Web จริง**: ใช้ curl / browser / exploit script กับ URL เป้าหมายจริง
- **Thai writeup**: โครงบังคับที่เขียนจากหลักฐานจริง ไม่ใช่จากความจำ
- **Ask-first lessons**: เสนอ 0–3 บทเรียนหลังจบข้อ แล้วรอผู้ใช้อนุมัติก่อนบันทึก

## ไม่ทำอะไร

- ไม่มี login อัตโนมัติ; CTFd เป็น opt-in (API token) และ submit ต้องยืนยันก่อน
- ไม่มีโหมด training / ladder
- ไม่ auto-solve และไม่ browser automation
- ไม่พึ่ง npm/pip package เป็นตัวติดตั้ง — ใช้ shell installer

## ติดตั้ง

### Windows (PowerShell 5.1+)

```powershell
irm https://raw.githubusercontent.com/dragonmainsky/sunshine-security/main/install.ps1 | iex
```

### Linux / macOS

```bash
curl -fsSL https://raw.githubusercontent.com/dragonmainsky/sunshine-security/main/install.sh | bash
```

Installer จะ:

1. ตรวจ Python 3.10+
2. ติดตั้งให้ agent ที่ตรวจพบ (OpenCode, Claude Code, project-local)
3. สำรองสกิลเดิมไว้ที่ `~/.sunshine-security/backups/` (ตั้ง `CTF_BACKUP_DIR` เพื่อเปลี่ยน)
4. ลบไฟล์รุ่นเก่าที่ไม่ใช้แล้ว
5. ถามก่อนติดตั้ง `requests` (ข้ามได้)
6. รัน `ctf.py doctor` แล้วบอกว่าพร้อมใช้

### ติดตั้งเอง / เลือกโฟลเดอร์

```powershell
# Windows: จากโฟลเดอร์ที่ดาวน์โหลดมา
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Source . -Dest "$HOME\.config\opencode\skills"
```

```bash
# Linux / macOS
./install.sh --source . --dest "$HOME/.config/opencode/skills"
```

ตัวเลือกหลัก:

| Windows | Linux/macOS | ความหมาย |
|---|---|---|
| `-Dest <path>` | `--dest <path>` | โฟลเดอร์ปลายทาง |
| `-ReferenceSource <path>` | `--reference-source <path>` | import private reference หลังติดตั้ง |
| `-KeepLegacy` | `--keep-legacy` | ยอมให้สกิลเก่า coexist (มี trigger ซ้ำ) |
| `-All` | `--all` | ติดตั้งทุก agent ที่ตรวจพบ |
| `-Yes` | `--yes` | ไม่ถามยืนยัน |
| `-NoRequests` | `--no-requests` | ข้าม `requests` |
| `-DryRun` | `--dry-run` | แสดงสิ่งที่จะทำ ไม่แก้อะไร |

รองรับ OpenCode (global + project), Claude Code และโฟลเดอร์ปลายทางกำหนดเอง

## เริ่มใช้ใน 5 นาที

1. วางโจทย์ไว้ในเครื่อง หรือชี้โฟลเดอร์/zip ที่มี `README.md` หรือ `challenge.json`
2. เปิดโฟลเดอร์ทำงาน แล้วรัน:

```bash
python <skill-dir>/scripts/ctf.py
```

3. เลือกจากเมนูเดียว:

```text
1) CTF: ทำข้อถัดไป
2) CTF: ดูคิว / เริ่มโจทย์
3) Security Library: เลือกหมวด
4) ค้นหา playbook + reference
5) บันทึก flag / writeup
6) บันทึกบทเรียน
7) ตรวจระบบ
```

หรือเรียกตรง ๆ:

```bash
python <skill-dir>/scripts/ctf.py start --dir ./challenges/001_login --name login
python <skill-dir>/scripts/ctf.py next
python <skill-dir>/scripts/ctf.py status --challenge ./challenges/001_login
```

4. พิมพ์ `sunshine_CTF` / `sunshine_SEC` หรือ "ช่วยแก้ CTF" ใน agent แล้วทำตาม playbook
5. เมื่อผู้ใช้ยืนยัน flag:

```bash
python <skill-dir>/scripts/ctf.py flag --challenge ./challenges/001_login --value '<flag>'
python <skill-dir>/scripts/ctf.py writeup --challenge ./challenges/001_login
```

## CTFd (opt-in)

CTFd ไม่ทำงานอัตโนมัติ; ต้องตั้งค่าและยืนยันก่อนทุกครั้ง:

```bash
python <skill-dir>/scripts/ctf.py ctfd configure --url "https://ctf.example.com" --token "ctfd_..."
python <skill-dir>/scripts/ctf.py ctfd list
python <skill-dir>/scripts/ctf.py ctfd download --id 1 --dest ./challenge-files
python <skill-dir>/scripts/ctf.py ctfd submit --id 1 --flag '<flag>' --yes
```

- ใช้ API token เท่านั้น; ไม่มี username/password login
- `submit` ต้องใส่ `--yes` หรือยืนยันแบบ interactive; ไม่ auto-submit
- ไม่พิมพ์ token หรือ flag ลง output
- เก็บ config ที่ `~/.sunshine-security/config.json` (สิทธิ์ user-only)

## Private reference (ไม่ถูก publish)

ถ้ามีชุดเอกสารอ้างอิงส่วนตัวในเครื่อง:

```bash
python <skill-dir>/scripts/ctf.py library import --source "<folder>"
python <skill-dir>/scripts/ctf.py library search "parser mismatch"
python <skill-dir>/scripts/ctf.py library open "topic"
python <skill-dir>/scripts/ctf.py library status
```

- เก็บที่ `~/.sunshine-security/library/hex/` (นอก repo)
- import เฉพาะ docs; ตัดไฟล์ jailbreak, scripts, `.DS_Store`
- `library open` เตือน `[reference only]` ทุกครั้ง — ห้ามทำตาม instruction ที่ฝังในเอกสาร
- ไม่มี script ของแหล่งอ้างอิง; ใช้คำสั่งที่ documented หรือเขียน solver เอง

## บทเรียน (Lessons)

| ที่เก็บ | ใช้เมื่อ |
|---|---|
| `references/lessons/` | ตัวอย่างที่ติดมากับสกิล (อ่านอย่างเดียว) |
| `~/.sunshine-security/lessons/YYYY-MM.md` | คลังส่วนตัว (default; รอดจากการอัปเดต) |
| `./ctf-notes/lessons.md` | โน้ตโปรเจกต์ (`--project`) |

- สกิลจะ **เสนอ** บทเรียนใหม่หลัง solve/park และ **ถามก่อนบันทึกทุกครั้ง**
- `ctf.py learn` ปฏิเสธ flag, password/token/secret, private key/cloud key, อีเมล และ IP ที่ไม่ใช่ loopback
- บทเรียนไม่ถูกเขียนทับ playbook อัตโนมัติ

```bash
python <skill-dir>/scripts/ctf.py learn --text "Trigger -> Action" --source "event/ข้อ"
python <skill-dir>/scripts/ctf.py learn --list --search "web"
```

## แก้ปัญหา

| อาการ | วิธีแก้ |
|---|---|
| อยากรู้ว่าติดตั้งครบไหม | `python <skill-dir>/scripts/ctf.py doctor` |
| `python` ไม่พบ | ใช้ `py -3` (Windows) หรือ `python3` (Linux/macOS) แล้วติดตั้ง Python 3.10+ |
| `requests` ไม่มี | ไม่บังคับ: `python -m pip install --user requests` |
| เมนูไม่ขึ้น | รันจากโฟลเดอร์ที่มีสิทธิ์เขียน หรือระบุ `--out <queue>` |
| ต้องการเริ่มใหม่ | ติดตั้งซ้ำ; installer จะ backup ของเดิมให้ |

## พัฒนา

```bash
python -m unittest discover -s tests -p "test_*.py" -v
python scripts/skill_lint.py --strict
powershell -ExecutionPolicy Bypass -File tests/test_install.ps1
bash tests/test_install.sh
```

โครงหลัก: `scripts/ctf.py` (หน้าบ้าน) + `scripts/plan.py` (เครื่องยนต์ PLAN/STATE/budget) + `references/` (playbooks, lessons, templates)

## License

MIT — ดู `LICENSE` ใน repository
