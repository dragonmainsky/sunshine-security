# Thai Writeup Template (Mode 2)

Trigger: ได้ flag แล้ว (ผู้ใช้ยืนยัน/บันทึกแล้ว) หรือผู้ใช้สั่งให้เขียน writeup.
ภาษาไทยเป็นหลัก, ทับศัพท์เทคนิคได้, อธิบาย "ทำไม" ทุกขั้น.

**แหล่งข้อมูล:** เขียนจาก `PLAN.md` (hypothesis + probe log), `exploit.py`, และ output จริง — ไม่ใช่จากความจำ.
ถ้า PLAN.md ครบ จะเขียน writeup ได้โดยไม่ต้องแก้โจทย์ใหม่.

## โครงบังคับ

```markdown
# [ชื่อโจทย์] - [หมวด: Web/Reverse/Crypto/Forensics/Pwn/Misc/Mobile]

**Category:** ...
**Points:** ...
**Event/Platform:** ...
**Author:** ...

#### TL;DR
1-2 ประโยค: ช่องโหว่/จุดอ่อนคืออะไร + แก้อย่างไร สำหรับคนไม่มีเวลาอ่านยาว

#### Challenge Description
> โจทย์ให้อะไรมาบ้าง? ไฟล์ / URL / netcat / hint / เป้าหมายคืออะไร?

#### Recon
สิ่งที่เห็นตอนสำรวจครั้งแรก ก่อนรู้ช่องโหว่: ไฟล์ที่ได้, หน้าเว็บ, source, response แปลก ๆ
- คำสั่ง + ผลลัพธ์ดิบ + ทำไมจุดนี้ถึงน่าสงสัย
- `[screenshot: อธิบายภาพ]`

#### Vulnerability
root cause ไม่ใช่แค่ชื่อช่องโหว่ + โค้ดจำลองถ้ามี

#### Exploitation
1. ทดสอบ ... เพราะ ... คาดว่าจะเจอ ...
```bash
<คำสั่ง>
```
2. ยิง payload ... เพราะ ... ตัด ... ทิ้ง
```http
<request>
```

#### Getting the Flag
คำสั่งสุดท้าย + ค่า flag (เบลอได้ถ้างานยังไม่จบ)

#### Lessons Learned / Fix
- ช่องโหว่นี้เกิดในระบบจริงได้อย่างไร
- production จะแก้อะไร (prepared statement, least privilege, ปิด error, WAF เป็นชั้นเสริม)
- 1-3 ข้อจำไปใช้สนามหน้า

#### Tools Used

#### References
```

## กฎการเขียน

- ทุก code block ระบุภาษา และรันซ้ำได้จริง
- ไม่ข้ามขั้น: คนไม่เคยแก้ต้องตามได้ตั้งแต่สังเกตแรกถึง flag
- ประโยคสั้น ใช้ลำดับเลข
- ใส่ `why` ทุกครั้งที่เลือกทาง ไม่ใช่แค่ `what`
- หมวดเฉพาะ: Web = HTTP req/res + param/cookie ที่แก้ + class; Pwn = checksec + offset + pwntools เต็ม; Crypto = จุดอ่อนคณิต + เครื่องมือ; Reverse = static vs dynamic + วิธี derive input; Forensics = ชนิดไฟล์ + tool chain; Mobile = APK triage + hook

## Checklist ก่อนโพสต์

- [ ] งานยังไม่จบ ห้ามลง flag จริง (เช็คกติกา CTFtime)
- [ ] ไม่มี credential / IP จริง / PII ใน log หรือ screenshot
- [ ] ไม่แนบไฟล์โจทย์ถ้าแพลตฟอร์มห้ามแจกต่อ
- [ ] ให้เครดิตเครื่องมือ / writeup ที่ช่วย

## หลังเขียนเสร็จ (บังคับ)

สกัดบทเรียนใหม่ (ถ้ามี) ตาม schema ใน `references/lessons/README.md` แล้ว **ถามก่อนบันทึก**:

```bash
python ${SKILL_DIR}/scripts/ctf.py learn --text "Trigger -> Action (evidence: event/ข้อ)"
```

- เก็บในคลังส่วนตัว `~/.ctf-skill/lessons/YYYY-MM.md` (หรือ `--project` สำหรับ `./ctf-notes/lessons.md`)
- ห้ามใส่ flag จริง / credential / IP จริง / PII
- ห้ามเขียนทับ playbook อัตโนมัติ
