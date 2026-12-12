//! A quick, deterministic stand-in for the long fuzz runs (SEC-22).
//!
//! Every robustness corpus file and every fuzz seed is mutated a few times with a
//! fixed-seed generator, using the kinds of change a fuzzer makes (flipped bytes, huge
//! or negative numbers, truncation, repeated chunks, stray brackets and keywords), and
//! each mutant goes through the real CLI in a child process. Any panic, abort or hang
//! fails the test. It takes seconds, so it runs in every `cargo test`; the fuzz targets
//! in `fuzz/` remain the deep search.
//!
//! `PDFPARSER_BIN=/path/to/pdfparser cargo test --test mutation_smoke -- --nocapture`
//! runs the same mutants against another build, for example an older one.
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

/// Per mutant, for a debug build; the release limit in CI is 5 s.
const LIMIT: Duration = Duration::from_secs(30);
/// Mutants per input file.
const MUTANTS: u64 = 6;
/// Inputs larger than this are skipped: they are big on purpose (stress files).
const MAX_INPUT: u64 = 256 * 1024;

fn repo() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn binary() -> PathBuf {
    std::env::var_os("PDFPARSER_BIN")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(env!("CARGO_BIN_EXE_pdfparser")))
}

/// xorshift64*: deterministic, so a failure reproduces exactly.
struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 >> 12;
        self.0 ^= self.0 << 25;
        self.0 ^= self.0 >> 27;
        self.0.wrapping_mul(0x2545_F491_4F6C_DD1D)
    }

    fn below(&mut self, n: usize) -> usize {
        (self.next() % n.max(1) as u64) as usize
    }
}

/// Numbers first: mutation 2 picks only from these.
const TOKENS: [&[u8]; 14] = [
    b"99999999999",
    b"-1",
    b"1e39",
    b"1099511627776",
    b"[[[[[[[[",
    b"<<<<",
    b">>",
    b"]",
    b"/Columns 1099511627776",
    b" 0 R",
    b"endstream",
    b"stream\n",
    b"Do ",
    b"BT ",
];

fn mutate(input: &[u8], rng: &mut Rng) -> Vec<u8> {
    let mut d = input.to_vec();
    for _ in 0..1 + rng.below(4) {
        if d.is_empty() {
            break;
        }
        let at = rng.below(d.len());
        match rng.below(6) {
            0 => d[at] ^= 1 << rng.below(8),
            1 => {
                let t = TOKENS[rng.below(TOKENS.len())];
                d.splice(at..at, t.iter().copied());
            }
            2 => {
                // Replace the number starting at `at`, if any, with an extreme one.
                let end = (at..d.len())
                    .find(|&j| !d[j].is_ascii_digit())
                    .unwrap_or(d.len());
                let t = TOKENS[rng.below(4)];
                d.splice(at..end, t.iter().copied());
            }
            3 => d.truncate(at.max(1)),
            4 => {
                let len = rng.below(64.min(d.len() - at)) + 1;
                let chunk = d[at..at + len].to_vec();
                for _ in 0..1 + rng.below(8) {
                    d.splice(at..at, chunk.iter().copied());
                }
            }
            _ => {
                let len = rng.below(16.min(d.len() - at)) + 1;
                d.drain(at..at + len);
            }
        }
    }
    d
}

/// Append a fresh xref table and trailer for every "N G obj" header, so a mutant whose
/// offsets moved is still read past the xref and reaches the deeper code. The /Root of
/// the last original trailer is kept.
fn with_fresh_xref(d: &[u8]) -> Vec<u8> {
    let mut objs: Vec<(u32, usize)> = Vec::new();
    let mut i = 0;
    while let Some(p) = find(d, i, b" obj") {
        // Walk back over "N G".
        let mut s = p;
        while s > 0 && (d[s - 1].is_ascii_digit() || d[s - 1] == b' ') {
            s -= 1;
        }
        let head = std::str::from_utf8(&d[s..p]).unwrap_or("");
        let mut parts = head.split_whitespace();
        if let (Some(n), Some(_g), None) = (parts.next(), parts.next(), parts.next()) {
            if let Ok(n) = n.parse::<u32>() {
                if n < 100_000 {
                    objs.push((n, s));
                }
            }
        }
        i = p + 4;
    }
    let root = rfind(d, b"/Root")
        .map(|at| {
            let rest = &d[at..(at + 40).min(d.len())];
            String::from_utf8_lossy(rest)
                .split('R')
                .next()
                .unwrap_or("/Root 1 0 ")
                .to_string()
                + "R"
        })
        .unwrap_or_else(|| "/Root 1 0 R".into());
    let size = objs.iter().map(|(n, _)| n + 1).max().unwrap_or(1);
    let mut out = d.to_vec();
    out.push(b'\n');
    let xref = out.len();
    out.extend_from_slice(format!("xref\n0 {size}\n").as_bytes());
    for n in 0..size {
        match objs.iter().rev().find(|(m, _)| *m == n) {
            Some((_, off)) => out.extend_from_slice(format!("{off:010} 00000 n \n").as_bytes()),
            None => out.extend_from_slice(b"0000000000 65535 f \n"),
        }
    }
    out.extend_from_slice(
        format!("trailer\n<< /Size {size} {root} >>\nstartxref\n{xref}\n%%EOF\n").as_bytes(),
    );
    out
}

