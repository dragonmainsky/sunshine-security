# Misc / OSINT / Jail

**When:** it is none of the 6 categories above — puzzles, multi-layer encoding, coding, jail, OSINT, blockchain, prompt injection

## Ladder

1. Identify the data type: charset, length, bit groups, invisible characters
2. Decode one layer at a time and **record what each layer produced** (the next layer usually hints in the output)
3. If it is text: acrostic (first letters), first-letter, capitalized words, numbers in the content
4. zero-width (`U+200B`=0, `U+200C`=1) -> 8 bits per byte
5. jail: `().__class__.__base__.__subclasses__()`, `getattr`, `__builtins__`, `breakpoint`
6. coding/algorithm -> write the solver in Python, watch the time limit (precompute)
7. OSINT: reverse image, metadata, username pivot, Discord/Telegram archive, Wayback
8. audio/QR: `zbarimg`, SSTV (`qsstv`), spectrogram
9. session/gate: inspect the API that sets the cookie, then call the flag endpoint (`requests.Session`)
10. blockchain: read tx input/data, contract storage, event logs

## OSINT geolocation (photo -> place)

- Inventory every visible element before searching: crosswalk pattern, school, guard booth, building shape, signs, parking strip.
- Reverse image first, then geolocation sites; a city-level guess is unconfirmed until Street View matches element by element.
- Write down every dead corner; re-checking one is pure waste, and the list is what makes the ending possible.
- Mine institutional categories near the elements: schools, telecom exchanges, libraries, welfare halls, substations, parking lots.
- The answer may not be the sign you stared at: the shop behind an unreadable sign was the target.
- Exact casing matters on the portal: try the literal all-caps rendering as well as title case.

## Symptom -> path

| Symptom | Path |
|---|---|
| `01100011 ...` | binary -> ascii |
| text looks normal but is oddly long | zero-width / homoglyph |
| a strange poem/paragraph | acrostic |
| multiple chained codecs | follow the file order; this layer's hint points to the next |
| `assert any(...)` in solve.py | stub -> no real solver yet, do not wait for CI |
| lore/characters in the challenge | those words are the key (names, dates, quotes) |

## Commands

```bash
python -c "print(''.join(chr(int(b,2)) for b in open('f').read().split()))"
zbarimg qr.png
python -c "import unicodedata,sys;print([hex(ord(c)) for c in open('f',encoding='utf-8').read() if ord(c)>127])"
```

## Lessons

- [[references/lessons/2026-cspp|references/lessons/2026-cspp.md]] (binary, acrostic, zero-width, matryoshka, codec)
- [[references/lessons/2026-stdio-quals|references/lessons/2026-stdio-quals.md]] (codec chain, lore-as-key, session gate, audio)

## Auto Lessons

- Table of hex bytes next to row indices -> decode each byte as ASCII and keep only even-popcount indices (evil numbers) to reveal the hidden message
