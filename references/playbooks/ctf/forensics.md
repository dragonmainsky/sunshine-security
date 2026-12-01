# Forensics

**When:** you have an image/audio/document/zip/pcap/memory dump/browser profile/game asset

## Ladder

1. `file`, `exiftool`, hash
2. magic + abnormal size (an image larger than its pixel data -> something appended?)
3. `binwalk -e`, carve `PK\x03\x04` after `IEND`, `foremost`
4. `strings -n 4` + grep the flag regex (fastest and most frequently successful)
5. stego: `zsteg`, `steghide`, LSB, bit-plane, `stegsolve`
6. nested zip: `python ${SKILL_DIR}/scripts/unzip_recursive.py nested.zip`
7. audio: spectrogram, SSTV, bandpass, stereo diff, speed 0.5x/2x
8. pcap: `tshark -q -z io,phs` first -> if it is plain HTTP, `strings` works immediately
9. memory: `volatility3` (`windows.pslist`, `filescan`, `dumpfiles`)
10. profile/browser: IndexedDB LevelDB, `History`, `Login Data` (sqlite)

## pcap workflow (this order saves time)

```bash
tshark -q -z io,phs -r cap.pcap                        # what stack
strings cap.pcap | grep -iE 'cspp\{|flag\{|pass'        # plaintext?
tshark -r cap.pcap -Y http -T fields -e http.file_data  # hex body
tshark -r cap.pcap -Y 'kerberos.msg-type==10' -T fields -e kerberos.SNameString
tshark -r cap.pcap -Y 'smb2.filename' -T fields -e smb2.filename -e ip.dst
```

- TLS -> look for the key in `SSLKEYLOGFILE`/nearby files; do not conclude it is unreadable yet
- exfil: measure timing (`frame.time_epoch`) to find the beacon interval

## Symptom -> path

| Symptom | Path |
|---|---|
| abnormally large image | appended zip / polyglot |
| metadata has a comment field | read text fields before GPS coordinates |
| long junk file | the flag is on one line -> strings + regex |
| `.kdbx` | `keepass2john` + hashcat |
| Kerberoast | TGS-REQ SPN -> hashcat 13100 |
| Teams/Slack | Chromium IndexedDB LevelDB -> `strings` / `plyvel` |
| UE IoStore `.pak/.ucas/.utoc` | `repak` / `UnrealPak -List` |

## Lessons

- `references/lessons/2026-cspp.md` (exif, polyglot, matryoshka, pcap plaintext, strings)
- `references/lessons/2026-stdio-quals.md` (pcap quiz, kdbx, kerberoast, Teams, IoStore, audio)
