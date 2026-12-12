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
    let mut child = Command::new(env!("CARGO_BIN_EXE_pdfparser"))
        .args(["extract", "--tables", "--format", "json"])
        .arg(&path)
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
