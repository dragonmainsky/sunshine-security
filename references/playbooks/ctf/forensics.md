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
tcpdump -nn -A -r cap.pcap 'tcp port 21'                 # fallback if tshark missing; FTP control
# FTP passive 227 (h1,h2,h3,h4,p1,p2) -> data port = p1*256+p2
tcpdump -nn -tttt -A -r cap.pcap 'tcp port <data_port>'  # FTP data payload (STOR/RETR file content)
```

- TLS -> look for the key in `SSLKEYLOGFILE`/nearby files; do not conclude it is unreadable yet
- exfil: measure timing (`frame.time_epoch`) to find the beacon interval
- tshark missing -> use `tcpdump -nn -A -r` and `strings`; do not stop for a missing tool
- FTP: read port 21 control for USER/PASS, PASV/PORT, STOR/RETR; the PASV IP may be NAT-rewritten, so follow the observed data 4-tuple and extract its TCP payload
- SMTP: `tcpdump -nn -A -r cap.pcap 'tcp port 25'` -> inspect `DATA` for `begin 644` (uuencode) or base64; decode uuencode lines with `binascii.a2b_uu` (use `strings -n 3` to keep the 3-char `end` marker), then check magic bytes and unzip nested archives
- HTTP object: list unique `GET /...` paths from `strings`/`tcpdump`, grep `flag|forensic|filename|Content-Disposition`, then inspect request/response context of the suspicious path (`200 OK`, `Content-Type`, `Content-Length`, body) to extract a text/plain flag file
- DNS AXFR: `tcpdump -nn -vvv -r cap.pcap 'tcp port 53'` decodes DNS over TCP; locate `AXFR?` response records (`SOA/NS/A/CNAME`) and map the target IP to its A record owner/subdomain; `strings` may only show label fragments because DNS names are length-prefixed binary

## Log analysis workflow (access log)

- SQLi triage: URL-decode query/path before regex; match `union select`, `or '1'='1'`, `sleep(`, `benchmark(`; group hits by client IP. The injected parameter is inside the query value (e.g. `id`), not form buttons such as `Submit=Submit`. Compare status and response size with baseline; an access log has no body, so success is inference not proof.
- Brute-force triage: group by client IP + method + path + status; one IP with many `POST /login` 401s while other IPs have ~1 request is the source. Attack start time = first malicious attempt (first failed POST), not the earlier GET of the login page. A later protected endpoint 200 from the same IP indicates access; note the anomaly if there is no successful login POST.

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
| FTP capture | control channel 21 -> `PASV`/`PORT` -> data port -> `tcpdump -A` payload |
| PostgreSQL 5432 with credentials | use `psql` or Python venv + `pg8000`; enumerate `pg_database` -> `information_schema.tables/columns` -> sample rows |
| netcat listener trigger on internal port | if external `nc` hangs in `SYN-SENT`, run inside target shell: `dd if=/dev/zero bs=1M count=2 \| nc 127.0.0.1 PORT`; for message triggers use `printf 'message\n' \| nc ...` with trailing newline; then check `/tmp` for randomized `flag_*.txt` |
| registry hives + `setupapi` log | USB history: parse ShellBags (BagMRU) - deleted folders persist |
| `$MFT` + EVTX + `$LogFile` | decode 4688 EncodedCommand -> ADS -> base64 -> XOR with the `$FILE_NAME` FILETIME (SI may be timestomped) |
| PNG/JPEG with a suspicious size | `python ${SKILL_DIR}/scripts/stego_carve.py scan img.png` -> carve the trailer |

## Lessons

- [[references/lessons/2026-cspp|references/lessons/2026-cspp.md]] (exif, polyglot, matryoshka, pcap plaintext, strings)
- [[references/lessons/2026-stdio-quals|references/lessons/2026-stdio-quals.md]] (pcap quiz, kdbx, kerberoast, Teams, IoStore, audio)

## Auto Lessons

- Metadata that varies (TLD spelling, stream IDs, trailers) -> test provenance (checksum/PRNG correlation) before using it as key material
- PDF text extraction without poppler -> qpdf --qdf --object-streams=disable, then regex the (...) Tj strings in order
- Random-data container scans -> count a magic-header match as a hit only when the decompressed stream fully validates; a zlib header can pass the mod-31 filter by chance
- DNS case-bit stego -> count uppercase letters first; if only one literal name is mixed-case the case channel carries nothing
- Exhausted key batteries -> try challenge-identity strings (title, slug, domain names) as key material before concluding the payload is unreadable
- DNS tunnel chunk payloads look random -> find the handshake (syn) record's session token and try per-chunk keystream = SHA-256(session:seq_decimal) before assuming the payload is unrecoverable
- Multiple session ids or typosquatted tunnel domains -> follow the session announced by the handshake record, treat other streams as decoys, and de-duplicate retransmitted chunks by sequence number
- After per-chunk XOR decryption check the 1f 8b magic -> gzip inflate then list/extract tar members to recover the embedded report and token
