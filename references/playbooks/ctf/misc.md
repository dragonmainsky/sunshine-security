# Misc / OSINT / Jail

**When:** ไม่ใช่ 6 หมวดข้างบน — ปริศนา, encoding หลายชั้น, coding, jail, OSINT, blockchain, prompt injection

## Ladder

1. ระบุชนิดข้อมูล: charset, ความยาว, กลุ่มบิต, ตัวอักษรที่มองไม่เห็น
2. decode ทีละชั้น แล้ว**บันทึกว่าชั้นไหนให้อะไร** (ชั้นถัดไปมักบอกใบ้ในผลลัพธ์)
3. ถ้าเป็นข้อความ: acrostic (อักษรแรก), first-letter, คำที่พิมพ์ใหญ่, ตัวเลขในเนื้อหา
4. zero-width (`U+200B`=0, `U+200C`=1) -> 8 บิตต่อไบต์
5. jail: `().__class__.__base__.__subclasses__()`, `getattr`, `__builtins__`, `breakpoint`
6. coding/algorithm -> เขียน solver ใน Python, ระวัง time limit (precompute)
7. OSINT: reverse image, metadata, username pivot, Discord/Telegram archive, Wayback
8. audio/QR: `zbarimg`, SSTV (`qsstv`), spectrogram
9. session/gate: ตรวจ API ที่ตั้ง cookie แล้วค่อยเรียก endpoint flag (`requests.Session`)
10. blockchain: อ่าน tx input/data, contract storage, event logs

## อาการ -> ทาง

| อาการ | ทาง |
|---|---|
| `01100011 ...` | binary -> ascii |
| ข้อความดูปกติแต่ยาวผิด | zero-width / homoglyph |
| กลอน/paragraph แปลก | acrostic |
| codec ต่อกันหลายชั้น | ทำตาม file order, hint ชั้นนี้บอกชั้นถัดไป |
| `assert any(...)` ใน solve.py | stub -> ยังไม่มี solver จริง อย่ารอ CI |
| lore/ตัวละครในโจทย์ | คำเหล่านั้นคือ key (ชื่อ, วันที่, คำพูด) |

## Commands

```bash
python -c "print(''.join(chr(int(b,2)) for b in open('f').read().split()))"
zbarimg qr.png
python -c "import unicodedata,sys;print([hex(ord(c)) for c in open('f',encoding='utf-8').read() if ord(c)>127])"
```

## Lessons

- `references/lessons/2026-cspp.md` (binary, acrostic, zero-width, matryoshka, codec)
- `references/lessons/2026-stdio-quals.md` (codec chain, lore-as-key, session gate, audio)
