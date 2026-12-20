# Python solver template

Copy this folder into the challenge directory and edit `solve()`.

```bash
python solver.py input.bin --dry-run     # read the artifact, no solving
python solver.py input.bin --timeout 10  # wall-clock budget
python solver.py input.bin --delay 1     # pause between actions on a live target
```

## Rules

- **Never submit** a flag automatically: print the candidate and let the user
  submit it on the platform.
- **Never store flags** in the solver, in notes, or in git - print them only.
- Keep credentials, tokens, real IPs and user paths out of the file; pass
  targets as arguments (`python solver.py --target http://127.0.0.1:8000`).
- Stay in scope and rate-limit-safe: `--delay` before hammering a live target.
- `--dry-run` first, every time: confirm what you are reading before you solve.
- Stdlib only by default; add a dependency only when the challenge needs it.
