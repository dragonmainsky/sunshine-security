//! `strings` - stream printable ASCII and UTF-16LE runs with byte offsets.

use std::fs::File;
use std::io::{BufReader, BufWriter, Read, Write};

use crate::{parse_num, take_value, CliError};

const READ_SIZE: usize = 1 << 20;

struct Options {
    min_len: usize,
    utf16: bool,
    matches: Vec<String>,
    case_sensitive: bool,
    plain: bool,
}

impl Options {
    fn accepts(&self, text: &str) -> bool {
        if text.chars().count() < self.min_len {
            return false;
        }
        if self.matches.is_empty() {
            return true;
        }
        let haystack = if self.case_sensitive {
            text.to_string()
        } else {
            text.to_ascii_lowercase()
        };
        self.matches.iter().any(|needle| {
            if self.case_sensitive {
                haystack.contains(needle)
            } else {
                haystack.contains(&needle.to_ascii_lowercase())
            }
        })
    }

    fn emit(&self, out: &mut impl Write, offset: u64, text: &str) {
        if !self.accepts(text) {
            return;
        }
        let _ = if self.plain {
            writeln!(out, "{text}")
        } else {
            writeln!(out, "{offset:08x}  {text}")
        };
    }
}

/// Streaming scanner keeping partial runs across read boundaries.
struct Scanner {
    ascii_start: Option<u64>,
    ascii: Vec<u8>,
    utf16: bool,
    utf_start: Option<u64>,
    utf_text: String,
    pending: Option<(u64, u8)>,
}

impl Scanner {
    fn new(utf16: bool) -> Self {
        Self {
            ascii_start: None,
            ascii: Vec::new(),
            utf16,
            utf_start: None,
            utf_text: String::new(),
            pending: None,
        }
    }

    fn feed(&mut self, offset: u64, byte: u8, opts: &Options, out: &mut impl Write) {
        if (0x20..=0x7e).contains(&byte) {
            if self.ascii_start.is_none() {
                self.ascii_start = Some(offset);
            }
            self.ascii.push(byte);
        } else {
            self.flush_ascii(opts, out);
        }
        if !self.utf16 {
            return;
        }
        match self.pending.take() {
            Some((start, ch)) if byte == 0 => {
                if self.utf_start.is_none() {
                    self.utf_start = Some(start);
                }
                self.utf_text.push(ch as char);
            }
            Some(_) => {
                self.flush_utf(opts, out);
                if (0x20..=0x7e).contains(&byte) {
                    self.pending = Some((offset, byte));
                }
            }
            None => {
                if (0x20..=0x7e).contains(&byte) {
                    self.pending = Some((offset, byte));
                }
            }
        }
    }

    fn finish(&mut self, opts: &Options, out: &mut impl Write) {
        self.flush_ascii(opts, out);
        self.flush_utf(opts, out);
        // A dangling printable byte is not a complete UTF-16LE code unit.
        self.pending = None;
    }

    fn flush_ascii(&mut self, opts: &Options, out: &mut impl Write) {
        if let Some(start) = self.ascii_start.take() {
            let text = String::from_utf8_lossy(&self.ascii).into_owned();
            self.ascii.clear();
            opts.emit(out, start, &text);
        }
    }

    fn flush_utf(&mut self, opts: &Options, out: &mut impl Write) {
        if let Some(start) = self.utf_start.take() {
            let text = std::mem::take(&mut self.utf_text);
            opts.emit(out, start, &text);
        }
    }
}

pub fn run(args: &[String]) -> Result<(), CliError> {
    let mut opts = Options {
        min_len: 4,
        utf16: false,
        matches: Vec::new(),
        case_sensitive: false,
        plain: false,
    };
    let mut path: Option<&str> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "-n" | "--min-len" => {
                opts.min_len = parse_num(take_value(args, &mut i)?)? as usize;
            }
            "--utf16" => opts.utf16 = true,
            "--match" => opts.matches.push(take_value(args, &mut i)?.to_string()),
            "--case-sensitive" => opts.case_sensitive = true,
            "--plain" => opts.plain = true,
            other if other.starts_with('-') => {
                return Err(CliError::usage(format!("strings: unknown option {other}")));
            }
            other => path = Some(other),
        }
        i += 1;
    }
    let path = path.ok_or_else(|| CliError::usage("strings: missing <file>"))?;

    let file = File::open(path).map_err(|e| CliError::io(format!("{path}: {e}")))?;
    let mut reader = BufReader::with_capacity(READ_SIZE, file);
    let stdout = std::io::stdout();
    let mut out = BufWriter::new(stdout.lock());
    let mut scanner = Scanner::new(opts.utf16);
    let mut offset: u64 = 0;
    let mut buf = vec![0u8; READ_SIZE];
    loop {
        let read = reader
            .read(&mut buf)
            .map_err(|e| CliError::io(format!("{path}: {e}")))?;
        if read == 0 {
            break;
        }
        for &byte in &buf[..read] {
            scanner.feed(offset, byte, &opts, &mut out);
            offset += 1;
        }
    }
    scanner.finish(&opts, &mut out);
    let _ = out.flush();
    Ok(())
}
