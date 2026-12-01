#!/usr/bin/env python3
"""plan.py - persistent queue + per-challenge plan for CTF solving.

Why: context gets compacted, plans get forgotten, and "one more try" never
ends. This keeps the plan and the budget in plain files on disk.

Files:
    <out>/STATE.md            queue (all challenges, status, actions, blocker)
    <challenge>/PLAN.md       hypotheses, probe log, budgets, blockers

Counters live in an HTML comment JSON blob so files stay human-readable.

Usage:
    plan.py init   --out ./challenges
    plan.py add    --out ./challenges --id 001 --name login --cat web --points 100
    plan.py board  --out ./challenges [--json]
    plan.py next   --out ./challenges [--json]
    plan.py open   --challenge ./challenges/001_login
    plan.py hyp    --challenge ... --text "SQLi at /login username"
    plan.py probe  --challenge ... --hyp 1 --action "..." --result "..." --new-info yes [--flag 'FLAG{...}']
    plan.py reopen --challenge ...
    plan.py park   --challenge ... --blocker "WAF blocks UNION"
    plan.py solve  --challenge ... --flag 'cspp{...}'
    plan.py submit --challenge ... --result bad|ok [--force]
    plan.py status --challenge ...
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

if sys.platform == "win32":
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8")
        except Exception:
            pass

BUDGET = {"probes": 3, "actions": 20, "noinfo": 8, "minutes": 20}
FLAG_HINT = re.compile(r"\b[A-Za-z][A-Za-z0-9_]{1,24}\{[^}\n]{3,100}\}")
PLAN_RE = re.compile(r"<!-- plan: (\{.*?\}) -->", re.S)
STATE_RE = re.compile(r"<!-- state: (\[.*?\]) -->", re.S)

PLAN_TMPL_HEAD = "# PLAN {id}_{name}\n\n"
STATE_TMPL_HEAD = "# STATE — CTF queue\n\n"
SWEEP = [
    "git history (`git log --all -p -- '*'`)",
    "backup dirs (`/_baks/`, `/_backup/`, `*.bak`, `*~`)",
    "`src/` + README hint read to the end",
    "metadata (`exiftool` / `challenge.json`)",
    "strings + flag regex",
    "hint in challenge.json",
]


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def normalize_flag_format(fmt):
    """Accept 'cspp\\{...\\}' as typed in shell docs and store 'cspp{...}'."""
    if not fmt:
        return "unknown"
    return str(fmt).strip().replace("\\{", "{").replace("\\}", "}")


def load_plan(challenge: Path):
    p = challenge / "PLAN.md"
    if not p.exists():
        raise SystemExit("[!] no PLAN.md in %s -> run: plan.py open --challenge %s" % (challenge, challenge))
    m = PLAN_RE.search(p.read_text(encoding="utf-8"))
    if not m:
        raise SystemExit("[!] PLAN.md has no <!-- plan: ... --> block: %s" % p)
    return json.loads(m.group(1))


def save_plan(challenge: Path, d):
    (challenge / "PLAN.md").write_text(render_plan(d), encoding="utf-8")


def cell(v):
    return str(v).replace("|", "\\|").replace("\n", " ")


def resolve_out(a):
    """Queue dir: explicit --out, else nearest ancestor of --challenge with STATE.md."""
    if getattr(a, "out", None):
        return Path(a.out)
    ch = Path(a.challenge).resolve()
    for parent in [ch] + list(ch.parents):
        if (parent / "STATE.md").exists():
            return parent
    return ch.parent


def render_plan(d):
    ch = d["hyps"][-1] if d["hyps"] else {"id": 0, "probes": 0}
    out = [PLAN_TMPL_HEAD.format(**d)]
    out.append("<!-- plan: %s -->\n" % json.dumps(d, ensure_ascii=False))
    out.append("**Goal:** %s  \n" % (d.get("goal") or "get the flag for this challenge"))
    out.append("**Flag format:** %s  \n" % d.get("flag_format", "unknown"))
    out.append("**Status:** %s · A%d/%d · noinfo %d · submits %d  \n" % (
        d["status"], d["actions"], BUDGET["actions"], d["noinfo"], d["submits"]))
    out.append("\n## Sweep (step 0)\n")
    for i, item in enumerate(SWEEP, 1):
        done = "x" if i in d.get("sweep_done", []) else " "
        out.append("- [%s] %s\n" % (done, item))
    out.append("\n## Hypotheses\n\n| # | hypothesis | status | probes |\n|---|---|---|---|\n")
    for h in d["hyps"]:
        out.append("| H%d | %s | %s | %d/%d |\n" % (
            h["id"], cell(h["text"]), h["status"], h["probes"], BUDGET["probes"]))
    if not d["hyps"]:
        out.append("| - | (none yet — add one with plan.py hyp) | - | - |\n")
    out.append("\n## Probe log\n\n| time | H | action | result | new info |\n|---|---|---|---|---|\n")
    for row in d["log"][-30:]:
        out.append("| %s | H%s | %s | %s | %s |\n" % tuple(cell(x) for x in row))
    if not d["log"]:
        out.append("| - | - | - | - | - |\n")
    out.append("\n## Blockers\n")
    if d["blockers"]:
        for b in d["blockers"]:
            out.append("- %s\n" % b)
    else:
        out.append("- none\n")
    return "".join(out)


def budget_line(d):
    h = d["hyps"][-1] if d["hyps"] else {"id": 0, "probes": 0}
    return "[H%d/%d P%d/%d A%d/%d | noinfo %d]" % (
        h["id"], len(d["hyps"]), h["probes"], BUDGET["probes"],
        d["actions"], BUDGET["actions"], d["noinfo"])


def warnings(d):
    out = []
    if d["hyps"] and d["hyps"][-1]["probes"] >= BUDGET["probes"]:
        out.append("hypothesis H%d used %d probes -> form a new hypothesis (do not repeat)" % (
            d["hyps"][-1]["id"], BUDGET["probes"]))
    if d["noinfo"] >= BUDGET["noinfo"]:
        out.append("%d consecutive actions with no new information -> park or re-rank" % d["noinfo"])
    if d["actions"] >= BUDGET["actions"]:
        out.append("%d actions reached -> park + write the blocker" % BUDGET["actions"])
    if d.get("started"):
        try:
            mins = (datetime.now() - datetime.strptime(d["started"], "%Y-%m-%d %H:%M")).total_seconds() / 60
            if mins >= BUDGET["minutes"] and d["status"] in ("active", "new"):
                out.append("%.0f minutes used (limit %d) -> park unless a chain is clearly progressing" % (
                    mins, BUDGET["minutes"]))
        except ValueError:
            pass
    if d["submits"] >= 3 and d["status"] != "solved":
        out.append("%d submissions -> a new hypothesis is required before the next submit (--force)" % d["submits"])
    return out


# ---------------------------------------------------------------- state file

def load_state(out: Path):
    p = out / "STATE.md"
    if not p.exists():
        return []
    m = STATE_RE.search(p.read_text(encoding="utf-8"))
    return json.loads(m.group(1)) if m else []


def render_state(rows):
    out = [STATE_TMPL_HEAD, "<!-- state: %s -->\n\n" % json.dumps(rows, ensure_ascii=False)]
    out.append("| id | pts | cat | status | A | next action | blocker |\n|---|---|---|---|---|---|---|\n")
    for r in rows:
        out.append("| %s | %d | %s | %s | %d | %s | %s |\n" % (
            cell(r["id"]), r["points"], cell(r["cat"]), r["status"], r["actions"],
            cell(r.get("next", "")), cell(r.get("blocker", ""))))
    if not rows:
        out.append("| - | - | - | - | - | - | - |\n")
    return "".join(out)


def save_state(out: Path, rows):
    out.mkdir(parents=True, exist_ok=True)
    (out / "STATE.md").write_text(render_state(rows), encoding="utf-8")


def upsert_state(out: Path, d):
    rows = load_state(out)
    chal = str(Path(d["dir"]).as_posix()) if d.get("dir") else ""
    for r in rows:
        if r["id"] == d["id"]:
            r.update(status=d["status"], actions=d["actions"],
                     dir=(str(Path(d["dir"]).as_posix()) if d.get("dir") else r.get("dir", "")),
                     next=(d["hyps"][-1]["text"] if d["hyps"] else r.get("next", "")),
                     blocker=(d["blockers"][-1] if d["blockers"] else ""))
            break
    else:
        rows.append({
            "id": d["id"], "name": d.get("name", ""), "cat": d.get("cat", ""),
            "points": d.get("points", 0), "status": d["status"], "actions": d["actions"],
            "dir": chal,
            "next": (d["hyps"][-1]["text"] if d["hyps"] else "sweep"),
            "blocker": "",
        })
    save_state(out, rows)


def score(r):
    return r.get("points", 0) / (1 + r.get("actions", 0))


# ---------------------------------------------------------------- commands

def cmd_init(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if not (out / "STATE.md").exists():
        save_state(out, [])
    print("[ok] %s" % (out / "STATE.md"))
    print("Next: plan.py add --out %s --id 001 --name <name> --cat <cat> --points <n>" % out)


def cmd_add(a):
    out = Path(a.out)
    rows = load_state(out)
    new_dir = str(Path(a.dir).resolve()) if a.dir else ""
    for r in rows:
        if r["id"] == a.id:
            r.update(name=a.name, cat=a.cat, points=a.points)
            if new_dir:
                r["dir"] = new_dir
            break
    else:
        rows.append({"id": a.id, "name": a.name, "cat": a.cat, "points": a.points,
                     "status": "new", "actions": 0, "dir": new_dir, "next": "sweep", "blocker": ""})
    save_state(out, rows)
    print("[ok] queue: %d entries" % len(rows))


def cmd_board(a):
    rows = load_state(Path(a.out))
    rows.sort(key=lambda r: (-score(r), r["id"]))
    if a.json:
        summary = {"total": len(rows), "new": 0, "active": 0,
                   "parked": 0, "solved": 0}
        for r in rows:
            st = r.get("status", "new")
            summary[st] = summary.get(st, 0) + 1
        print(json.dumps({"rows": rows, "summary": summary}, ensure_ascii=False))
        return
    print("  id  pts  cat      status   A   score  next")
    for r in rows:
        print("%4s %4d  %-8s %-8s %2d  %5.1f  %s" % (
            r["id"], r["points"], r["cat"][:8], r["status"], r["actions"],
            score(r), r["next"][:44]))
    active = [r for r in rows if r["status"] == "active"]
    if active:
        print("\nactive: %s -> %s" % (active[0]["id"], active[0].get("dir") or "(no dir)"))


def cmd_next(a):
    rows = [r for r in load_state(Path(a.out))
            if r.get("status") not in ("solved", "parked")]
    rows.sort(key=lambda r: (-score(r), r["id"]))
    row = rows[0] if rows else None
    if getattr(a, "json", False):
        print(json.dumps({"row": row}, ensure_ascii=False))
    elif row:
        print("%s  %s  %s  %s pts  dir=%s" % (
            row["id"], row.get("name", ""), row.get("cat", ""),
            row.get("points", 0), row.get("dir", "")))
    else:
        print("[i] no active challenge -> start one")


def cmd_open(a):
    ch = Path(a.challenge).expanduser().resolve()
    p = ch / "PLAN.md"
    exists = p.exists()
    if exists:
        d = load_plan(ch)
        print("[i] PLAN.md already exists -> reopen")
        d["status"] = "active"
    else:
        ch.mkdir(parents=True, exist_ok=True)
        parts = ch.name.split("_", 1)
        d = {
            "id": parts[0] if parts and parts[0].isdigit() else ch.name,
            "name": parts[1] if len(parts) > 1 else ch.name,
            "cat": "", "points": 0, "status": "active", "actions": 0, "noinfo": 0,
            "submits": 0, "started": now(), "goal": "", "flag_format": "unknown",
            "dir": str(ch), "hyps": [], "log": [], "blockers": [], "sweep_done": [],
        }
    if not exists and getattr(a, "id", None):
        d["id"] = a.id
    if getattr(a, "name", None):
        d["name"] = a.name
    if getattr(a, "cat", None):
        d["cat"] = a.cat
    if getattr(a, "points", None) is not None:
        d["points"] = a.points
    if getattr(a, "flag_format", None):
        new_fmt = normalize_flag_format(a.flag_format)
        if new_fmt != "unknown" or d.get("flag_format", "unknown") == "unknown":
            d["flag_format"] = new_fmt
    if getattr(a, "goal", None):
        d["goal"] = a.goal
    out = resolve_out(a).resolve()
    d["queue"] = str(out)
    save_plan(ch, d)
    upsert_state(out, d)
    print("[ok] %s" % p)
    print("[state] %s" % (out / "STATE.md"))
    print(budget_line(d))
    print("Read in order: STATE.md -> PLAN.md -> README.md")
    print("Next: grep the flag regex from README/challenge.json, then complete all 6 sweep items")


def cmd_hyp(a):
    ch = Path(a.challenge)
    d = load_plan(ch)
    if d["hyps"] and d["hyps"][-1]["probes"] < BUDGET["probes"]:
        print("[!] H%d still has probes left — use them before adding a new hypothesis" % d["hyps"][-1]["id"])
    hid = (d["hyps"][-1]["id"] + 1) if d["hyps"] else 1
    d["hyps"].append({"id": hid, "text": a.text, "status": "open", "probes": 0})
    d["status"] = "active"
    if not d.get("started"):
        d["started"] = now()
    save_plan(ch, d)
    upsert_state(resolve_out(a), d)
    print("[ok] H%d: %s" % (hid, a.text))
    print(budget_line(d))


def cmd_probe(a):
    ch = Path(a.challenge)
    d = load_plan(ch)
    if not d["hyps"]:
        raise SystemExit("[!] no hypothesis yet -> plan.py hyp --text '...'")
    if a.hyp is not None:
        ids = [h["id"] for h in d["hyps"]]
        if a.hyp not in ids:
            raise SystemExit("[!] no such hypothesis H%s (have %s)" % (a.hyp, ids))
        if d["hyps"][-1]["id"] != a.hyp:
            print("[!] note: H%s is not the latest hypothesis — normally probe H%d" % (a.hyp, d["hyps"][-1]["id"]))
        h = [x for x in d["hyps"] if x["id"] == a.hyp][0]
    else:
        h = d["hyps"][-1]
    new = str(a.new_info).lower() in ("yes", "y", "1", "true")
    h["probes"] += 1
    if h["probes"] >= BUDGET["probes"] and h["status"] == "open":
        h["status"] = "exhausted"
    d["actions"] += 1
    d["noinfo"] = 0 if new else d["noinfo"] + 1
    d["log"].append([now(), h["id"], a.action, a.result, "yes" if new else "no"])
    for i in a.sweep or []:
        if str(i).isdigit() and int(i) not in d["sweep_done"]:
            d["sweep_done"].append(int(i))
    if d["status"] == "new":
        d["status"] = "active"
    save_plan(ch, d)
    upsert_state(resolve_out(a), d)
    print(budget_line(d))
    if a.flag:
        mark_solved(ch, d, a.flag, resolve_out(a))
        return
    if not a.flag and FLAG_HINT.search(a.result or ""):
        print("[!] result contains a flag-like string -> confirm from output, then rerun with --flag '<value>'")
    for w in warnings(d):
        print("[HALT] " + w)
    if new:
        print("Next: build on '%s' — state the next single action, then fire" % a.result)
    else:
        print("Next: no new information -> change one variable or change the hypothesis")


def cmd_park(a):
    ch = Path(a.challenge)
    d = load_plan(ch)
    d["status"] = "parked"
    d["blockers"].append("%s — %s" % (now(), a.blocker))
    save_plan(ch, d)
    out = resolve_out(a)
    rows = load_state(out)
    for r in rows:
        if r["id"] == d["id"]:
            r["status"] = "parked"
            r["blocker"] = a.blocker
    save_state(out, rows)
    print("[parked] %s: %s" % (d["id"], a.blocker))
    print("Next: plan.py board --out %s -> choose the next challenge" % out)


def mark_solved(ch: Path, d, flag: str, out: Path):
    d["status"] = "solved"
    d["flag"] = flag
    d["log"].append([now(), "-", "SOLVED", flag, "yes"])
    save_plan(ch, d)
    rows = load_state(out)
    for r in rows:
        if r["id"] == d["id"]:
            r["status"] = "solved"
            r["blocker"] = ""
    save_state(out, rows)
    print("[solved] %s" % d["id"])
    print("Next: Mode 2 writeup -> references/writeup-template.md (write from PLAN.md + exploit.py)")


def cmd_solve(a):
    ch = Path(a.challenge)
    d = load_plan(ch)
    mark_solved(ch, d, a.flag, resolve_out(a))


def cmd_submit(a):
    ch = Path(a.challenge)
    d = load_plan(ch)
    if a.result == "bad":
        d["submits"] += 1
        if d["submits"] > 3 and not a.force:
            save_plan(ch, d)
            print("[BLOCKED] %d submissions (>3) — a genuinely new hypothesis is required before submitting again" % d["submits"])
            print("Next: plan.py hyp --text '<new hypothesis>' then submit --force")
            sys.exit(2)
    d["log"].append([now(), "-", "submit:%s" % a.result, "attempt %d" % d["submits"], "no"])
    save_plan(ch, d)
    print("[ok] submits=%d (result=%s)" % (d["submits"], a.result))
    for w in warnings(d):
        print("[HALT] " + w)


def cmd_status(a):
    d = load_plan(Path(a.challenge))
    out = resolve_out(a)
    print("[state] %s" % (out / "STATE.md"))
    print(budget_line(d))
    print("status: %s · submits %d · flagfmt %s · blockers %d" % (
        d["status"], d["submits"], d.get("flag_format", "unknown"), len(d["blockers"])))
    for w in warnings(d):
        print("[HALT] " + w)


def cmd_reopen(a):
    ch = Path(a.challenge)
    d = load_plan(ch)
    d["status"] = "active"
    d.pop("flag", None)
    d["started"] = now()
    d["log"].append([now(), "-", "REOPEN", "status -> active", "no"])
    save_plan(ch, d)
    out = resolve_out(a)
    rows = load_state(out)
    for r in rows:
        if r["id"] == d["id"]:
            r["status"] = "active"
            r["blocker"] = ""
            r["actions"] = d["actions"]
    save_state(out, rows)
    print("[reopened] %s" % d["id"])
    print("[state] %s" % (out / "STATE.md"))
    print(budget_line(d))


def main():
    ap = argparse.ArgumentParser(description="Persistent CTF plan + budget.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="create STATE.md")
    p.add_argument("--out", default="./challenges")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("add", help="add/update a challenge in STATE.md")
    p.add_argument("--out", default="./challenges")
    p.add_argument("--id", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--cat", default="")
    p.add_argument("--points", type=int, default=0)
    p.add_argument("--dir", default=None)
    p.set_defaults(fn=cmd_add)

    p = sub.add_parser("board", help="show queue sorted by points/(1+actions)")
    p.add_argument("--out", default="./challenges")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_board)

    p = sub.add_parser("next", help="print the best next challenge")
    p.add_argument("--out", default="./challenges")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_next)

    p = sub.add_parser("open", help="create/reopen PLAN.md in a challenge dir")
    p.add_argument("--challenge", required=True)
    p.add_argument("--out")
    p.add_argument("--flag-format", dest="flag_format", help="e.g. 'flag{...}' (from challenge.json/README)")
    p.add_argument("--goal", help="goal for this challenge")
    p.add_argument("--id")
    p.add_argument("--name")
    p.add_argument("--cat")
    p.add_argument("--points", type=int)
    p.set_defaults(fn=cmd_open)

    p = sub.add_parser("hyp", help="add a hypothesis")
    p.add_argument("--challenge", required=True)
    p.add_argument("--out")
    p.add_argument("--text", required=True)
    p.set_defaults(fn=cmd_hyp)

    p = sub.add_parser("probe", help="log one probe (the only way to count actions)")
    p.add_argument("--challenge", required=True)
    p.add_argument("--out")
    p.add_argument("--hyp", type=int)
    p.add_argument("--action", required=True)
    p.add_argument("--result", required=True)
    p.add_argument("--new-info", dest="new_info", default="no")
    p.add_argument("--sweep", nargs="*", help="sweep item numbers completed, e.g. 1 2 3")
    p.add_argument("--flag", help="if this probe produced the flag: mark solved immediately (saves 1 call)")
    p.set_defaults(fn=cmd_probe)

    p = sub.add_parser("park", help="park the challenge with a blocker")
    p.add_argument("--challenge", required=True)
    p.add_argument("--out")
    p.add_argument("--blocker", required=True)
    p.set_defaults(fn=cmd_park)

    p = sub.add_parser("solve", help="mark solved")
    p.add_argument("--challenge", required=True)
    p.add_argument("--out")
    p.add_argument("--flag", required=True)
    p.set_defaults(fn=cmd_solve)

    p = sub.add_parser("submit", help="record a submit attempt (blocks >3 bad)")
    p.add_argument("--challenge", required=True)
    p.add_argument("--out")
    p.add_argument("--result", choices=["ok", "bad"], required=True)
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_submit)

    p = sub.add_parser("status", help="print budget + warnings")
    p.add_argument("--challenge", required=True)
    p.add_argument("--out")
    p.set_defaults(fn=cmd_status)

    p = sub.add_parser("reopen", help="reopen a solved/parked challenge (fresh run)")
    p.add_argument("--challenge", required=True)
    p.add_argument("--out")
    p.set_defaults(fn=cmd_reopen)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
