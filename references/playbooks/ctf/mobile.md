# Mobile (APK / Flutter)

**When:** ได้ `.apk`, `.aab`, `.ipa`, หรือโจทย์แนว mobile

## Triage (ตามลำดับนี้)

1. `file`, SHA256, `unzip -l` — ดู `classes.dex`, `lib/*`, `assets/`
2. **git history ก่อน decompile** (ถ้าโจทย์มาเป็น repo): `git log --all -p -- '*challenge*'` — flag อาจอยู่ใน commit เก่า
3. `jadx -d out app.apk` — ดู `MainActivity`, network calls, `shared_preferences`
4. ถ้า `classes.dex` บาง แต่ `lib/*/libapp.so` ใหญ่ -> **Flutter**: ใช้ `blutter` / `reFlutter`
5. `assets/` — `AssetManifest.json`, `*.bin` ที่ขึ้นต้น `DPK2` = Dart asset
6. seal/HMAC ใน save (`collectionHmac`, `premiumPullsHmac`) -> แก้ static ไม่พอ ต้องดึง key จาก `libapp.so` หรือ hook
7. dynamic: emulator (`adb`), `frida -U -f pkg`, hook ฟังก์ชัน verify/save/summon

## Ladder

1. strings ใน `libapp.so` / dex: ค้น `flag`, `http`, `hmac`, `pity`, `unlock`
2. hardcoded endpoint + secret -> ยิง API ตรง
3. save file (`shared_preferences` xml) -> ตรวจ signature/HMAC ก่อนแก้
4. HMAC key จาก binary -> คำนวณ signature ใหม่
5. logic gate (counter, pity, collection) -> hook หรือ patch ค่า + recalc seal
6. flag มาจาก server -> ต้องมี valid session/claim ไม่ใช่แก้ local

## Commands

```bash
jadx -d out app.apk
strings lib/arm64-v8a/libapp.so | grep -iE 'flag|hmac|pity|http'
python ${SKILL_DIR}/tools/strings.py app.apk -p 'flag|hmac|secret'
adb install app.apk && adb shell am start -n pkg/.MainActivity
frida -U -f pkg -l hook.js --no-pause
```

## จุดที่พลาดบ่อย

- decompile dex อย่างเดียวแล้วสรุป -> logic จริงอยู่ใน `libapp.so`
- แก้ save file แล้วลืม recompute HMAC -> `INVALID SAVE SIGNATURE`
- ลืมตรวจ `assets/` (บางที flag/image อยู่ตรงนั้น)
- ลืม git history (เคสจริงเคยได้ flag ตรง ๆ จาก commit)

## Lessons

- `references/lessons/2026-stdio-quals.md` (Flutter APK, pity model, save seal, git history)
