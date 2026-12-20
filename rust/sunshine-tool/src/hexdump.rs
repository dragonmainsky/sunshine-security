//! `hexdump` - classic offset / hex / ascii dump.

use std::fs::File;
use std::io::{Read, Seek, SeekFrom};

use crate::{parse_num, take_value, CliError};

/// Read until the buffer is full or EOF; returns the byte count.
fn read_full(reader: &mut impl Read, buf: &mut [u8]) -> std::io::Result<usize> {
    let mut filled = 0;
    while filled < buf.len() {
        let read = reader.read(&mut buf[filled..])?;
        if read == 0 {
            break;
        }
        filled += read;
    }
    Ok(filled)
}

pub fn run(args: &[String]) -> Result<(), CliError> {
    let mut offset: u64 = 0;
    let mut length: Option<u64> = None;
    let mut path: Option<&str> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--offset" => offset = parse_num(take_value(args, &mut i)?)?,
            "--length" => length = Some(parse_num(take_value(args, &mut i)?)?),
            other if other.starts_with('-') => {
                return Err(CliError::usage(format!("hexdump: unknown option {other}")));
            }
            other => path = Some(other),
        }
        i += 1;
    }
    let path = path.ok_or_else(|| CliError::usage("hexdump: missing <file>"))?;

    let mut file = File::open(path).map_err(|e| CliError::io(format!("{path}: {e}")))?;
    file.seek(SeekFrom::Start(offset))
        .map_err(|e| CliError::io(format!("{path}: {e}")))?;
    let mut remaining = length.unwrap_or(u64::MAX);
    let mut position = offset;
    let mut buf = [0u8; 16];
    while remaining > 0 {
        let want = remaining.min(buf.len() as u64) as usize;
        let read = read_full(&mut file, &mut buf[..want])
            .map_err(|e| CliError::io(format!("{path}: {e}")))?;
        if read == 0 {
            break;
        }
        let chunk = &buf[..read];
        let mut hex = String::with_capacity(16 * 3);
        for slot in 0..buf.len() {
            match chunk.get(slot) {
                Some(byte) => hex.push_str(&format!("{byte:02x} ")),
                None => hex.push_str("   "),
            }
        }
        let ascii: String = chunk
            .iter()
            .map(|&byte| {
                if (0x20..=0x7e).contains(&byte) {
                    byte as char
                } else {
                    '.'
                }
            })
            .collect();
        println!("{:08x}  {} |{}|", position, hex.trim_end(), ascii);
        position += read as u64;
        remaining -= read as u64;
    }
    Ok(())
}
