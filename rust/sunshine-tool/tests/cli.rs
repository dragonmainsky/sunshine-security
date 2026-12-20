//! End-to-end tests for the sunshine-tool CLI.
//!
//! Run with: cargo test --manifest-path rust/sunshine-tool/Cargo.toml

use std::ops::Deref;
use std::path::PathBuf;
use std::process::Command;

fn bin() -> Command {
    Command::new(env!("CARGO_BIN_EXE_sunshine-tool"))
}

struct Fixture {
    dir: PathBuf,
    path: PathBuf,
}

impl Deref for Fixture {
    type Target = PathBuf;

    fn deref(&self) -> &PathBuf {
        &self.path
    }
}

impl Drop for Fixture {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.dir);
    }
}

fn fixture(name: &str, bytes: &[u8]) -> Fixture {
    let dir = std::env::temp_dir().join(format!(
        "sunshine-tool-test-{}-{}",
        std::process::id(),
        name
    ));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    let path = dir.join("sample.bin");
    std::fs::write(&path, bytes).unwrap();
    Fixture { dir, path }
}

fn stdout_of(args: &[&str], file: &PathBuf) -> String {
    let out = bin().args(args).arg(file).output().unwrap();
    assert!(
        out.status.success(),
        "stderr: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    String::from_utf8_lossy(&out.stdout).into_owned()
}

// ---------------------------------------------------------------- strings

#[test]
fn strings_finds_ascii_with_offsets() {
    let file = fixture("ascii", b"\x00\x01HELLO\x00world");
    let out = stdout_of(&["strings"], &file);
    assert!(out.contains("00000002  HELLO"), "out: {out}");
    assert!(out.contains("00000008  world"), "out: {out}");
}

#[test]
fn strings_respects_min_len() {
    let file = fixture("minlen", b"abc\x00abcdef");
    let out = stdout_of(&["strings", "-n", "6"], &file);
    assert!(!out.contains("abc\n"), "out: {out}");
    assert!(out.contains("abcdef"), "out: {out}");
}

#[test]
fn strings_utf16_is_opt_in() {
    // "Hi!!" as UTF-16LE with a leading byte.
    let file = fixture("utf16", b"\x00H\x00i\x00!\x00!\x00");
    let plain = stdout_of(&["strings"], &file);
    assert!(!plain.contains("Hi!!"), "out: {plain}");
    let wide = stdout_of(&["strings", "--utf16"], &file);
    assert!(wide.contains("00000001  Hi!!"), "out: {wide}");
}

#[test]
fn strings_match_is_or_and_case_insensitive() {
    let file = fixture("match", b"password=123\x00flag{abc}\x00nothing");
    let out = stdout_of(&["strings", "--match", "pass", "--match", "flag"], &file);
    assert!(out.contains("password=123"), "out: {out}");
    assert!(out.contains("flag{abc}"), "out: {out}");
    assert!(!out.contains("nothing"), "out: {out}");

    let upper = stdout_of(&["strings", "--match", "PASSWORD"], &file);
    assert!(upper.contains("password=123"), "out: {upper}");

    let exact = stdout_of(
        &["strings", "--match", "PASSWORD", "--case-sensitive"],
        &file,
    );
    assert!(exact.trim().is_empty(), "out: {exact}");
}

#[test]
fn strings_plain_drops_offsets() {
    let file = fixture("plain", b"hello");
    let out = stdout_of(&["strings", "--plain"], &file);
    assert_eq!(out.trim(), "hello");
}

// ---------------------------------------------------------------- entropy

#[test]
fn entropy_of_zeros_is_zero() {
    let file = fixture("zeros", &vec![0u8; 4096]);
    let out = stdout_of(&["entropy"], &file);
    assert!(out.contains("entropy 0.000"), "out: {out}");
}

#[test]
fn entropy_of_uniform_bytes_is_eight() {
    let mut data = Vec::new();
    for _ in 0..16 {
        data.extend(0..=255u8);
    }
    let file = fixture("uniform", &data);
    let out = stdout_of(&["entropy"], &file);
    assert!(out.contains("entropy 8.000"), "out: {out}");
}

#[test]
fn entropy_blocks_flag_high_regions() {
    // 256 zero bytes, then 256 uniform bytes.
    let mut data = vec![0u8; 256];
    data.extend(0..=255u8);
    let file = fixture("blocks", &data);
    let out = stdout_of(&["entropy", "--block-size", "256"], &file);
    assert!(out.contains("00000000  256  0.000"), "out: {out}");
    assert!(out.contains("00000100  256  8.000  HIGH"), "out: {out}");
}

#[test]
fn entropy_handles_empty_and_partial_blocks() {
    let empty = fixture("empty", b"");
    let out = stdout_of(&["entropy"], &empty);
    assert!(
        out.contains("entropy 0.000 bits/byte  (0 bytes)"),
        "out: {out}"
    );

    let mut data = vec![0u8; 256];
    data.extend(0..=255u8);
    data.extend([0u8; 10]);
    let file = fixture("partial", &data);
    let out = stdout_of(&["entropy", "--block-size", "256"], &file);
    assert!(out.contains("00000000  256  0.000"), "out: {out}");
    assert!(out.contains("00000100  256  8.000  HIGH"), "out: {out}");
    assert!(out.contains("00000200  10  0.000"), "out: {out}");
}

// ---------------------------------------------------------------- hexdump

#[test]
fn hexdump_classic_format() {
    let file = fixture("dump", b"Hello");
    let out = stdout_of(&["hexdump"], &file);
    assert!(out.contains("00000000  48 65 6c 6c 6f"), "out: {out}");
    assert!(out.contains("|Hello|"), "out: {out}");
}

#[test]
fn hexdump_offset_and_length() {
    let file = fixture("slice", b"Hello");
    let out = stdout_of(&["hexdump", "--offset", "1", "--length", "2"], &file);
    assert!(out.contains("00000001  65 6c"), "out: {out}");
    assert!(!out.contains("48"), "out: {out}");
}

// ---------------------------------------------------------------- meta

#[test]
fn version_comes_from_cargo() {
    let out = bin().arg("--version").output().unwrap();
    assert!(out.status.success());
    let text = String::from_utf8_lossy(&out.stdout);
    assert!(text.contains(env!("CARGO_PKG_VERSION")), "out: {text}");
}

#[test]
fn help_exits_zero() {
    let out = bin().arg("--help").output().unwrap();
    assert!(out.status.success());
    assert!(String::from_utf8_lossy(&out.stdout).contains("usage"));
}

#[test]
fn unknown_subcommand_exits_two() {
    let out = bin().arg("explode").output().unwrap();
    assert_eq!(out.status.code(), Some(2));
}

#[test]
fn missing_file_exits_one() {
    let out = bin()
        .args(["strings", "definitely-not-a-file-xyz"])
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(1));
    assert!(!out.stderr.is_empty());
}
