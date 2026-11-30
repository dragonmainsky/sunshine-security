# STDiO CTF 2026 — Qualification (19 repos)

Flag literal และค่า password/key ของโจทย์ถูก mask; เก็บไว้เฉพาะรูปของเทคนิค.

## Web

- `.git/HEAD` 404 vs 200 คือ probe แรกของ web ทุกข้อ -> ถ้า 200 ให้ dump `.git`
- origin IP ถูกซ่อน -> SSRF callback leak IP ผ่าน UA -> `<IP>.sslip.io` + Worker CORS relay (`X-Cors-Headers`) -> dump `.git` pack -> `git show <commit>:.env` ได้ `FLAG_KEY` -> `UNION SELECT AES_DECRYPT(UNHEX(value),key)`
- second-order SQLi: payload ถูกตัดเป็น row ละ 15 ตัวอักษร (`*/value/*`) แล้ว concat ทีหลัง -> ขโมย `admin_token` ผ่าน LFI `/proc/self/fd/N` (brute fd 3-45, อ่าน `f[0],f[1]`) + pickle `O:8:"FlagRead":0:{}` + `expr=__destruct{shell_exec('/readflag')}`
- XSS + cache deception: `robots` -> `/dev-warning` token -> JSONP `cb` bypass `script-src 'self'` (`'`->`%27`, `+`->`%2B`, จบด้วย `//`) -> prime `GET /e/id` -> `POST /review ref=/e/id` (ห้าม `/n/`) -> nginx `proxy_cache_key $uri` เสิร์ฟ cache ให้ bot -> replay `session` ที่ `/<token>/flag`
  - detect: prime แล้ว logout ยัง `GET` ได้ 200 (ปกติต้อง 403)
- open redirect + cookie confusion: `POST /api/report {url:"https://www.google.com/url?q=ATTACKER"}` ผ่าน allowlist -> bot XSS -> `window.open(/refresh-cookie)` (SameSite-less) + `POST /api/promote {role:'j:"super_admin"'}` -> `cookie-parser` `j:` decode เป็น JSON ได้สิทธิ์
- session gate ง่าย ๆ: `POST /api/join-discord` ตั้ง cookie -> `GET /api/flag` (อ่าน `src/app.py` หา route ก่อน)

## Crypto

- adaptive ECB: `C_i = AES(K,P_i) XOR BE32(i)*4` — ไม่มี block ซ้ำเพราะ salt; ลอง pairwise-XOR แบบ tiled pattern, strip salt แล้ว cluster bg/fg (`Counter` + 4x4 tiles) -> ได้ภาพ flag
  - ต้องมี known-prefix/block-align bootstrap ก่อน cluster
- Dual_EC backdoor: ถ้าเราเลือก `P,Q` เองได้ -> ตั้ง `P = eQ` (`y^2=x^3+b`, `p%3==2`, `#E=p+1`), brute top bits `2^16` + Tonelli-Shanks, ใช้ block ที่ 2 เป็น oracle
  - ต้องมี 2-block prefix bootstrap ก่อนเดิน keystream
- codec chain (fragments): diary Hex->b64->reverse->binary->ROT13; locket b64 5 รอบ; ring `chr(i+40)`
- lore-as-key: diadem XOR `<lore-key>` -> `<derived-key>`; nagini XOR `<lore-key>` -> `<derived-key>`; cup time-gate `1981-10-31` (`faketime`/patch); final `POST 7 values` -> `md5(dash-joined)==<md5-prefix>` -> AES-128-ECB(`<key>` ใน HTML comment)+b64

## Pwn

- TOCTOU multi-session (dream-diary P1): `SLEEP(cleared=1)` arms, `WAKE` เช็คแล้ว `deliver_kick` reload chart ถ้า `layer>1` -> shell. ใช้ 2 connection: A `SLEEP`->`WAKE`->ค้างที่ name, B `DIVE(L2)`, A ส่ง name
- IP-pinned seccomp (P2, `chall.c:116`): `read(0, entry[64], 104)` -> overflow 40B -> `jmp rsp @0x401160` (ET_EXEC, no PIE, no canary); seccomp อนุญาตแค่ `dream_*` + read/write/exit -> wrapper/SROP เปิด flag2 (0400)
- page-UAF (P3, `dreams.ko`): stage -> free 4K victim -> PCP spray -> glimpse ยืนยัน PMD -> reflect mirror read-only -> scan phys หา inode -> `DREAM_MEND` แก้ cred/inode อ่าน `/mnt/flags/flag3` (CD-ROM ro)
- Windows host: ห้าม `./elf` — parse header ด้วย Python (`pyelftools`) แล้วยก dynamic ไป WSL/Docker; chain P1->P2->P3 ต้อง script end-to-end

## Mobile

- APK challenge -> **git history ก่อน decompile**: `git log --all -p -- challenge.yaml` เคยมี `flags.static` ตรง ๆ
- Flutter APK: `classes.dex` บาง + `lib/*/libapp.so` (Dart AOT) + assets `DPK2` -> `blutter`/`reFlutter`, `strings libapp.so` หา counter/HMAC
- save seal: `shared_preferences` มี `collectionHmac`/`premiumPullsHmac`; แก้ static แล้วเจอ `INVALID SAVE SIGNATURE` -> ต้องดึง key จาก `libapp.so` หรือ Frida hook `Random/summon/save-verify`
- gacha/pity: exploit economy (force hard pity) อย่า brute random

## Forensics

- pcap-as-quiz: Flask portal 15Q, ClickFix `verify.html->update.ps1`, MinIO C2 poll 30s -> `corp.kdbx` + BloodHound.zip
  - วัด poll ด้วย `frame.time_epoch`; carve S3/MinIO ops = tasking
- `.kdbx` ใน pcap -> `keepass2john` + hashcat (`<password>`)
- Kerberoast: filter `kerberos.msg-type==10` (TGS-REQ) ดึง SPN -> hashcat 13100 (`<user>:<password>`), ตาม SMB exfil ด้วย `smb2.filename` + `ip.addr==DC`, tunnel ligolo
- Teams artifact: Chromium IndexedDB LevelDB (`https_teams.live.com_0.indexeddb.leveldb/LOG|LDB`) -> `strings` / `plyvel` / `ccl_chromium_indexeddb`
- UE IoStore (neon-workshop): `.pak/.ucas/.utoc` + `MyItem.vdf` -> `strings _P.pak | grep '\.\./\.\.'` เจอ `StagedDrop/s.bat` + C2 `<c2-host>:<port>` -> `repak`/`UnrealPak -List`
- quiz portal: อ่าน `src/run.py` ก่อนเปิด pcap — เฉลยอยู่ใน `QA`, `MAX_WRONGS=5` lockout 300s
- audio (`Dream.wav` 86s stereo): corr ~1.0 dual-mono, carriers 1420/3570/4115Hz, >18kHz ~6% -> reverse -> 0.5x/2x/8x -> spectrogram/SSTV -> bandpass 18-24kHz -> stereo diff
  - ถ้า `solve/solve.py` เป็น stub (`assert any(...)`) = ยังไม่มี solver จริง ให้ไป manual ทันที

## Misc

- ก่อนเชื่อ solver ในโจทย์: เปิดอ่าน -> ถ้าเป็น TODO stub อย่ารอ CI
- ตัวละคร/ตำนานในโจทย์ = key material (ชื่อ, วันที่, คำพูด)
