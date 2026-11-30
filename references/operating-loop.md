# Operating Loop — plan, budget, park

อ่านไฟล์นี้ก่อนลงมือโจทย์ข้อแรก ทุกครั้ง. เหตุผลที่ต้องมี: context ถูก compact แล้วแผนหาย, และ "ลองอีกทีนึง" ไม่มีวันจบ.

## 0. Pre-flight (3 บรรทัด ก่อนเรียก tool ใด ๆ)

```text
SKILL: ctf-skill-by-sunshine v3
MODE: start | solve | writeup    OS: windows | linux | macos    FLAGFMT: unknown
PLAN: <path ที่จะสร้าง/อ่าน>
```

`FLAGFMT` เริ่มเป็น `unknown` ได้ (ปรับหลัง recon แรก). Tool call แรกที่อนุญาตคือ `ctf.py` (เมนู) หรือ `ctf.py start`.
ถ้า `PLAN` ยังไม่มี -> เริ่มโจทย์ก่อน. **ห้ามเริ่ม probe โดยไม่มีไฟล์ plan.**

## 1. Queue state (ครั้งเดียวต่อ session)

```bash
python ${SKILL_DIR}/scripts/ctf.py start --dir ./challenges/001_login --name login --cat web --points 100
python ${SKILL_DIR}/scripts/ctf.py board      # เรียงตามคะแนนที่ควรทำ
python ${SKILL_DIR}/scripts/ctf.py next       # ข้อที่ควรทำถัดไป
```

`STATE.md` เก็บ: `id | pts | cat | status | A(actions) | next action | blocker`
status = `new | active | parked | solved`. ห้ามลบแถวเมื่อ park — ใส่ blocker แทน.

**`--out` = โฟลเดอร์ queue (ที่เก็บ STATE.md) ไม่ใช่โฟลเดอร์โจทย์.** ถ้าไม่ใส่ plan.py จะหา `STATE.md` จาก ancestor ที่ใกล้ที่สุดของ `--challenge` ให้เอง.

**เลือกข้อถัดไป:** คะแนน `points / (1 + attempts)` สูงสุด, ข้าม `parked` เว้นแต่ไม่มีตัวเลือกอื่น.
ห้ามสลับโจทย์เพราะ "ติด" — park ให้เรียบร้อยก่อนแล้วค่อยย้าย.

**เป้า session:** 15 นาทีแรกให้ได้ flag ข้อที่ถูกที่สุดก่อน (ยืนยันว่า env/cred ใช้ได้ + ได้ momentum) แล้วค่อยไต่ข้อที่แพงขึ้น.

## 2. Per-challenge plan

```bash
python ${SKILL_DIR}/scripts/plan.py open --challenge ./challenges/001_login \
    --flag-format 'cspp{...}' --goal "ได้ flag จาก login"
python ${SKILL_DIR}/scripts/plan.py hyp  --challenge ./challenges/001_login --text "SQLi ที่ username ของ /login"
python ${SKILL_DIR}/scripts/plan.py probe --challenge ./challenges/001_login \
    --hyp 1 --action "POST admin'-- -" --result "login ผ่าน ได้ session" --new-info yes
```

`open` พิมพ์ `[state] <path>` บอกว่าใช้ STATE.md ไฟล์ไหน — ถ้า path ไม่ใช่ queue ที่ต้องการ ให้ระบุ `--out` เอง.
แก้โจทย์เดิมซ้ำ (หลังปิดไปแล้ว) ใช้ `plan.py reopen --challenge ...` — อย่า `add` ทับ.

`PLAN.md` เก็บ: goal + flag format, sweep checklist, ตาราง hypothesis (budget 3 probes/ข้อ), probe log, blocker.

**Sweep ก่อน hypothesis แรก:** ทำ 6 ข้อใน PLAN.md ให้ครบ (หรือจนได้ flag) — เคส CTF ส่วนใหญ่จบที่ sweep ไม่ต้องยิง exploit จริง.

**หลัง compact / ขึ้น turn ใหม่:** อ่าน `STATE.md` -> `PLAN.md` -> `README.md` ตามลำดับก่อนทำอะไรทั้งสิ้น.

**Fast lane (โจทย์ถูก):** ถ้า sweep 6 ข้อจบใน <=3 actions และได้ flag แล้ว -> `plan.py probe ... --flag '<flag>'` (หรือ `solve`) แล้วไป Mode 2 ทันที ไม่ต้องสร้าง hypothesis.

## 3. Loop (ทีละรอบ = 1 action)

```text
RECON -> HYPOTHESIS (จัดอันดับ: ถูก+เร็ว ก่อน) -> PROBE (1 action เท่านั้น)
      -> VERDICT (ได้ข้อมูลใหม่ไหม) -> DECIDE (ทำต่อ / เปลี่ยน hyp / park)
```

ก่อนยิง probe ต้องตอบได้ว่า: "ถ้าผลออกมาเป็น X ฉันจะทำอะไรต่อ, ถ้าเป็น Y จะทำอะไร" — ตอบไม่ได้ = ยังไม่พร้อมยิง.

## 4. "ข้อมูลใหม่" หมายถึงอะไร (ปิด list)

นับเป็นความคืบหน้าเฉพาะ:
- endpoint / param / route ใหม่
- ไฟล์ / artifact / layer decoding ใหม่
- error class ใหม่ (ไม่ใช่ error เดิมซ้ำ)
- credential / token / key / session ใหม่
- offset / address / struct layout / version ใหม่
- service / port / container path ใหม่

นอกจากนี้ = **ไม่ใหม่** -> ตัวนับ `noinfo` เพิ่ม.

## 5. Budget (บังคับ)

