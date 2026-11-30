# Cryptography

**When:** ได้ string / ไฟล์ key / พารามิเตอร์ RSA / ciphertext / hash

## Classify ก่อน (ทำตามลำดับนี้ อย่าข้าม)

| ลักษณะ | น่าจะเป็น | ทำอะไร |
|---|---|---|
| `%25`, `%2F` ปน | URL encode ซ้อน | `unquote` 2 รอบ |
| `A-Za-z0-9+/=` ยาว, หาร 4 ลงตัว | Base64 | decode |
| `A-Z2-7=` ยาว หาร 8 ลงตัว | Base32 | decode |
| ไม่มี `0 O I l` ยาว 20+ | Base58 | `b58decode` |
| มี `? & . @ ]` ยาวไม่หาร 5 | Base85/Ascii85 | `a85decode` |
| `0-9a-f` คู่ ยาวคู่ | Hex | `bytes.fromhex` |
| ASCII ปนอักขระพิเศษ | ROT47 | `codecs` manual |
| `0/1` กลุ่มละ 8 | Binary | `chr(int(b,2))` |
| ตัวอักษรบน-ล่างปน, เว้นวรรคเป็นคำ | Caesar/ROT/Atbash/Vigenère | brute ตามตารางล่าง |
| `n e c` / PEM | RSA | checklist ล่าง |
| ciphertext ยาวทวีคูณ 16 | AES block | ดู mode |

## Classic ciphers — brute ก่อนคิด

- **Caesar:** brute 26 shift ทั้ง header+body (อย่าตัด header ทิ้ง)
- **ROT13:** `codecs.decode(s,'rot_13')` ทีเดียว
- **Atbash:** `a<->z` ทีเดียว
- **Vigenère:** ถ้ารู้ format (`cspp{...}`) -> `K = C - P` จาก header ได้ key แล้วถอดทั้งเส้น
- ทุกกรณี: ตรวจผลด้วย flag regex ไม่ใช่ดูด้วยตา

## RSA checklist (เรียงตามความถูก)

1. `n` factor ได้? -> `factordb` -> `yafu`/`msieve`
2. `e` เล็ก (3/5/17) และ `m^e < n` -> ถอดรากที่ e
3. `e` กับ `phi(n)` ไม่ coprime -> หา `d` ผ่าน `gcd`
4. `n` ซ้ำในหลายข้อ (common modulus) -> extended gcd
5. `p`,`q` ใกล้กัน -> Fermat factorization
6. `dp`/`dq` leak -> Franklin-Reiter / partial key
7. Wiener (d เล็ก) -> continued fractions
8. Oracle (padding/parity) -> Bleichenbacher / LSB oracle loop

## AES / stream

- ECB: block ซ้ำ? (`Counter` ของ 16-byte chunks) -> byte-at-a-time
- CBC: bit-flip ใน block ก่อนหน้า, IV ที่ควบคุมได้
- CTR/stream: nonce reuse -> XOR สอง ciphertext
- RNG 自定义 constants (Dual_EC): ถ้าเราเลือก `P,Q` ได้ = backdoor ได้

## Commands

```bash
python ${SKILL_DIR}/scripts/tool_manager.py install factordb
python ${SKILL_DIR}/tools/factordb.py 123456789012345678901
python -c "import base64;print(base64.b64decode('...'))"
hashid '<hash>'   # หรือ hash-identifier
```

## Lessons

- `references/lessons/2026-cspp.md` (Caesar/ROT13/Atbash/Vigenère/binary/zero-width — consolidated)
- `references/lessons/2026-stdio-quals.md` (adaptive ECB, Dual_EC, codec chain, lore-as-key)
