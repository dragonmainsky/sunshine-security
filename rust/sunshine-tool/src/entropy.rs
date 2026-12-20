//! `entropy` - stream Shannon entropy for the whole file or per block.

use std::fs::File;
use std::io::{BufReader, Read};

use crate::{parse_num, take_value, CliError};

const READ_SIZE: usize = 1 << 20;

/// Shannon entropy in bits per byte (0.0 - 8.0).
pub fn shannon(counts: &[u64; 256], total: u64) -> f64 {
    if total == 0 {
        return 0.0;
    }
    let total = total as f64;
    let entropy: f64 = counts
        .iter()
        .filter(|&&count| count > 0)
        .map(|&count| {
            let p = count as f64 / total;
            -p * p.log2()
        })
        .sum();
    // A single symbol yields -0.0 from `-1.0 * 0.0`; normalize it.
    if entropy == 0.0 {
        0.0
    } else {
        entropy
    }
}

fn print_block(offset: u64, counts: &[u64; 256], total: u64, threshold: f64) {
    let value = shannon(counts, total);
    let flag = if value >= threshold { "  HIGH" } else { "" };
    println!("{offset:08x}  {total}  {value:.3}{flag}");
}

pub fn run(args: &[String]) -> Result<(), CliError> {
    let mut block_size: u64 = 0;
    let mut threshold: f64 = 7.0;
    let mut path: Option<&str> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--block-size" => {
                block_size = parse_num(take_value(args, &mut i)?)?;
                if block_size == 0 {
                    return Err(CliError::usage("entropy: --block-size must be > 0"));
                }
            }
            "--threshold" => {
                threshold = take_value(args, &mut i)?
                    .parse()
                    .map_err(|_| CliError::usage("entropy: --threshold must be a number"))?;
            }
            other if other.starts_with('-') => {
                return Err(CliError::usage(format!("entropy: unknown option {other}")));
            }
            other => path = Some(other),
        }
        i += 1;
    }
    let path = path.ok_or_else(|| CliError::usage("entropy: missing <file>"))?;
    let file = File::open(path).map_err(|e| CliError::io(format!("{path}: {e}")))?;
    let mut reader = BufReader::with_capacity(READ_SIZE, file);
    let mut buf = vec![0u8; READ_SIZE];

    if block_size == 0 {
        let mut counts = [0u64; 256];
        let mut total = 0u64;
        loop {
            let read = reader
                .read(&mut buf)
                .map_err(|e| CliError::io(format!("{path}: {e}")))?;
            if read == 0 {
                break;
            }
            for &byte in &buf[..read] {
                counts[byte as usize] += 1;
            }
            total += read as u64;
        }
        println!(
            "entropy {:.3} bits/byte  ({} bytes)",
            shannon(&counts, total),
            total
        );
        return Ok(());
    }

    let mut counts = [0u64; 256];
    let mut block_total = 0u64;
    let mut block_offset = 0u64;
    loop {
        let read = reader
            .read(&mut buf)
            .map_err(|e| CliError::io(format!("{path}: {e}")))?;
        if read == 0 {
            break;
        }
        let mut slice = &buf[..read];
        while !slice.is_empty() {
            let remaining = block_size - block_total;
            let take = remaining.min(slice.len() as u64) as usize;
            for &byte in &slice[..take] {
                counts[byte as usize] += 1;
            }
            block_total += take as u64;
            slice = &slice[take..];
            if block_total == block_size {
                print_block(block_offset, &counts, block_total, threshold);
                block_offset += block_total;
                counts = [0u64; 256];
                block_total = 0;
            }
        }
    }
    if block_total > 0 {
        print_block(block_offset, &counts, block_total, threshold);
    }
    Ok(())
}
