# Forensics

**When:** ได้ไฟล์ภาพ/เสียง/เอกสาร/zip/pcap/memory dump/browser profile/game asset

## Ladder

1. `file`, `exiftool`, hash
2. magic + ขนาดผิดปกติ (ภาพใหญ่เกินพิกเซล -> มีอะไรต่อท้าย?)
3. `binwalk -e`, carve `PK\x03\x04` หลัง `IEND`, `foremost`
4. `strings -n 4` + grep flag regex (เร็วและได้ผลบ่อยสุด)
5. stego: `zsteg`, `steghide`, LSB, bit-plane, `stegsolve`
6. zip ซ้อน: `python ${SKILL_DIR}/scripts/unzip_recursive.py nested.zip`
7. audio: spectrogram, SSTV, bandpass, stereo diff, speed 0.5x/2x
8. pcap: `tshark -q -z io,phs` ก่อน -> ถ้าเป็น HTTP ธรรมดา `strings` ได้เลย
9. memory: `volatility3` (`windows.pslist`, `filescan`, `dumpfiles`)
10. profile/browser: IndexedDB LevelDB, `History`, `Login Data` (sqlite)

## pcap workflow (ลำดับนี้ประหยัดเวลา)

```bash
tshark -q -z io,phs -r cap.pcap                        # stack อะไร
strings cap.pcap | grep -iE 'cspp\{|flag\{|pass'        # plaintext?
tshark -r cap.pcap -Y http -T fields -e http.file_data  # hex body
tshark -r cap.pcap -Y 'kerberos.msg-type==10' -T fields -e kerberos.SNameString
tshark -r cap.pcap -Y 'smb2.filename' -T fields -e smb2.filename -e ip.dst
```

- TLS -> หา key ใน `SSLKEYLOGFILE`/ไฟล์ข้างเคียง อย่าเพิ่งสรุปว่าอ่านไม่ได้
- exfil: วัด timing (`frame.time_epoch`) เพื่อหา beacon interval

## อาการ -> ทาง

| อาการ | ทาง |
|---|---|
| ภาพใหญ่ผิดปกติ | appended zip / polyglot |
| metadata มีช่อง comment | อ่าน text field ก่อนพิกัด GPS |
| ไฟล์ junk ยาว | flag อยู่บรรทัดเดียว -> strings + regex |
| `.kdbx` | `keepass2john` + hashcat |
| Kerberoast | TGS-REQ SPN -> hashcat 13100 |
| Teams/Slack | Chromium IndexedDB LevelDB -> `strings` / `plyvel` |
| UE IoStore `.pak/.ucas/.utoc` | `repak` / `UnrealPak -List` |

## Lessons

- `references/lessons/2026-cspp.md` (exif, polyglot, matryoshka, pcap plaintext, strings)
- `references/lessons/2026-stdio-quals.md` (pcap quiz, kdbx, kerberoast, Teams, IoStore, audio)
