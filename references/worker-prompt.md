# Subagent Worker Template

Spawn เฉพาะเมื่อเข้าเงื่อนไขใน `references/operating-loop.md` ข้อ 10.
1 worker = 1 challenge หรือ 1 hypothesis. Worker ใหม่มี context ว่าง -> ใส่ข้อมูลให้ครบใน prompt.

## กฎของ worker

- ห้ามบันทึกหรือส่ง flag (coordinator + ผู้ใช้ เท่านั้น)
- ห้ามเขียนไฟล์นอกโฟลเดอร์โจทย์ของตัวเอง
- ห้าม spawn subagent ต่อ
- คืนเฉพาะ `Found / Means / Next` ไม่เกิน 6 บรรทัด + payload ที่เสนอ
- ถ้าไม่คืบ 3 probes ให้รายงาน dead-end แล้วหยุด (อย่าฝืน)

## Template

```text
CTF <category> worker. Target: <path> (อ่าน README.md + challenge.json ก่อน).
<ถ้ามี: PLAN.md ของ coordinator + hypothesis ที่ต้องการให้ทดสอบ>
OS: <windows|linux>. Shell: <PowerShell|Bash>. ถ้าคำสั่งยาว ให้เขียน exploit.py แล้วรัน.
Playbook: references/playbooks/ctf/<cat>.md (อ่านเฉพาะไฟล์นี้ ไม่ต้องอ่านทั้ง skill).
Budget: 3 probes ต่อ hypothesis, 12 actions. ครบแล้วหยุดและรายงาน.

คืนรูปแบบนี้เท่านั้น (<= 6 บรรทัด):
Found: <ข้อเท็จจริง + หลักฐาน>
Means: <แปลว่าอะไร / ยังไม่ยืนยันอะไร>
Next: <action เดียว + payload/คำสั่งที่พร้อมรัน>
Dead-end: <ถ้ามี: สิ่งที่ลองแล้วไม่ work + เหตุผล>

DO NOT record or submit a flag. DO NOT write outside <path>.
```

## หลัง worker ตอบ

1. coordinator ตรวจหลักฐานเอง (อย่าเชื่อ `Found` ที่ไม่มี output)
2. อัปเดต `PLAN.md` ด้วย `plan.py probe`
3. ถ้า worker ตัน -> ตัดสิน: เปลี่ยน hypothesis / park / ลอง worker อีกตัวที่ hypothesis ต่างกันจริง
4. บันทึก flag ที่ coordinator เท่านั้น ตาม pre-record flag gate (ผู้ใช้ส่งบนแพลตฟอร์มเอง)
