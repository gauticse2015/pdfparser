//! One bad page doesn't fail the whole document (SEC-18).
use pdfparser::{Document, ExtractOptions, OpenOptions, WarningCode};

/// Three pages showing "one", "two", "three"; page 2's content stream uses a filter
/// that can't be decoded, so that page fails.
fn pdf() -> Vec<u8> {
    let page = |content: u32| {
        format!(
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {content} 0 R \
             /Resources << /Font << /F1 9 0 R >> >> >>"
        )
    };
    let stream = |text: &str| {
        let body = format!("BT /F1 12 Tf 72 700 Td ({text}) Tj ET");
        format!("<< /Length {} >>\nstream\n{body}\nendstream", body.len())
    };
    let objs = [
        "<< /Type /Catalog /Pages 2 0 R >>".to_string(),
        "<< /Type /Pages /Kids [3 0 R 4 0 R 5 0 R] /Count 3 >>".to_string(),
        page(6),
        page(7),
        page(8),
        stream("one"),
        "<< /Length 4 /Filter /JBIG2Decode >>\nstream\nxxxx\nendstream".to_string(),
        stream("three"),
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>".to_string(),
    ];
    let mut out = b"%PDF-1.4\n".to_vec();
    let mut offsets = Vec::new();
    for (i, body) in objs.iter().enumerate() {
        offsets.push(out.len());
        out.extend_from_slice(format!("{} 0 obj\n{body}\nendobj\n", i + 1).as_bytes());
    }
    let xref = out.len();
    let n = objs.len() + 1;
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
fn a_bad_page_is_skipped_and_reported() {
    let doc = Document::from_bytes(&pdf(), OpenOptions::default()).expect("open");
    let out = doc
        .extract(&ExtractOptions::default())
        .expect("the other pages");
    assert_eq!(out.pages.len(), 3);
    assert!(out.pages[0].text.contains("one"));
    assert!(out.pages[1].text.is_empty() && out.pages[1].elements.is_empty());
    assert!(out.pages[2].text.contains("three"));
    assert!(out.partial);
    let skipped: Vec<_> = out
        .warnings
        .iter()
        .filter(|w| w.code == WarningCode::PageSkipped)
        .collect();
    assert_eq!(skipped.len(), 1, "{:?}", out.warnings);
    assert_eq!(skipped[0].page, Some(1));
    assert!(
        skipped[0].message.contains("JBIG2Decode"),
        "{}",
        skipped[0].message
    );
}

#[test]
fn a_clean_document_is_not_partial() {
    let doc = Document::open(
        std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../../benchmark/corpus/11_rotated_page.pdf"),
    )
    .unwrap();
    let out = doc.extract(&ExtractOptions::default()).unwrap();
    assert!(!out.partial);
    assert!(!out
        .warnings
        .iter()
        .any(|w| w.code == WarningCode::PageSkipped));
}