| ตัวนับ | เพดาน | เมื่อชนเพดาน |
|---|---|---|
| probes ต่อ hypothesis | 3 | หา hypothesis ใหม่ ห้ามยิงซ้ำ |
| actions ต่อโจทย์ | 20 | park + เขียน blocker |
| actions ติดกันที่ไม่ได้รับข้อมูลใหม่ | 8 | หยุดทันที: re-rank หรือ park |
| เวลาต่อโจทย์ | 20 นาที | park (ยกเว้นกำลังทำ chain ที่คืบหน้าชัด) |

แสดงงบในทุก update: `[H2/3 P1/3 A11/20 | noinfo 0]`

- `H<current>/<total>` = hypothesis ปัจจุบัน / จำนวน hypothesis ที่มี
- `P<used>/3` = probes ที่ใช้กับ hypothesis ปัจจุบัน
- `A<used>/20` = actions ทั้งข้อ
- `noinfo` = จำนวน probe ติดกันที่ไม่ได้ข้อมูลใหม่ (reset เป็น 0 เมื่อได้ของใหม่)

`plan.py probe` พิมพ์บรรทัดนี้ให้อัตโนมัติ — copy ไปใส่ใน update ได้เลย

## 6. Park rule

park = จด `blocker` 1 บรรทัด + evidence ล่าสุด + hypothesis ที่ยังไม่ลอง แล้วตั้ง status `parked`.
**ห้ามทิ้งเงียบ** — ไม่งั้น turn หน้าจะเริ่ม recon ใหม่หมด. ห้ามยิง payload เดิมซ้ำหลัง park.

## 7. Red flags (เจอในหัว = หยุด)

| ความคิด | ความจริง |
|---|---|
| "ลองอีกทีนึง เผื่อได้" | probe เดิมซ้ำ = เผา budget. ต้องเปลี่ยนตัวแปร 1 อย่าง |
| "ขออ่าน docs ทั้งไฟล์ก่อน" | grep หาคำที่ต้องการ ดีกว่า อ่านทั้งก้อน |
| "เปิด tool ใหม่อีกตัวน่าจะช่วย" | 1 ครั้ง = 1 action ที่เผาไปแล้ว; ต้องบอกได้ว่าทำไมตัวเดิมไม่พอ ไม่งั้นกลับไปใช้ตัวเดิม |
| "เปลี่ยนวิธีเลย ทางนี้น่าจะตัน" | ต้องครบ 3 probes ของ hypothesis ปัจจุบันก่อน |
| "ทำเสร็จแล้ว" | ยังไม่เห็น flag ใน tool output = ยังไม่เสร็จ |
| "สกิลอื่นน่าจะช่วยกว่า" | กลางโจทย์ใช้ playbook ของหมวดนี้เท่านั้น; สกิลอื่นค่อยว่ากันตอน park/จบข้อ |
| "flag น่าจะเป็น..." | ห้ามเดา ห้ามพิมพ์ซ้ำจากความจำ ต้อง copy จาก output |

## 8. Exploit ต้องเป็นไฟล์

โค้ดเกิน 1 บรรทัด (หรือมี quote/escape/loop) -> เขียน `exploit.py` ในโฟลเดอร์โจทย์:

```bash
python exploit.py <target>          # รันซ้ำได้, แก้ได้, ใช้ต่อใน writeup ได้
```

ห้าม one-liner ที่มี quote ซ้อนบน PowerShell — escaping พังคือ dead-end ปลอมที่กินเวลา.

## 9. Pre-record flag gate

1. รูปแบบ: ดึง regex จาก `challenge.json` / README; ถ้าไม่รู้ให้ดูตัวอย่างจากโจทย์ข้ออื่นใน event เดียวกัน
2. copy จาก output ตรง ๆ ห้ามพิมพ์ใหม่; ตัด whitespace/newline; case-sensitive
3. ผู้ใช้ส่ง flag บนแพลตฟอร์มเอง. บันทึกผลที่ผู้ใช้บอกทุกครั้ง: `plan.py submit --challenge ... --result bad|ok` (ตัวนับอยู่ใน PLAN.md)
4. ส่งซ้ำเกิน 3 ครั้งถูกบล็อก เว้นแต่ `--force` และมี hypothesis ใหม่จริง
5. ผู้ใช้ยืนยันว่าถูก -> `ctf.py flag --challenge ... --value '<flag>'` (ตรวจรูปแบบ + `plan.py solve`; ไม่ echo ค่า flag) แล้วสลับไป Mode 2
6. flag ผิดรูปแบบหรือผู้ใช้ยังไม่ยืนยัน -> ไม่บันทึก; กลับไปตรวจ output/exploit

## 10. Multi-agent

Spawn เฉพาะเมื่อ: >=3 unsolved ต่างหมวด, ผู้ใช้สั่ง, หรือโจทย์เดียวตันและมี 2-3 hypothesis ที่ชนกันได้จริง.
1 worker = 1 challenge หรือ 1 hypothesis. Template + contract: `references/worker-prompt.md`.
Coordinator เท่านั้นที่บันทึก flag และเขียน writeup.

## 11. Lesson capture (หลัง solve หรือ park)

1. เสนอ 0–3 บทเรียนที่ **ใหม่จริง** ในรูปแบบ `Trigger -> Action (evidence: ...)`
2. **ถามก่อนบันทึกทุกครั้ง** — ผู้ใช้ไม่ approve = ไม่บันทึก
3. ผู้ใช้อนุมัติ -> `ctf.py learn --text "Trigger -> Action" --source "<event/ข้อ>"`; โน้ตโปรเจกต์ใช้ `--project`
4. ห้ามใส่ flag / password / token / private key / IP จริง / PII
5. บทเรียนอยู่ในคลังเท่านั้น; **ห้ามเขียนทับ playbook อัตโนมัติ**
