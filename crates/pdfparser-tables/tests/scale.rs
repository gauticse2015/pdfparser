//! Table detection stays near-linear on one very long line (SEC-27).
//!
//! Found by the SEC-22 extract fuzz target: 48,000 runs on one line took 2.5 s in a
//! release build, because each run added to a line re-summed every run already in it.
use pdfparser_ir::{Matrix3x2, Rect, TextRun};
use pdfparser_tables::{detect_tables_page, TableOptions, TablePreset};
use std::time::{Duration, Instant};

#[test]
fn forty_thousand_runs_on_one_line() {
    let runs: Vec<TextRun> = (0..40_000)
        .map(|i| {
            let x = 100.0 + i as f32 * 5.5;
            TextRun {
                text: "x".into(),
                bbox: Rect {
                    x0: x,
                    y0: 700.0,
                    x1: x + 5.0,
                    y1: 710.0,
                },
                transform: Matrix3x2::identity(),
                font_name: None,
                font_size: 10.0,
                mapping_confidence: 1.0,
                metrics_confidence: 1.0,
                mcid: None,
                invisible: false,
                from_actual_text: false,
            }
        })
        .collect();
    let start = Instant::now();
    for preset in [TablePreset::Fast, TablePreset::Auto] {
        let _ = detect_tables_page(0, &runs, &[], &TableOptions::from_preset(preset));
    }
    // Generous for a debug build on a slow runner; the quadratic version took
    // roughly 17 s here.
    let took = start.elapsed();
    assert!(took < Duration::from_secs(5), "took {took:?}");
}
