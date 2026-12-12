//! The public table API must not panic on NaN or infinite coordinates (SEC-7).
//!
//! Without the entry-point filter, the first case here panicked in the standard
//! library's sort: "user-provided comparison function does not correctly implement a
//! total order", because `partial_cmp(..).unwrap_or(Equal)` isn't one once NaN appears.
use pdfparser_content::RuleSegment;
use pdfparser_ir::{Matrix3x2, Rect, TextRun};
use pdfparser_tables::{detect_tables_page_with_raster, TableOptions, TablePreset};

fn run(x0: f32, y0: f32, x1: f32, y1: f32, text: &str) -> TextRun {
    TextRun {
        text: text.into(),
        bbox: Rect { x0, y0, x1, y1 },
        transform: Matrix3x2::identity(),
        font_name: None,
        font_size: 10.0,
        mapping_confidence: 1.0,
        metrics_confidence: 1.0,
        mcid: None,
        invisible: false,
        from_actual_text: false,
    }
}

/// Scattered text and rules, with every `every`-th item given a non-finite coordinate.
fn page(n: usize, every: usize, rnd: &mut impl FnMut() -> f32) -> (Vec<TextRun>, Vec<RuleSegment>) {
    let mut runs = Vec::new();
    let mut rules = Vec::new();
    for i in 0..n {
        let (x, y) = (20.0 + rnd() * 560.0, 20.0 + rnd() * 750.0);
        if i % every == 0 {
            let v = [f32::NAN, f32::INFINITY, f32::NEG_INFINITY][i % 3];
            match i % 4 {
                0 => runs.push(run(v, y, v, y + 10.0, "nn")),
                1 => runs.push(run(x, v, x + 30.0, v, "1.5")),
                2 => runs.push(run(v, v, v, v, "x")),
                _ => rules.push(RuleSegment {
                    x0: v,
                    y0: y,
                    x1: x + 100.0,
                    y1: v,
                }),
            }
        } else {
            runs.push(run(x, y, x + 25.0, y + 9.0, &i.to_string()));
            if i % 5 == 0 {
                rules.push(RuleSegment {
                    x0: x,
                    y0: y,
                    x1: x + 200.0,
                    y1: y,
                });
            }
            if i % 7 == 0 {
                rules.push(RuleSegment {
                    x0: x,
                    y0: y,
                    x1: x,
                    y1: y + 150.0,
                });
            }
        }
    }
    (runs, rules)
}

#[test]
fn table_api_never_panics_on_non_finite_coordinates() {
    let mut seed: u64 = 12345;
    let mut rnd = move || {
        seed ^= seed << 13;
        seed ^= seed >> 7;
        seed ^= seed << 17;
        (seed % 10_000) as f32 / 10_000.0
    };
    let mut failures = Vec::new();
    for trial in 0..60 {
        let (n, every) = (30 + (trial * 7) % 600, 2 + trial % 9);
        let (runs, rules) = page(n, every, &mut rnd);
        for preset in [TablePreset::Auto, TablePreset::Fast] {
            let opts = TableOptions::from_preset(preset);
            let r = std::panic::catch_unwind(|| {
                detect_tables_page_with_raster(0, &runs, &rules, &opts, &[], Some((612.0, 792.0)))
                    .len()
            });
            if r.is_err() {
                failures.push((trial, n, every, preset));
            }
        }
    }
    assert!(failures.is_empty(), "panicked: {failures:?}");
}
