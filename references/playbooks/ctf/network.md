# Networking

**When:** you have a pcap/pcapng, DNS or flow logs, a netcat service, or the brief says "traffic", "exfil" or "covert channel"

## Aggregate before reading packets

1. `capinfos cap.pcap` then `tshark -q -z io,phs -r cap.pcap`
2. conversations/endpoints: `tshark -q -z conv,tcp -r cap` / `-z endpoints,udp` -> the odd port with many small packets is the channel
3. `strings cap.pcap | grep -iE 'flag\{|password|secret'` before any deep dive
4. list the handout files: keylog (`sslkeys.log` / `SSLKEYLOGFILE`), telemetry log, notes - they name the channel before you find it
5. filter HTTP success before payloads: `tshark -r cap -Y 'http.response.code == 200'` (thousands of 404s hide one hit)

## TLS is a settings change, not cryptanalysis

```bash
tshark -r traffic.pcapng -o tls.keylog_file:sslkeys.log
tshark -r traffic.pcapng -o tls.keylog_file:sslkeys.log \
  -Y tls.handshake.extensions_server_name \
  -T fields -e tls.handshake.extensions_server_name
```

- Keylog in the handout -> load it first; do not conclude the capture is unreadable.
- After decryption triage by SNI: a flow to a telemetry/update-looking domain speaking HTTP/2 is not browsing.
- No keylog -> look for weak RSA, a reused key, or plaintext on another port; the key always travels with the data somehow.

## DNS covert channels

- Many queries to one domain with long random subdomain labels -> exfiltration.
- Export in order: `tshark -r cap -Y 'dns.qry.name' -T fields -e dns.qry.name`
- Decode each label in sequence (try base32 first, then base64/hex). Still encrypted -> find the handshake token (label on the SYN/first record) and try a per-chunk keystream of `sha256(session_token + ':' + seq)`.
- TTL channel: `tshark -r cap -Y 'dns.flags.response == 1' -T fields -e dns.resp.ttl` -> one ASCII char per answer.
- Check TXT records, answer lengths and letter case (case-bit stego needs more than one mixed-case name).
- After decryption check `1f 8b` (gzip) / `78 da` (zlib) magic, then untar if needed.

## HTTP/2 + gRPC

- After TLS decryption filter `http2`: decode HPACK headers, split frames, parse gRPC data as a 5-byte prefix (compressed flag + length) followed by protobuf.
- Chunked protobuf upload -> order by the index/sequence field, concatenate, then check the first bytes for compression magic before inflating.
- Duplicate indexes with different per-packet fields -> those fields are noise, not cipher input.

## UDP and custom protocols

- One port carrying many small packets -> `tshark -r cap -Y 'udp.port == N' -T fields -e udp.payload`
- Parse the fixed header (magic, marker, seq, type); group by type, sort by seq, concatenate only the data type.
- Retransmissions -> dedupe by sequence number; prefer packets with a valid magic over corrupted ones.

## Timing and side channels

- `frame.time_epoch` deltas -> beacon interval, Morse, or time-based blind SQLi (only the delayed responses are true).
- Also try packet size, TTL, IP ID and TCP window size as carriers.

## Symptom -> path

| Symptom | Path |
|---|---|
| thousands of 404s, one 200 | filter `http.response.code == 200` |
| TLS everywhere + keylog | load the keylog, then triage by SNI |
| DNS labels look random | base32 chunks + handshake token -> per-chunk keystream |
| HTTP/2 looks like binary garbage | HPACK + gRPC frame parse |
| one UDP port, many small packets | header parse -> group by type -> order by seq |
| blind SQLi recorded in a pcap | measure POST -> response delay per position |
| only a handful of DNS answers | TTLs may be ASCII codes |

## Lessons

- [[references/lessons/2026-asean-starquest|references/lessons/2026-asean-starquest.md]] (covert channels over DNS, HTTP/2 gRPC, UDP chunks, timing; TLS keylog triage)

## Auto Lessons

- DNS answer TTLs encode ASCII -> read dns.resp.ttl in packet order and chr() each value
