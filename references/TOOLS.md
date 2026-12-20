# CTF Tools by Sunshine

> Principle: stuck on something -> open that section -> run the checklist; do not guess blindly.
> `★` = must have before the event / not having it puts you at a disadvantage.
> Lessons/real cases are not in this file — see [[references/lessons/README|references/lessons/README.md]] and the category playbook.

**Index:** [0 Base](#0-base--general) · [1 Web](#1-web-exploitation) · [2 Reverse](#2-reverse-engineering) · [3 Crypto](#3-cryptography) · [4 Forensics](#4-forensics) · [5 Pwn](#5-binary-exploitation--pwn) · [6 Misc](#6-misc--osint) · [7 Mobile](#7-mobile--apk) · [8 Rust](#8-rust-optional) · [Install](#one-shot-install-kaliubuntu) · [Bookmarks](#bookmarks-no-install)

## 0. Base / General

```bash
python ${SKILL_DIR}/scripts/tool_manager.py --os          # OS + available tools
python ${SKILL_DIR}/scripts/tool_manager.py list          # presets + tools in tools/
python ${SKILL_DIR}/scripts/tool_manager.py install strings-py   # factordb / rockyou-10k / stegsolve / jwt_tool / cyberchef
python ${SKILL_DIR}/scripts/tool_manager.py run <tool> [args...]
```

- ★ `python3` + `pip` + `requests` `pwntools` `pycryptodome` `gmpy2` `z3-solver` `scapy` `Pillow` `numpy`
- ★ `file` `strings` `xxd` `hexdump` `curl` `unzip` `7z` `git` `socat` `ncat` `tmux`
- ★ CyberChef (web) https://gchq.github.io/CyberChef — always try Magic first
- ★ dCode.fr — unusual ciphers (Vigenère, Playfair, Enigma, Railfence)
- `python ${SKILL_DIR}/scripts/artifact_scan.py <file|dir> [--pattern RX] [--json]` — flag hunt across files/APKs (utf-8, utf-16, base64, zip comment)
- `python ${SKILL_DIR}/scripts/stego_carve.py scan <img>` / `carve` / `repair` / `list` / `extract` — appended-data detection and ZIP triage
- `templates/python-solver/solver.py` — stdlib solver skeleton (`--dry-run`, `--timeout`, `--delay`; never auto-submits, never stores flags)
- `openssl` — `openssl enc -d -aes-256-cbc -in enc -out dec`
- `jq` `yq` — inspect `challenge.json`
- Docker / Kali / Parrot — isolate the competition environment so your main machine stays intact

```bash
pip install requests pwntools pycryptodome gmpy2 z3-solver scapy Pillow numpy matplotlib volatility3
```

## 1. Web Exploitation

**Proxy / traffic**
- ★ Burp Suite Community / Caido — intercept + Repeater (the main tool)
- ★ Browser DevTools (F12) — JS, cookies, headers, network
- OWASP ZAP — free proxy + active scan
- `curl` — `curl -i -s URL`, `curl -X POST -d 'a=1' URL`; Postman / `httpie`

**Fuzz / dir / param**
- ★ `ffuf` — `ffuf -u URL/FUZZ -w wordlist -mc 200`
- `feroxbuster` / `gobuster` / `dirsearch` — `-x php,txt,bak`
- `katana` `hakrawler` — crawl JS to find hidden endpoints
- `kxss` `dalfox` — XSS (`dalfox url URL`)
- `nuclei` — `nuclei -u URL -t cves/`
- `nikto` — `nikto -h URL`
- autoindex + backup: `/_baks/` `/_backup/` `/backup/` `*.bak` `*.old` `*~`

**SQLi / SSTI / LFI / upload / auth**
- ★ `sqlmap` — `sqlmap -u "URL?id=1" --dbs --batch`, `--request burp.req --dump`, `--tamper=space2comment`
- `sqlmap` JSON body: `-r req.json --batch` or `--data '{"a":1}' --headers 'Content-Type: application/json'`
- LFI payloads: `../../etc/passwd`, `php://filter/convert.base64-encode/resource=index.php`, `expect://id`
- Upload: `.phtml` `.phar` double-ext `shell.php.jpg` + `exiftool` to embed the payload
- JWT: `jwt_tool`, `jwt.io`; `alg:none`, `kid=../../dev/null`, brute the secret with `hashcat -m 16500`
- `wpscan --url URL --enumerate p,u` (WordPress), `hydra -l admin -P rockyou.txt URL http-post-form`
- `ffuf` for SSRF/redirect allowlist bypass and host header fuzzing

## 2. Reverse Engineering

- ★ Ghidra — decompile to C, the easiest to read
- ★ `strings` `ltrace` `strace` `file` — the first 3 commands for every binary
- ★ `checksec` / `rabin2 -I` — mitigations + arch
- `radare2` / `rizin` + Cutter — fast patching
- IDA Free / Binary Ninja Demo — backups
- `upx -d` — unpack
- `dnSpy` / `ILSpy` (.NET), `jadx` / `apktool` (APK)
- `x64dbg` (Windows), `frida` (runtime hooking)
- `angr` (symbolic), `z3` (solve equations from the logic)

```bash
file ./pwn; strings ./pwn | head -50; ltrace ./pwn; checksec --file=./pwn
```

## 3. Cryptography

- ★ CyberChef Magic + `factordb.com`
- ★ `RsaCtfTool --publickey pub.pem --uncipher c.txt --private`
- ★ `openssl` `pycryptodome` — manual AES/RSA
- Factoring big numbers: `sagemath` `yafu` `msieve` `cado-nfs`
- RSA attacks: `e=3` broadcast (Håstad), Wiener, common modulus, GCD across many `n`, Fermat, Boneh-Durfee
- XOR: single-byte brute (CyberChef `xorBruteForcer`), repeating-key (`cribdrag`), crib = flag format
- Hash: `hash-identifier` / `haiti` -> `john` / `hashcat -m 0|1000|1800`
- Classic: `dCode`, `quipqiup.com`
- ECC/DLOG: `sagemath` `BSGS` `Pohlig-Hellman`, `z3`
- Script collections: `CTF_Crypto_Solver`, `flagcapt.py`, `CTF-Crypto-Toolkit`

## 4. Forensics

**File / carving**
- ★ `file` `binwalk` `foremost` `scalpel` `xxd` — `binwalk -e f`, `foremost f`
- ★ `exiftool` `strings -n 8` `hexdump -C | head`
- magic: `89504e47`=PNG `ffd8ff`=JPEG `504b0304`=ZIP `7f454c46`=ELF

**Image stego**
- ★ JPEG/BMP: `steghide extract -sf img.jpg -p ""` (try an empty password first)
- ★ PNG/BMP: `zsteg -a img.png`, `stegoveritas img.png`
- `pngcheck` `apngdis` `stegsolve` (bit-plane) `outguess`
- Order: `file` -> `exiftool` -> `strings` -> `binwalk -e` -> `steghide/zsteg` -> `stegsolve`

**Audio**
- `audacity` (spectrogram) `sox` `ffmpeg` — SSTV/DTMF/Morse
- `deepsound` `sonic-visualiser`

**PDF / docs / archive**
- `pdftotext` `pdfinfo` `mutool clean -d`; `strings | grep -i flag`
- `7z x` `unzip` `fcrackzip` `john --format=zip`

**Network / pcap**
- ★ `wireshark` `tshark` `tcpdump` `capinfos` `pcapfix`
- `tshark -q -z io,phs -r cap.pcap`
- `tshark -r cap.pcap -Y http.request -T fields -e http.request.uri`
- `tshark -r cap.pcap -Y http -T fields -e http.file_data` (hex -> `bytes.fromhex`)
- `tshark -r cap.pcap -Y tls -T fields -e tls.handshake.extensions_server_name`
- Follow TCP stream + Export Objects (HTTP/SMB)
- WiFi: `aircrack-ng -w rockyou.txt cap.pcap`

**Memory / disk**
- ★ `volatility3` — `vol3 -f mem.dmp windows.info|pslist|pstree|cmdline|netscan|filescan|malfind|hashdump`
- `strings -a -n 6 mem.dmp | grep -Ei 'flag|password|ssh.*key'`
- Disk: `fls -r img.dd` `photorec` `autopsy` `sleuthkit` `mount -o loop`

## 5. Binary Exploitation / Pwn

- ★ `pwntools` — `cyclic`/`cyclic_find`, `ELF()`, `ROP()`, `remote()`
- ★ `gdb` + `pwndbg` / `gef` — `context`, heap analysis
- ★ `checksec` — RELRO/Canary/NX/PIE before every challenge
- `ROPgadget` / `ropper` — `ROPgadget --binary ./pwn`
- `one_gadget libc.so`
- `libc-database` / libc.blukat.me — identify libc from a leak
- `patchelf` `seccomp-tools`
- `socat TCP-LISTEN:1337,reuseaddr,fork EXEC:./pwn` — local testing

```bash
checksec --file=./pwn; cyclic 200 > in; ./pwn < in; dmesg | tail
```

## 6. Misc / OSINT

- URL decode: `urllib.parse.unquote` (+ `%25` = double-encoded)
- Binary: `''.join(chr(int(b,2)) for b in s.split())`
- Python jail: `().__class__.__base__.__subclasses__()` + `getattr` + `__builtins__`
- Esoteric: brainfuck/whitespace interpreter, `pypykat`
- QR/barcode: `zbarimg`, `ffmpeg` to extract frames
- OSINT: `whois` `nslookup` `theHarvester` `amass` `subfinder` `shodan` `crt.sh` `waybackurls`
- Scan: `nmap -sV -sC -p- target`, `masscan`, `rustscan`
- Shell: `nc -lvnp 4444`, `nc target port`
- Coding: write the solver in Python, watch the time limit (precompute)

## 7. Mobile / APK

- Triage: `file app.apk`, SHA256, `aapt dump badging`, check for `dex?/so?/flutter?`
- Flutter: `lib/*/libapp.so` (Dart-AOT) + `blutter`/`reFlutter`, `AssetManifest.json`, assets `DPK2`
- Static: `jadx` / `apktool d`, `grep -r "hmac\|SEAL\|pity"`
- Dynamic: `adb install`, `frida -U -f pkg -l hook.js --no-pause`, `objection explore`
- Save: `shared_preferences` xml, HMAC recompute

## 8. Rust (optional)

- `rust/sunshine-tool` — zero-dependency binary triage: `strings` (ASCII + UTF-16LE, `--match`), `entropy` (`--block-size`), `hexdump` (`--offset`, `--length`). Guide: [[references/rust|references/rust.md]].
- Fast solvers: copy `templates/rust-solver/` (or `cargo new --bin`); crates: `rayon`, `num-bigint`/`rug`, RustCrypto, `reqwest`/`tokio`, `goblin`, `iced-x86`, `wasmparser`.
- Build the helper with `cargo build --release --manifest-path rust/sunshine-tool/Cargo.toml`; optional — the skill works fine without a Rust toolchain.
- Windows without the MSVC linker: `rustup toolchain install stable-x86_64-pc-windows-gnu`, then prefix cargo commands with `cargo +stable-x86_64-pc-windows-gnu`.

## One-shot install (Kali/Ubuntu)

```bash
sudo apt update && sudo apt install -y \
file binutils curl git unzip p7zip-full socat ncat netcat-openbsd \
exiftool binwalk foremost scalpel pngcheck upx-ufr \
steghide stegsolve zbar-tools qrencode \
wireshark tshark tcpdump capinfos \
sqlmap ffuf gobuster feroxbuster nikto nuclei hydra john hashcat \
radare2 strace ltrace gdb patchelf \
sagemath yafu msieve \
volatility3 sleuthkit autopsy testdisk photorec \
audacity sox ffmpeg poppler-utils mupdf-tools \
nmap masscan whois dnsrecon amass \
openssl jq xxd
pip install requests pwntools pycryptodome gmpy2 z3-solver scapy Pillow numpy matplotlib volatility3
gem install zsteg
```

## Bookmarks (no install)

- CyberChef, dCode, factordb.com, quipqiup.com, jwt.io, libc.blukat.me, gtfobins.github.io
