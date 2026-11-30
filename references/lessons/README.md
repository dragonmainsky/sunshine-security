# Lessons — schema และกฎการเก็บ

Lesson คือ heuristic ที่ใช้ซ้ำได้ ไม่ใช่เรื่องเล่า. บทเรียนใหม่อยู่ในคลังเท่านั้น — ห้ามยัดกลับเข้า `SKILL.md` หรือ playbook อัตโนมัติ.

## คลัง 3 ระดับ

| ที่เก็บ | ใช้เมื่อ |
|---|---|
| `references/lessons/` | ตัวอย่างที่ติดมากับสกิล (อ่านอย่างเดียว) |
| `~/.ctf-skill/lessons/YYYY-MM.md` | คลังส่วนตัว (default; รอดจากการอัปเดต) |
| `./ctf-notes/lessons.md` | โน้ตโปรเจกต์ที่แชร์ได้ (`--project`) |

บันทึกผ่านประตูเดียว (ถามผู้ใช้ก่อนทุกครั้ง):

```bash
python ${SKILL_DIR}/scripts/ctf.py learn --text "Trigger -> Action" --source "event/ข้อ"
python ${SKILL_DIR}/scripts/ctf.py learn --text "..." --project
python ${SKILL_DIR}/scripts/ctf.py learn --list [--search TEXT]
```

## กฎ

1. 1 entry = 1 บรรทัด: `- YYYY-MM-DD | Trigger -> Action (evidence: event/ข้อ)`
2. ต้องมี **observable trigger** (เห็นอะไรถึงใช้) ไม่ใช่ "ระวังเรื่อง X"
3. ห้ามใส่ flag จริง, credential (password/token/secret), private key/cloud key, อีเมล, IP ที่ไม่ใช่ loopback หรือ PII — `ctf.py learn` ตรวจและปฏิเสธให้
4. ถ้ามีเทคนิคซ้ำของเดิม -> **รวมเข้า entry เดิม** ไม่เพิ่มบรรทัดใหม่ (ตัวบันทึก dedupe ให้)
5. playbook อ้างไฟล์นี้แค่ระดับไฟล์ + 1-line digest; รายละเอียดอ่านเมื่อจนไอเดียแล้วเท่านั้น

## เพิ่มตัวอย่างใหม่ที่ติดมากับสกิล

สร้าง `references/lessons/YYYY-event.md` แล้วเพิ่ม 1 บรรทัดใน playbook ที่เกี่ยวข้อง:

```markdown
- `references/lessons/2027-xxx.md` (คำสั้น ๆ ว่ามีอะไร)
```

ห้ามแก้ `SKILL.md` เพื่อเพิ่ม lesson.
