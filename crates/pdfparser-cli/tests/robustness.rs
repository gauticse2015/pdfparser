//! Malformed and hostile PDFs must not crash, hang or exhaust the CLI (TA-3).
//!
//! Each file lives in `benchmark/corpus/robustness/` and is committed in the same change
//! as its fix. Tests run the real binary in a child process, so an abort or a stack
//! overflow fails the test instead of killing the test harness.
use std::path::PathBuf;
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

/// Generous, because tests run a debug build; the release time limit is checked by
/// `run_robustness_corpus.py`.
const LIMIT: Duration = Duration::from_secs(60);

fn corpus(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../benchmark/corpus/robustness")
        .join(name)
}

/// The way a run ended, in `run_robustness_corpus.py`'s words.
fn outcome(name: &str) -> String {
    let path = corpus(name);
    assert!(path.is_file(), "missing {}", path.display());
    outcome_of(&path)
}

fn outcome_of(path: &std::path::Path) -> String {
    let mut child = Command::new(env!("CARGO_BIN_EXE_pdfparser"))
        .args(["extract", "--tables", "--format", "json"])
        .arg(path)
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
                Some(101) => "panic".into(),
                Some(c) => format!("exit {c}"),
                None => "abort".into(), // killed by a signal
            };
        }
        if start.elapsed() > LIMIT {
            let _ = child.kill();
            let _ = child.wait();
            return "hang".into();
        }
        std::thread::sleep(Duration::from_millis(20));
    }
}

fn assert_ok(name: &str) {
    assert_eq!(outcome(name), "ok", "{name}");
}

// ---- One test per fix, named for the item ---------------------------------------------

#[test]
fn sec1_tounicode_non_ascii_hex() {
    assert_ok("tounicode_panic.pdf");
}

#[test]
fn sec2_contents_reference_cycle() {
    assert_ok("contents_cycle.pdf");
}

#[test]
fn sec3_form_resource_cycle_objects() {
    assert_ok("form_res_cycle_objects.pdf");
}

#[test]
fn sec3_form_resource_cycle_text_only() {
    assert_ok("form_res_cycle_textonly.pdf");
}

#[test]
fn sec3_raster_resource_cycle() {
    assert_ok("raster_cycle.pdf");
}

#[test]
fn sec4_predictor_negative_columns() {
    assert_ok("predictor_neg.pdf");
}

#[test]
fn sec4_predictor_huge_columns() {
    assert_ok("predictor_huge.pdf");
}

#[test]
fn sec4_predictor_big_still_ok() {
    // Large but sane parameters keep decoding.
    assert_ok("predictor_big.pdf");
}

#[test]
fn sec5_outline_next_cycle() {
    assert_ok("outline_cycle.pdf");
}

#[test]
fn sec5_acroform_kids_dag() {
    assert_ok("acro_dag.pdf");
}

#[test]
fn sec6_raster_dimension_overflow() {
    assert_ok("raster_overflow.pdf");
}

#[test]
fn sec7_non_finite_coordinates() {
    assert_ok("nan_sort.pdf");
    assert_ok("nan_sort_tables.pdf");
}

#[test]
fn sec8_page_tree_dag() {
    assert_ok("pagetree_dag.pdf");
}

#[test]
fn sec8_page_tree_parent_cycle_still_ok() {
    assert_ok("parent_cycle.pdf");
    assert_ok("kids_indirect.pdf");
}

#[test]
fn sec9_deeply_nested_arrays_are_refused() {
    assert_eq!(outcome("nested_arrays.pdf"), "refused");
}

#[test]
fn sec9_deeply_nested_dicts_are_refused() {
    assert_eq!(outcome("nested_dicts.pdf"), "refused");
}

#[test]
fn sec11_many_shows_with_a_large_font_finish() {
    assert_ok("font_clone_dos_50kTj_51kmap.pdf");
}

#[test]
fn sec12_decompression_bomb_is_refused() {
    // 700 MB of zeros; refused at the stream-ratio cap (peak RSS ~180 MB, was 717 MB).
    assert_eq!(outcome("bomb700M.pdf"), "refused");
}

#[test]
fn sec13_tounicode_bomb_behind_unsupported_filter() {
    // Was inflated outside the governor, twice: 1.35 GB peak. Now ~170 MB, and ok.
    assert_ok("bomb_tounicode_ungoverned.pdf");
}

#[test]
fn sec17_high_but_legitimate_ratio_extracts() {
    // 2 KB inflating to 1.4 MB (669:1) used to refuse the whole document.
    assert_ok("legit_ratio.pdf");
    assert_ok("font_clone_dos.pdf");
}

#[test]
fn sec20_forty_forms_all_drawn() {
    // 40 forms each show one word; the cap of 32 dropped eight.
    let out = Command::new(env!("CARGO_BIN_EXE_pdfparser"))
        .args(["extract", "--format", "text"])
        .arg(corpus("forms_33plus.pdf"))
        .output()
        .expect("run");
    assert!(out.status.success());
    let words = String::from_utf8_lossy(&out.stdout)
        .split_whitespace()
        .count();
    assert_eq!(words, 40);
}

