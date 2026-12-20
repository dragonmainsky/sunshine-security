//! sunshine-tool - fast binary triage helper for the sunshine-security skill.
//!
//! Zero external dependencies so it builds offline with a stock Rust toolchain.

mod entropy;
mod hexdump;
mod strings;

use std::process::ExitCode;

pub const USAGE: &str = "\
usage: sunshine-tool <command> [options] <file>

Fast binary triage for CTF work.

commands:
  strings   extract printable ASCII (and UTF-16LE) runs with offsets
  entropy   Shannon entropy of the whole file or fixed-size blocks
  hexdump   classic offset / hex / ascii dump
  version   print the version
  help      print this help

strings options:
  -n, --min-len <N>     minimum run length (default: 4)
      --utf16           also extract UTF-16LE runs
      --match <TEXT>    keep runs containing TEXT (repeatable, OR)
      --case-sensitive  make --match case-sensitive
      --plain           print text only, without offsets

entropy options:
      --block-size <N>  report entropy per N-byte block
      --threshold <X>   mark blocks at or above X as HIGH (default: 7.0)

hexdump options:
      --offset <N>      start at byte N (decimal or 0x..)
      --length <N>      dump at most N bytes
";

/// A CLI failure carrying the process exit code.
#[derive(Debug)]
pub struct CliError {
    code: u8,
    message: String,
}

impl CliError {
    pub fn usage(message: impl Into<String>) -> Self {
        Self {
            code: 2,
            message: message.into(),
        }
    }

    pub fn io(message: impl Into<String>) -> Self {
        Self {
            code: 1,
            message: message.into(),
        }
    }

    pub fn code(&self) -> u8 {
        self.code
    }

    pub fn message(&self) -> &str {
        &self.message
    }
}

/// Consume the value that follows an option.
pub fn take_value<'a>(args: &'a [String], i: &mut usize) -> Result<&'a str, CliError> {
    *i += 1;
    args.get(*i)
        .map(|s| s.as_str())
        .ok_or_else(|| CliError::usage("option needs a value"))
}

/// Parse a decimal number or a 0x-prefixed hex number.
pub fn parse_num(text: &str) -> Result<u64, CliError> {
    let parsed = match text.strip_prefix("0x").or_else(|| text.strip_prefix("0X")) {
        Some(hex) => u64::from_str_radix(hex, 16),
        None => text.parse::<u64>(),
    };
    parsed.map_err(|_| CliError::usage(format!("not a number: {text}")))
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let Some(command) = args.first() else {
        eprint!("{USAGE}");
        return ExitCode::from(2);
    };
    let rest = &args[1..];
    let result = match command.as_str() {
        "help" | "--help" | "-h" => {
            print!("{USAGE}");
            Ok(())
        }
        "version" | "--version" | "-V" => {
            println!("sunshine-tool {}", env!("CARGO_PKG_VERSION"));
            Ok(())
        }
        "strings" => strings::run(rest),
        "entropy" => entropy::run(rest),
        "hexdump" => hexdump::run(rest),
        other => Err(CliError::usage(format!(
            "unknown command {other:?} (try --help)"
        ))),
    };
    match result {
        Ok(()) => ExitCode::SUCCESS,
        Err(err) => {
            eprintln!("[!] {}", err.message());
            ExitCode::from(err.code())
        }
    }
}
