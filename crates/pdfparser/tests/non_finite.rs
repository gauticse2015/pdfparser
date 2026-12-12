//! Non-finite coordinates must not reach the output or panic a sort (SEC-7).
//!
//! A text matrix of `1e39` overflows `f32` to infinity, and products of infinities give
//! NaN. The cases come from the TA-0 review (`reviewer-repros/repro_nan.rs`).
use pdfparser::{
    Document, ExtractOptions, OpenOptions, TableOptions, TablePreset, TextOptions, WarningCode,
};

/// One-page PDF with `content` as its content stream.
fn pdf(content: &str) -> Vec<u8> {
    let objs = [
        "<< /Type /Catalog /Pages 2 0 R >>".to_string(),
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>".to_string(),
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R \
         /Resources << /Font << /F1 5 0 R >> >> >>"
            .to_string(),
        format!(
            "<< /Length {} >>\nstream\n{}\nendstream",
            content.len(),
            content
        ),
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>".to_string(),
    ];
    let mut out = b"%PDF-1.4\n".to_vec();
    let mut offsets = Vec::new();
    for (i, body) in objs.iter().enumerate() {
        offsets.push(out.len());
        out.extend_from_slice(format!("{} 0 obj\n{}\nendobj\n", i + 1, body).as_bytes());
    }
    let xref = out.len();
    out.extend_from_slice(format!("xref\n0 {}\n0000000000 65535 f \n", objs.len() + 1).as_bytes());
    for off in offsets {
        out.extend_from_slice(format!("{off:010} 00000 n \n").as_bytes());
    }
    out.extend_from_slice(
        format!(
            "trailer\n<< /Size {} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n",
            objs.len() + 1
        )
        .as_bytes(),
    );
    out
}

/// Every `every`-th show uses an overflowing matrix; the rest form a scattered grid.
fn content(every: usize, n: usize, huge: &str) -> String {
    let mut c = String::from("BT /F1 10 Tf\n");
    for i in 0..n {
        if i % every == 0 {
            c.push_str(&format!("{huge} {i} {i} Tm (ab{i}) Tj\n"));
        } else {
            c.push_str(&format!(
                "1 0 0 1 {} {} Tm (a{i} b) Tj\n",
                (i * 37) % 500 + 20,
                (i * 13) % 700 + 20
            ));
        }
    }
    c.push_str("ET\n");
    c
}

const HUGE: [&str; 2] = ["1e39 0 0 1", "1e39 1e39 1e39 1e39"];

#[test]
fn text_runs_have_finite_boxes() {
    for huge in HUGE {
        let doc = Document::from_bytes(&pdf(&content(3, 300, huge)), OpenOptions::default())
            .expect("open");
        let runs = doc
            .page(0)
            .unwrap()
            .text_runs(&TextOptions::default())
            .unwrap();
        let bad: Vec<_> = runs
            .iter()
            .filter(|r| {
                ![r.bbox.x0, r.bbox.y0, r.bbox.x1, r.bbox.y1]
                    .iter()
                    .all(|v| v.is_finite())
            })
            .map(|r| (r.text.clone(), r.bbox))
            .collect();
        assert!(bad.is_empty(), "{huge}: non-finite runs {bad:?}");
        // The finite runs are all still there.
        assert_eq!(
            runs.iter()
                .filter(|r| r.text.starts_with("a") && r.text.contains(' '))
                .count(),
            200
        );
    }
}

#[test]
fn table_detection_survives_non_finite_input() {
    for huge in HUGE {
        for (every, n) in [(3, 600), (2, 1000), (5, 300), (4, 120), (3, 2000)] {
            let bytes = pdf(&content(every, n, huge));
            let r = std::panic::catch_unwind(|| {
                let doc = Document::from_bytes(&bytes, OpenOptions::default()).unwrap();
                let opts = TableOptions::from_preset(TablePreset::Auto);
                doc.tables(&TextOptions::default(), &opts).is_ok()
            });
            assert!(matches!(r, Ok(true)), "{huge} every={every} n={n}: {r:?}");
        }
    }
}

#[test]
fn dropped_items_are_reported() {
    // 300 shows, every third with an overflowing matrix: 100 runs dropped, and said so.
    let doc = Document::from_bytes(&pdf(&content(3, 300, HUGE[0])), OpenOptions::default())
        .expect("open");
    let out = doc.extract(&ExtractOptions::default()).expect("extract");
    let w: Vec<_> = out
        .warnings
        .iter()
        .chain(out.pages.iter().flat_map(|p| p.warnings.iter()))
        .filter(|w| w.message.contains("non_finite_geometry_dropped"))
        .collect();
    assert_eq!(w.len(), 1, "{:?}", out.warnings);
    assert_eq!(w[0].code, WarningCode::Other);
    assert!(w[0].message.contains(":100"), "{}", w[0].message);
}

#[test]
fn a_page_past_the_detection_cap_is_reported() {
    // SEC-17: 50,001 shows on one page. Text is kept; table detection is skipped, and
    // extraction says so.
    let mut c = String::from("BT /F1 10 Tf 100 700 Td ");
    for _ in 0..50_001 {
        c.push_str("(x) Tj ");
    }
    c.push_str("ET\n");
    let doc = Document::from_bytes(&pdf(&c), OpenOptions::default()).expect("open");
    let out = doc.extract(&ExtractOptions::default()).expect("extract");
    assert!(out.warnings.iter().any(|w| w.page == Some(0)
        && w.code == WarningCode::LimitSoft
        && w.message
            .starts_with("table detection skipped: 50001 text runs")));
    let opts = TableOptions::from_preset(TablePreset::Auto);
    let tables = doc
        .page(0)
        .unwrap()
        .tables(&TextOptions::default(), &opts)
        .unwrap();
    assert!(tables.is_empty());
}
