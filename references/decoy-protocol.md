# Decoy Protocol — when the obvious path is bait

**When:** a promising path stops paying out, hints do not match what you see,
or a flag-shaped string fails on the portal.

Decoys are a design feature of modern CTFs. The cost is not the decoy itself,
it is the hour you spend believing it. This protocol keeps that hour short.

## Rules

1. **Read the brief literally.** Hints usually name the exact mechanism
   ("evil numbers", "the public API tells a different story", "user
   identities interact"). Clever reinterpretations cost more than they earn.
2. **Fingerprint before exploiting.** Version, header, build number, error
   page, `.action` URL. Version -> CVE -> chain beats blind fuzzing.
3. **Expect decoys; corroborate twice.** Stale credentials, fake flags,
   redacted endpoints and decoy tables are normal. Trust loot only when a
   second source agrees (a seeded row and a build-time file, a debrief and a
   flag file).
4. **Split flags exist.** A first bug that yields half a flag means there is a
   second bug; keep the chain going.
5. **Exact casing and exact bytes matter.** Submit the literal rendering
   (all caps, not title case); copy flags from output, never retype.
6. **Submit immediately.** A flag in the terminal is not a flag on the board.
   Recovered-but-unsubmitted is the cheapest way to lose points.
7. **A restricted evaluator is not the vulnerability.** If `{{7*7}}` works but
   every object payload cache-misses, it is a decoy wearing an SSTI costume.
8. **Prove "broken" carefully.** When a challenge has zero solves, exhaust
   the cheap checks, document what you tried, and report the artifact as
   broken - that is a result, not a failure.
9. **Park when the clock decides.** Cut losses, protect submitted points,
   screenshot the board, and come back with fresh eyes if time allows.

## Decoy shapes -> the test that settles it

| Decoy | Test |
|---|---|
| fake flag in a comment | does it match the portal's format and a real source? |
| stale credential in a config | try it once, then prefer the live env file |
| redacted API response at every level | compare responses across clearance levels |
| decoy table / card on a shared instance | corroborate against the seeded row or build file |
| template preview that only does math | object payload -> cache miss = restricted evaluator |
| flag-shaped string in a warm-up handout | submit only after the format check |
| "impossible" zero-solve challenge | exhaustive cheap checks + documented negative result |

## Self-check before concluding "unsolvable"

- [ ] Brief read to the end, literally?
- [ ] Version fingerprinted and CVE checked?
- [ ] Every extracted artifact grepped for the flag regex?
- [ ] Second-source corroboration attempted?
- [ ] Cheap channels exhausted (metadata, comments, backups, git history)?
- [ ] Negative result documented with exact commands?

## Lessons

- [[references/lessons/2026-asean-starquest|references/lessons/2026-asean-starquest.md]] (decoy discipline and honest dead ends)