fn find(d: &[u8], from: usize, needle: &[u8]) -> Option<usize> {
    d.get(from..)?
        .windows(needle.len())
        .position(|w| w == needle)
        .map(|p| p + from)
}

fn rfind(d: &[u8], needle: &[u8]) -> Option<usize> {
    d.windows(needle.len()).rposition(|w| w == needle)
}

fn inputs() -> Vec<PathBuf> {
    let mut out = Vec::new();
    for dir in [
        "benchmark/corpus/robustness",
        "fuzz/seeds/extract",
        "fuzz/seeds/lexer",
    ] {
        let Ok(rd) = std::fs::read_dir(repo().join(dir)) else {
            continue;
        };
        for e in rd.flatten() {
            let p = e.path();
            let small = e
                .metadata()
                .map(|m| m.is_file() && m.len() <= MAX_INPUT)
                .unwrap_or(false);
            let ext = p.extension().and_then(|x| x.to_str()).unwrap_or("");
            if small && matches!(ext, "pdf" | "bin" | "txt") {
                out.push(p);
            }
        }
    }
    out.sort();
    out
}

/// "ok", "refused", or how it went wrong.
fn run(pdf: &Path) -> String {
    let mut child = Command::new(binary())
        .args([
            "extract",
            "--tables",
            "--table-preset",
            "fast",
            "--format",
            "json",
        ])
        .arg(pdf)
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .expect("spawn pdfparser");
    let start = Instant::now();
    loop {
        if let Some(status) = child.try_wait().expect("wait") {
            return match status.code() {
                Some(0) => "ok".into(),
                Some(2) => "refused".into(),
                Some(c) => format!("exit {c}"),
                None => "abort".into(),
            };
        }
        if start.elapsed() > LIMIT {
            let _ = child.kill();
            let _ = child.wait();
            return "hang".into();
        }
        std::thread::sleep(Duration::from_millis(10));
    }
}

#[test]
fn mutated_corpus_never_crashes_or_hangs() {
    let inputs = inputs();
    assert!(inputs.len() >= 50, "found only {} inputs", inputs.len());
    let dir = std::env::temp_dir().join(format!("pdfparser-mutants-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();

    // Write every mutant first, then run them across a few threads.
    let mut jobs = Vec::new();
    for (i, input) in inputs.iter().enumerate() {
        let data = std::fs::read(input).unwrap();
        let mut rng = Rng(0x9E37_79B9_7F4A_7C15 ^ (i as u64 + 1));
        for m in 0..MUTANTS {
            let path = dir.join(format!("{i:03}_{m}.pdf"));
            // Half the mutants keep their (now stale) xref, half get a fresh one.
            let mutant = mutate(&data, &mut rng);
            let mutant = if m % 2 == 1 {
                with_fresh_xref(&mutant)
            } else {
                mutant
            };
            std::fs::write(&path, mutant).unwrap();
            let name = input.file_name().unwrap().to_string_lossy().into_owned();
            jobs.push((name, m, path));
        }
    }
    let threads = std::thread::available_parallelism().map_or(4, |n| n.get().min(8));
    let results: Vec<(String, String)> = std::thread::scope(|s| {
        let handles: Vec<_> = jobs
            .chunks(jobs.len().div_ceil(threads))
            .map(|chunk| {
                s.spawn(move || {
                    chunk
                        .iter()
                        .map(|(name, m, path)| {
                            let got = run(path);
                            (
                                got.clone(),
                                format!("{name} mutant {m}: {got} ({})", path.display()),
                            )
                        })
                        .collect::<Vec<_>>()
                })
            })
            .collect();
        handles
            .into_iter()
            .flat_map(|h| h.join().unwrap())
            .collect()
    });
    let mut counts: BTreeMap<&str, usize> = BTreeMap::new();
    let mut failures = Vec::new();
    for (got, line) in &results {
        *counts.entry(got.as_str()).or_default() += 1;
        if got != "ok" && got != "refused" {
            failures.push(line.as_str());
        }
    }
    eprintln!(
        "mutants: {} from {} inputs; outcomes {counts:?}",
        jobs.len(),
        inputs.len()
    );
    // Keep the mutants when something failed, for reproduction.
    if failures.is_empty() {
        let _ = std::fs::remove_dir_all(&dir);
    }
    assert!(
        failures.is_empty(),
        "{} of {} mutants failed:\n{}",
        failures.len(),
        jobs.len(),
        failures.join("\n")
    );
}
