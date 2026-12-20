# Rust — Optional Native Layer

Rust is optional: every core workflow stays in Python and works without a Rust
toolchain. Reach for Rust when a job is compute-heavy, needs structured binary
parsing, or should ship as one native executable.

## When to use it

| Job | Why Rust | Crates |
|---|---|---|
| brute force, PIN/OTP, constrained search | native loops + threads | `rayon`, `crossbeam` |
| big integers, RSA math | fast bignum | `num-bigint`, `rug`, `num-traits` |
| crypto helpers | typed implementations | `sha2`, `aes`, `rsa`, `ed25519-dalek`, `curve25519-dalek` |
| concurrent HTTP / WebSocket | async I/O and pooling | `tokio`, `reqwest`, `tokio-tungstenite`, `serde_json` |
| binary / WASM parsing | safe structured parsing | `goblin`, `object`, `iced-x86`, `capstone`, `wasmparser`, `wasmtime` |
| large file triage | streaming, no interpreter | built-in `sunshine-tool` |

Stick with Python when the loop is small, when you need the plan/evidence loop
quickly, or when one-off parsing with `struct` + `zlib` already finishes in a
second — compile time and borrow-checking cost more than they save.

## Built-in helper: `rust/sunshine-tool`

Zero external crates, so it builds offline with a stock toolchain.

```bash
SKILL_DIR="${SKILL_DIR:-$HOME/.config/opencode/skills/sunshine-security}"
cargo build --release --manifest-path "$SKILL_DIR/rust/sunshine-tool/Cargo.toml"
BIN="$SKILL_DIR/rust/sunshine-tool/target/release/sunshine-tool"
```

On Windows the binary is `...\target\release\sunshine-tool.exe`.

```bash
# strings: offsets + printable runs (min length 4 by default)
"$BIN" strings --min-len 6 --match pass --match token sample.bin
"$BIN" strings --utf16 --plain sample.bin

# entropy: whole file, or blocks with a HIGH marker at/above the threshold
"$BIN" entropy sample.bin
"$BIN" entropy --block-size 4096 --threshold 7.2 disk.img

# hexdump: classic offset / hex / ASCII view
"$BIN" hexdump --offset 0x100 --length 64 sample.bin
```

- `strings` options: `-n/--min-len N`, `--utf16`, `--match TEXT` (repeatable OR),
  `--case-sensitive`, `--plain`.
- `entropy` options: `--block-size N`, `--threshold X` (default 7.0).
- `hexdump` options: `--offset N`, `--length N` (decimal or `0x` hex).

Use it when `strings`/`xxd` are missing or too slow on a large dump; exit code 2
means bad arguments and exit code 1 means an I/O failure.

## Per-challenge solver

Copy the starter project instead of remembering release flags:

```bash
cp -r "$SKILL_DIR/templates/rust-solver" ./solver
cd solver
# add crates to Cargo.toml, then edit src/main.rs
cargo build --release
./target/release/solver ./input.bin
```

The template already sets `lto = true`, `codegen-units = 1`, and
`panic = "abort"` under `[profile.release]`.

### Build notes

- Windows without the MSVC linker: install the GNU toolchain with
  `rustup toolchain install stable-x86_64-pc-windows-gnu`, then run
  `cargo +stable-x86_64-pc-windows-gnu build --release`.
- Linux static build: `rustup target add x86_64-unknown-linux-musl` then
  `cargo build --release --target x86_64-unknown-linux-musl` (needs a musl linker).
- Windows → Linux: build inside WSL/Docker or copy the source and compile there;
  do not upload a Windows `.exe` to a Linux target.
- Run `cargo test --manifest-path "$SKILL_DIR/rust/sunshine-tool/Cargo.toml"`
  after changing the helper (add the same `+toolchain` prefix if needed).

## Rules

- Keep Rust optional: never make `cargo` required for the Python workflow or store
  build output (`target/`) in the skill repo.
- Follow the challenge's rules on automation and scope; rate-limit your own probes
  and never auto-submit flags.
- Keep flags, tokens, credentials, real IPs, and private keys out of Rust sources,
  test fixtures, and writeups; redact target hosts before publishing.
