//! Starter solver for a CTF challenge.
//!
//! Copy this folder to your challenge workspace, add crates to Cargo.toml,
//! then build with `cargo build --release`.

use std::process::ExitCode;

fn solve(data: &[u8]) -> String {
    format!("read {} bytes - replace with the real solver", data.len())
}

fn main() -> ExitCode {
    let Some(path) = std::env::args().nth(1) else {
        eprintln!("usage: solver <input-file>");
        return ExitCode::from(2);
    };
    let data = match std::fs::read(&path) {
        Ok(data) => data,
        Err(err) => {
            eprintln!("[!] {path}: {err}");
            return ExitCode::from(1);
        }
    };
    println!("{}", solve(&data));
    ExitCode::SUCCESS
}
