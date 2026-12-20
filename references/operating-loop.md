# Operating Loop — plan, budget, park

Read this file before starting the first challenge, every time. Why it exists: context gets compacted and the plan disappears, and "try once more" never ends.

## 0. Pre-flight (3 lines before any tool call)

```text
SKILL: sunshine-security v1
MODE: start | solve | writeup    OS: windows | linux | macos    FLAGFMT: unknown
PLAN: <path to create/read>
```

`FLAGFMT` may start as `unknown` (update it after the first recon). The first allowed tool call is `ctf.py` (menu) or `ctf.py start`.
If `PLAN` does not exist yet -> start the challenge first. **Never begin probing without a plan file.**

## 1. Queue state (once per session)

```bash
python ${SKILL_DIR}/scripts/ctf.py start --dir ./challenges/001_login --name login --cat web --points 100
python ${SKILL_DIR}/scripts/ctf.py board      # sorted by what should be solved
python ${SKILL_DIR}/scripts/ctf.py next       # next challenge to work on
```

`STATE.md` stores: `id | pts | cat | status | A(actions) | next action | blocker`
status = `new | active | parked | solved`. Never delete a row when parking — write the blocker instead.

**`--out` = the queue folder (where STATE.md lives), not the challenge folder.** If omitted, plan.py finds the nearest ancestor `STATE.md` of `--challenge` automatically.

**Choosing the next challenge:** highest `points / (1 + attempts)`, skip `parked` unless there is nothing else.
Never switch challenges just because one is stuck — park it properly first, then move.

**Session goal:** in the first 15 minutes get the cheapest flag (confirms env/credentials work + builds momentum), then climb toward more expensive challenges.

## 2. Per-challenge plan

```bash
python ${SKILL_DIR}/scripts/plan.py open --challenge ./challenges/001_login \
    --flag-format 'cspp{...}' --goal "get the flag from login"
python ${SKILL_DIR}/scripts/plan.py hyp  --challenge ./challenges/001_login --text "SQLi on the username field of /login"
python ${SKILL_DIR}/scripts/plan.py probe --challenge ./challenges/001_login \
    --hyp 1 --action "POST admin'-- -" --result "login succeeded, session obtained" --new-info yes
```

`open` prints `[state] <path>` showing which STATE.md is used — if the path is not the queue you want, pass `--out` yourself.
To work a challenge again (after closing it), use `plan.py reopen --challenge ...` — do not `add` over it.

`PLAN.md` stores: goal + flag format, sweep checklist, hypothesis table (budget 3 probes each), probe log, blocker.

**Sweep before the first hypothesis:** complete all 6 items in PLAN.md (or until you get the flag) — most CTF cases end at the sweep without firing a real exploit.

**After compaction / a new turn:** read `STATE.md` -> `PLAN.md` -> `README.md` in that order before doing anything.

**Fast lane (easy challenge):** if the 6-item sweep finishes in <=3 actions and yields the flag -> `plan.py probe ... --flag '<flag>'` (or `solve`) and go to Mode 2 immediately; no hypothesis needed.

## 3. Loop (one round = one action)

```text
RECON -> HYPOTHESIS (rank: fast+likely first) -> PROBE (one action only)
      -> VERDICT (did we get new information?) -> DECIDE (continue / change hyp / park)
```

Before firing a probe you must answer: "if the result is X, what do I do next; if it is Y, what do I do?" — cannot answer = not ready to fire.

## 4. What counts as "new information" (closed list)

Only these count as progress:
- a new endpoint / param / route
- a new file / artifact / decoded layer
- a new error class (not the same error again)
- new credentials / token / key / session
- new offset / address / struct layout / version
- a new service / port / container path

Anything else = **not new** -> increment the `noinfo` counter.

## 5. Budget (mandatory)

| Counter | Limit | When the limit is hit |
|---|---|---|
| probes per hypothesis | 3 | form a new hypothesis; do not repeat |
| actions per challenge | 20 | park + write the blocker |
| consecutive actions with no new information | 8 | stop immediately: re-rank or park |
| time per challenge | 20 minutes | park (unless a chain is clearly progressing) |

Show the budget in every update: `[H2/3 P1/3 A11/20 | noinfo 0]`

- `H<current>/<total>` = current hypothesis / number of hypotheses
- `P<used>/3` = probes used on the current hypothesis
- `A<used>/20` = actions on the whole challenge
- `noinfo` = consecutive probes without new information (reset to 0 on new info)

`plan.py probe` prints this line automatically — copy it into the update.

## 6. Park rule

park = record a one-line `blocker` + the latest evidence + untried hypotheses, then set status `parked`.
**Never abandon silently** — otherwise the next turn starts recon from scratch. Do not fire the same payload again after parking.

## 7. Red flags (if you think it, stop)

| Thought | Reality |
|---|---|
| "Let me try once more, maybe it works" | repeating a probe burns budget. Change one variable |
| "Let me read the whole docs file first" | grep for the term you need beats reading the whole thing |
| "Opening another tool might help" | 1 try = 1 action already spent; you must say why the current tool is insufficient, otherwise go back to it |
| "Switch approaches now, this path is probably stuck" | finish the 3 probes of the current hypothesis first |
| "Done" | no flag in tool output = not done |
| "Another skill might help more" | mid-challenge use only this category's playbook; consider other skills after park/solve |
| "The flag is probably..." | never guess, never retype from memory; copy from output |

## 8. Exploits must be files

Code longer than 1 line (or containing quotes/escapes/loops) -> write `exploit.py` in the challenge folder:

```bash
python exploit.py <target>          # rerunnable, editable, reusable in the writeup
```

Avoid one-liners with nested quotes on PowerShell — broken escaping is a fake dead-end that wastes time.

## 9. Pre-record flag gate

1. Format: take the regex from `challenge.json` / README; if unknown, look at examples from other challenges in the same event.
2. Copy straight from output; never retype; strip whitespace/newline; case-sensitive.
3. The user submits the flag on the platform. Record every result the user reports: `plan.py submit --challenge ... --result bad|ok` (the counter lives in PLAN.md).
4. More than 3 submissions is blocked unless `--force` and there is a genuinely new hypothesis.
5. User confirms it is correct -> `ctf.py flag --challenge ... --value '<flag>'` (validate the format + `plan.py solve`; never echo the flag value), then switch to Mode 2.
6. Wrong format or not yet confirmed -> do not record; go back and check the output/exploit.

## 10. Multi-agent

Spawn only when: >=3 unsolved challenges in different categories, the user asks, or a single challenge is stuck and there are 2-3 genuinely competing hypotheses.
1 worker = 1 challenge or 1 hypothesis. Template + contract: [[references/worker-prompt|references/worker-prompt.md]].
Only the coordinator records flags and writes the writeup.

## 11. Lesson capture (after solve or park)

1. Save 0–3 genuinely **new** lessons automatically (no approval needed): `Trigger -> Action (evidence: ...)`.
2. `ctf.py learn --text "Trigger -> Action" --source "<category> challenge"`; project notes use `--project`.
3. Use a generic lowercase source (e.g. `web challenge`) — never an event/challenge name, URL/hostname, or folder path; never include a flag / password / token / private key / real IP / PII.
4. `ctf.py learn` validates before any write and saves directly to `references/lessons/auto/YYYY-MM.md`; `skill_lint.py` privacy-scans the repo. `--ship` is a deprecated alias; **never overwrite a playbook automatically**.
