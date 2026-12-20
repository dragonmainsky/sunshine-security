# Mobile (APK / Flutter)

**When:** you have `.apk`, `.aab`, `.ipa`, or a mobile-style challenge

## Triage (in this order)

1. `file`, SHA256, `unzip -l` — inspect `classes.dex`, `lib/*`, `assets/`
2. **git history before decompiling** (if the challenge is a repo): `git log --all -p -- '*challenge*'` — the flag may be in an old commit
3. `jadx -d out app.apk` — inspect `MainActivity`, network calls, `shared_preferences`
4. If `classes.dex` is thin but `lib/*/libapp.so` is large -> **Flutter**: use `blutter` / `reFlutter`
5. `assets/` — `AssetManifest.json`, `*.bin` starting with `DPK2` = Dart asset
6. seal/HMAC in the save (`collectionHmac`, `premiumPullsHmac`) -> editing the static save is not enough; extract the key from `libapp.so` or hook
7. dynamic: emulator (`adb`), `frida -U -f pkg`, hook verify/save/summon functions

## Ladder

1. strings in `libapp.so` / dex: search `flag`, `http`, `hmac`, `pity`, `unlock`
2. hardcoded endpoint + secret -> call the API directly
3. save file (`shared_preferences` xml) -> check the signature/HMAC before editing
4. HMAC key from the binary -> recompute the signature
5. logic gate (counter, pity, collection) -> hook or patch the value + recalculate the seal
6. flag comes from the server -> you need a valid session/claim; editing local state is not enough

## Commands

```bash
jadx -d out app.apk
strings lib/arm64-v8a/libapp.so | grep -iE 'flag|hmac|pity|http'
python ${SKILL_DIR}/tools/strings.py app.apk -p 'flag|hmac|secret'
adb install app.apk && adb shell am start -n pkg/.MainActivity
frida -U -f pkg -l hook.js --no-pause
```

## Common misses

- decompiling only the dex then concluding -> the real logic lives in `libapp.so`
- editing the save file and forgetting to recompute the HMAC -> `INVALID SAVE SIGNATURE`
- forgetting to inspect `assets/` (the flag/image is sometimes there)
- forgetting git history (a real case got the flag straight from a commit)
- `assets/*.enc` before the dex: if the app decrypts it at runtime, the token, salt and IV are inside the APK -> decrypt offline, no emulator
- APK ships arm64 + x86_64 -> reverse the x86_64 build: same logic, friendlier instruction set
- tiny dex + encrypted stage2 + native loader -> reverse the key derivation in the `.so`, decrypt the next dex statically even if Frida was intended

## Lessons

- [[references/lessons/2026-stdio-quals|references/lessons/2026-stdio-quals.md]] (Flutter APK, pity model, save seal, git history)

## Auto Lessons

- assets/*.enc whose first 16 bytes are ASCII -> try them as a hardcoded IV and AES-CBC decrypt the remainder with the key derived in the dex
- A deep-link handler comparing query parameters -> recover scheme/host/path/param checks from the disassembly to reconstruct the exact trigger URI
- Native JNI check with no visible strings -> disassemble the small x86_64 variant and dump per-round state under gdb instead of guessing the algorithm
- Fake JNIEnv call crashes even with a valid function table -> use the C++ convention: *env is the table, pass a pointer to it
- Recovered preimage looks implausible (non-printable, invalid UTF-8) -> validate the reimplementation against the real code; a self-consistent inverse can still be wrong
- Hand-decoding Dalvik with a remembered opcode table -> verify the /2addr block (0xb0-0xcf is 12x, one code unit) before concluding bytecode is malformed
- Native JNI loader doing ChaCha20 -> emulate the exact register-level loop instead of trusting the apparent intent
- A token-gated AES step -> test candidate tokens against the real ciphertext (PKCS5 validity + known plaintext prefix) rather than trusting the token-check logic alone
