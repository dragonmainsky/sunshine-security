# 2026 — ASEAN StarQuest CTF (case study)

A sanitized study of a public competitor writeup: the techniques that worked,
the decoys that cost time, and the process lessons worth carrying into the
next event. Flags are masked as `FLAG{...}`; hosts, tokens and personal
details are omitted.

## Meta-pattern of the whole event

- Every category rewarded the same loop: read the brief literally, fingerprint
  cheaply, expect decoys, corroborate the loot twice.
- No exploit needed a clean shell. Output was exfiltrated sideways: redirect
  headers, app descriptions, linked database servers, session messages.
- The writeup is honest about the misses: two solves without preserved steps,
  one challenge unsolved, one flag recovered but never submitted.

## Cryptography — usage failures, not broken math

- LCG keystream: XOR five known-plaintext packets to recover consecutive
  64-bit states, solve `a` and `c` mod 2^64 from state differences, roll the
  generator forward and decrypt the emergency packet.
- AES-GCM: two tickets reused a nonce -> recover the GHASH key H, forge a
  valid tag for a chosen ticket, open the vault.
- LWE KEM: the secret was `bias + tiny ternary` -> subtract the bias, build a
  Kannan embedding, LLL-reduce, verify the short vector by the error bound,
  then decapsulate.
- Pattern: in a CTF, "post-quantum" usually means "lattice, but flawed", and a
  GCM challenge is checked for nonce reuse before anything else.

## Steganography — carriers, not magic

- Polyglot trailer: a full ZIP after PNG `IEND` (PNG decoders stop at IEND,
  ZIP readers parse backwards from the end-of-central-directory).
- Keyed LSB: plain LSB read gave garbage -> carrier pixels were ordered by a
  PRNG-seeded matrix; read in the generated order.
- Ultrasonic FSK: a telemetry log named the band (18.5-20.5 kHz), the burst
  window and two carriers; spectrogram, demodulate the stronger tone per
  symbol, sync on the preamble.
- A JPEG comment can hold the archive password; an empty `steghide` password
  is worth trying before brute force.

## Reverse engineering — simplify first

- DFA validator: key format plus no strings -> extract the transition table
  and walk to the unique accepting path instead of brute-forcing 10^12 keys.
- Custom VM: map the dispatch loop, write a disassembler for the bytecode,
  read the checks like normal code, invert them.
- JIT + MBA: lift the expressions, simplify symbolically, discover eight
  linear equations over 32-bit words, check the determinant is odd, solve mod
  2^32.
- Obfuscation changes how code looks, not what it computes.

## Networking — find the channel, then parse it

- Aggregate first: protocol hierarchy and conversations expose the one odd
  port before any payload is read.
- TLS with a keylog is a settings change: load it, then triage flows by SNI.
- DNS exfil: base32 labels in sequence, per-chunk keystream derived from a
  handshake token and the sequence number, then gzip + tar.
- HTTP/2 gRPC: protobuf chunks ordered by index, concatenated, zlib-inflated
  after the magic check.
- UDP custom protocol: fixed header (magic, marker, seq, type), group by type,
  order by sequence, concatenate.
- Time-based blind SQLi inside a capture: only the delayed responses are the
  true condition; sorting by delay rebuilds the flag.

## Mobile — assets first, ABI choice second

- If the app decrypts an asset at runtime, every ingredient is in the APK:
  token, salt and derivation in the dex -> decrypt offline, no emulator.
- A tiny dex plus an encrypted stage and a native loader -> reverse the key
  derivation in the `.so`, decrypt the next dex statically.
- APK ships arm64 and x86_64 -> reverse the x86_64 build: same logic,
  friendlier instruction set.
- Deep links, JNI S-box/checksum and DRM guards: recover the transform,
  invert it, validate against the real ciphertext.

## Forensics — the disagreement is the clue

- Registry hives + `setupapi` log = USB history: ShellBags remember folders
  opened in Explorer even after deletion.
- `$MFT` + EVTX + `$LogFile`: event 4688 encoded PowerShell -> alternate data
  stream -> base64 -> XOR with a FILETIME. The standard-information times were
  timestomped; the `$FILE_NAME` time from the real record decrypted it.
- Deleted is not gone; a zeroed archive header is a repair job, not a dead end
  (`python ${SKILL_DIR}/scripts/stego_carve.py repair`).
- Polyglot images: compare the logical end with the file size before trusting
  the extension.

## Web — fingerprint, then chain

- Every challenge leaked its stack somewhere cheap: a login page, a JSON
  endpoint, `.action` URLs, a `Server:` header. Version -> CVE -> chain.
- Chains seen: a mail server force-reset plus hub command mount; a BI app
  reset-password SQLi to plant an admin session, then an H2 deserialization
  gadget for blind RCE; Struts `redirect:` OGNL; Apache `mod_proxy` SSRF
  (`unix:` + long socket path + `|http://...`) chained with an unsigned JWT;
  MSSQL linked server + `IMPERSONATE` + scoped `xp_cmdshell`.
- Exfiltrate sideways when execution is blind: write command output into a
  collection description, a redirect header or a database table and read it
  back.
- Decoys everywhere: stale credentials, fake flags, redacted endpoints, a
  restricted evaluator wearing an SSTI costume. Real loot was corroborated by
  a second source.
- Split flags: the first bug is never the whole solve.
- A rate limiter keyed on a password field is defeated by a unique value per
  request; a forged session that occasionally 401s is retried.

## OSINT — elimination with notes

- Inventory every visible element first (crosswalk pattern, school, guard
  booth, building shape, signs, parking strip).
- Reverse image and geolocation sites give a city at best; treat every
  coordinate as unconfirmed until Street View matches.
- Keep a falsified-locations list so no corner is checked twice; mine
  institutional categories near the elements (schools, telecom exchanges,
  libraries, welfare halls, substations).
- The readable answer may not be the sign you stared at: the shop behind the
  unreadable sign was the target.
- Exact casing matters on the portal: the literal all-caps rendering was
  accepted where title case was rejected.

## Dead ends worth naming

- A template preview that evaluates `{{7*7}}` but cache-misses on every object
  is a restricted evaluator, not SSTI. Stop treating it as the intended path.
- Exhaustive JPEG stego (segments, bit planes, LSB variants, steghide with
  thousands of passwords) on a zero-solve challenge is evidence the artifact
  is broken — proving that carefully is a result.
- A flag in the terminal is not a flag on the board: submit before moving on.

## Process lessons

- Read the brief literally; the hint usually describes the exact mechanism.
- Fingerprint first: recon is the first half of the exploit.
- Expect decoys and corroborate twice.
- Park blocked challenges: breadth wins a jeopardy day.
- When the clock starts deciding, cut losses and protect submitted points.
