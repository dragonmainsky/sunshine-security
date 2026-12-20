# Cryptography

**When:** you have a string / key file / RSA parameters / ciphertext / hash

## Classify first (follow this order, do not skip)

| Shape | Likely | Action |
|---|---|---|
| `%25`, `%2F` mixed in | double URL encoding | `unquote` twice |
| long `A-Za-z0-9+/=`, length divisible by 4 | Base64 | decode |
| long `A-Z2-7=`, length divisible by 8 | Base32 | decode |
| no `0 O I l`, 20+ chars | Base58 | `b58decode` |
| contains `? & . @ ]`, length not divisible by 5 | Base85/Ascii85 | `a85decode` |
| `0-9a-f` pairs, even length | Hex | `bytes.fromhex` |
| ASCII mixed with special characters | ROT47 | manual `codecs` |
| `0/1` groups of 8 | Binary | `chr(int(b,2))` |
| mixed upper/lower letters, spaces between words | Caesar/ROT/Atbash/Vigenère | brute per the table below |
| `n e c` / PEM | RSA | checklist below |
| ciphertext length is a multiple of 16 | AES block | check the mode |
| `q`, `n`, `m`, `A`, `b` (KEM public data) | LWE / lattice | strip any known bias, embed, LLL |
| two ciphertexts/tickets with the same nonce | GCM/CTR nonce reuse | recover the keystream (and the GHASH key for GCM) |

## Classic ciphers — brute before thinking

- **Caesar:** brute all 26 shifts on header+body (do not drop the header)
- **ROT13:** `codecs.decode(s,'rot_13')` in one shot
- **Atbash:** `a<->z` in one shot
- **Vigenère:** if the format is known (`cspp{...}`) -> `K = C - P` from the header gives the key, then decrypt the whole line
- In every case: verify the result with the flag regex, not by eye

## RSA checklist (ordered by likelihood)

1. Can `n` be factored? -> `factordb` -> `yafu`/`msieve`
2. Small `e` (3/5/17) and `m^e < n` -> take the e-th root
3. `e` not coprime with `phi(n)` -> find `d` via `gcd`
4. `n` repeats across challenges (common modulus) -> extended gcd
5. `p`,`q` close together -> Fermat factorization
6. `dp`/`dq` leak -> Franklin-Reiter / partial key
7. Wiener (small `d`) -> continued fractions
8. Oracle (padding/parity) -> Bleichenbacher / LSB oracle loop

## AES / stream

- ECB: repeated blocks? (`Counter` over 16-byte chunks) -> byte-at-a-time
- CBC: bit-flip in the previous block, controllable IV
- CTR/stream: nonce reuse -> XOR two ciphertexts
- RNG with custom constants (Dual_EC): if we can choose `P,Q`, the backdoor is ours

## Commands

```bash
python ${SKILL_DIR}/scripts/tool_manager.py install factordb
python ${SKILL_DIR}/tools/factordb.py 123456789012345678901
python -c "import base64;print(base64.b64decode('...'))"
hashid '<hash>'   # or hash-identifier
```

## Lessons

- [[references/lessons/2026-cspp|references/lessons/2026-cspp.md]] (Caesar/ROT13/Atbash/Vigenère/binary/zero-width — consolidated)
- [[references/lessons/2026-stdio-quals|references/lessons/2026-stdio-quals.md]] (adaptive ECB, Dual_EC, codec chain, lore-as-key)

## Auto Lessons

- AES-GCM token forgery -> fixed nonce lets you XOR known plaintext with ciphertext to recover the CTR keystream and forge a JSON role; if the verifier ignores the authentication tag boolean, reuse the tag and match the cookie's octal-escaped semicolon format
- Known-plaintext XOR on an LCG keystream cipher -> XOR plaintext with ciphertext to recover consecutive 64-bit state outputs (respect little-endian), solve a and c mod 2^64 from state differences, then continue the LCG to decrypt later/emergency packets and verify with printable JSON (evidence: crypto challenge)
- AES-GCM nonce reuse across two captured tickets -> XOR the ciphertexts to confirm the same keystream (ct1^ct2 == pt1^pt2), solve the GHASH difference polynomial in GF(2^128) for candidate H roots (equal lengths cancel the length block), recover S=T1^GHASH_H(C1), then forge ciphertext+tag for a chosen command under the reused nonce (evidence: crypto challenge)
- LWE public key whose secret coefficients have a known bias plus tiny ternary noise -> strip the bias from b to get b'=A*s'+e, run LLL and Babai CVP on the q-ary lattice A*Z^n + q*Z^m to recover the short secret, verify the error bound, then decapsulate to get the shared secret and decrypt the payload (evidence: crypto challenge)