#[test]
fn sec14_operand_flood_is_handled() {
    // Like token_amp100M.pdf (too large to commit), at 20 MB: a content stream of
    // nothing but '['. It used to become a token per byte, then an operand stack entry
    // per byte (5.6 GB at 100 MB).
    let n = 20_000_000;
    let mut content = format!("<< /Length {n} >>\nstream\n").into_bytes();
    content.extend(std::iter::repeat(b'[').take(n));
    content.extend_from_slice(b"\nendstream");
    let pdf = assemble(&[
        b"<< /Type /Catalog /Pages 2 0 R >>".to_vec(),
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>".to_vec(),
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>".to_vec(),
        content,
    ]);
    let dir = std::env::temp_dir().join(format!("pdfparser-sec14-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let path = dir.join("operand_flood.pdf");
    std::fs::write(&path, &pdf).unwrap();
    let got = outcome_of(&path);
    let _ = std::fs::remove_dir_all(&dir);
    assert_eq!(got, "ok");
}

/// A PDF with these objects, numbered from 1, and a valid xref table.
fn assemble(objects: &[Vec<u8>]) -> Vec<u8> {
    let mut out = b"%PDF-1.7\n".to_vec();
    let mut offsets = Vec::new();
    for (i, body) in objects.iter().enumerate() {
        offsets.push(out.len());
        out.extend_from_slice(format!("{} 0 obj\n", i + 1).as_bytes());
        out.extend_from_slice(body);
        out.extend_from_slice(b"\nendobj\n");
    }
    let xref = out.len();
    let n = objects.len() + 1;
    out.extend_from_slice(format!("xref\n0 {n}\n0000000000 65535 f \n").as_bytes());
    for off in offsets {
        out.extend_from_slice(format!("{off:010} 00000 n \n").as_bytes());
    }
    out.extend_from_slice(
        format!("trailer\n<< /Size {n} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n").as_bytes(),
    );
    out
}

#[test]
fn sec26_dashed_line_under_a_huge_transform() {
    // From the lexer fuzz target. Ran forever on main (an f32 loop stopped advancing).
    assert_ok("fuzz_dash_huge.pdf");
}

#[test]
fn sec27_forty_eight_thousand_runs_on_one_line() {
    // From the extract fuzz target: quadratic line building, 2.5 s per table call.
    assert_ok("fuzz_long_line.pdf");
}

#[test]
fn sec29_absurd_predictor_on_the_xref_stream_is_refused() {
    // From the extract fuzz target: lopdf allocated 1 TB for one predictor row while
    // loading, which aborts on Linux. Now refused before lopdf sees it.
    assert_eq!(outcome("fuzz_xref_predictor.pdf"), "refused");
}

#[test]
fn sec25_closed_stdout_is_not_a_panic() {
    // `pdfparser extract ... | head` closes the pipe early. println! panicked
    // ("failed printing to stdout: Broken pipe", exit 101).
    use std::io::Read;
    let mut child = Command::new(env!("CARGO_BIN_EXE_pdfparser"))
        .args(["extract", "--format", "text"])
        .arg(corpus("legit_ratio.pdf")) // about 200 KB of text: more than a pipe holds
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("spawn");
    let mut first = [0u8; 16];
    child.stdout.take().unwrap().read_exact(&mut first).unwrap();
    // The read end is dropped here, closing the pipe.
    let out = child.wait_with_output().expect("wait");
    let stderr = String::from_utf8_lossy(&out.stderr);
    assert!(!stderr.contains("panicked"), "{stderr}");
    assert_eq!(out.status.code(), Some(0), "{stderr}");
}

// ---- Every committed file matches its manifest outcome (SEC-21) ----------------------

#[test]
fn every_committed_file_matches_manifest() {
    let manifest = corpus("MANIFEST.json");
    let text = std::fs::read_to_string(&manifest).expect("MANIFEST.json");
    let v: serde_json::Value = serde_json::from_str(&text).expect("manifest json");
    let mut checked = 0;
    let mut wrong = Vec::new();
    for f in v["files"].as_array().expect("files") {
        let name = f["name"].as_str().unwrap();
        let want = f["baseline"].as_str().unwrap();
        // Local-only files (not yet fixed and committed) are skipped here; the Python
        // runner checks them where they exist.
        if f["group"] != "default" || !corpus(name).is_file() || !tracked(name) {
            continue;
        }
        assert!(
            want == "ok" || want == "refused",
            "{name}: committed with baseline {want}; only fixed files are committed"
        );
        let got = outcome(name);
        if got != want {
            wrong.push(format!("{name}: expected {want}, got {got}"));
        }
        checked += 1;
    }
    assert!(wrong.is_empty(), "{wrong:#?}");
    assert!(checked > 0, "no committed robustness files found");
}

/// Whether git tracks the file. Outside a git checkout (a crate tarball), nothing is.
fn tracked(name: &str) -> bool {
    Command::new("git")
        .args(["ls-files", "--error-unmatch"])
        .arg(corpus(name))
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .map(|s| s.success())
        .unwrap_or(false)
}
