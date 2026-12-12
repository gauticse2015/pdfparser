//! A font shared by every page is decoded once per document (SEC-19).
//!
//! Fonts load per page, and each load used to decode and charge the font's ToUnicode
//! CMap again, so a long document ran out of budget part way and later pages lost their
//! text mapping, with no warning.
use flate2::write::ZlibEncoder;
use flate2::Compression;
use pdfparser::{Document, ExtractOptions, OpenOptions, ResourceLimits, WarningCode};
use std::io::Write;

/// A CMap mapping code 0x01 to 'Q', padded with 2,000 more entries.
fn cmap() -> Vec<u8> {
    let mut s = String::from("/CIDInit /ProcSet findresource begin begincmap\n");
    s.push_str("1 beginbfchar <01> <0051> endbfchar\n");
    for block in 0..20 {
        s.push_str("100 beginbfchar\n");
        for i in 0..100 {
            let code = 0x1000 + block * 100 + i;
            s.push_str(&format!("<{code:04X}> <0041>\n"));
        }
        s.push_str("endbfchar\n");
    }
    s.push_str("endcmap end\n");
    s.into_bytes()
}

/// `pages` pages that each show code 0x01 in font F1, whose ToUnicode is one shared
/// FlateDecode stream.
fn pdf(pages: usize) -> Vec<u8> {
    let mut z = ZlibEncoder::new(Vec::new(), Compression::default());
    z.write_all(&cmap()).unwrap();
    let packed = z.finish().unwrap();
    let content = b"BT /F1 12 Tf 72 700 Td <01> Tj ET";

    // 1 catalog, 2 pages, 3 font, 4 ToUnicode, 5 content, then one object per page.
    let kids: Vec<String> = (0..pages).map(|i| format!("{} 0 R", 6 + i)).collect();
    let mut objs: Vec<Vec<u8>> = vec![
        b"<< /Type /Catalog /Pages 2 0 R >>".to_vec(),
        format!(
            "<< /Type /Pages /Kids [{}] /Count {pages} >>",
            kids.join(" ")
        )
        .into_bytes(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /ToUnicode 4 0 R >>".to_vec(),
    ];
    let mut tu = format!(
        "<< /Filter /FlateDecode /Length {} >>\nstream\n",
        packed.len()
    )
    .into_bytes();
    tu.extend_from_slice(&packed);
    tu.extend_from_slice(b"\nendstream");
    objs.push(tu);
    let mut c = format!("<< /Length {} >>\nstream\n", content.len()).into_bytes();
    c.extend_from_slice(content);
    c.extend_from_slice(b"\nendstream");
    objs.push(c);
    for _ in 0..pages {
        objs.push(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 5 0 R \
              /Resources << /Font << /F1 3 0 R >> >> >>"
                .to_vec(),
        );
    }
    let mut out = b"%PDF-1.4\n".to_vec();
    let mut offsets = Vec::new();
    for (i, body) in objs.iter().enumerate() {
        offsets.push(out.len());
        out.extend_from_slice(format!("{} 0 obj\n", i + 1).as_bytes());
        out.extend_from_slice(body);
        out.extend_from_slice(b"\nendobj\n");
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

fn open(pages: usize, budget: u64) -> Document {
    let limits = ResourceLimits {
        max_total_expanded_bytes: budget,
        ..ResourceLimits::default()
    };
    Document::from_bytes(&pdf(pages), OpenOptions { limits }).expect("open")
}

#[test]
fn every_page_keeps_the_shared_cmap() {
    // Room for the CMap ten times (plus content streams), not 300.
    let budget = cmap().len() as u64 * 10 + 300 * 64;
    let doc = open(300, budget);
    let out = doc.extract(&ExtractOptions::default()).expect("extract");
    assert_eq!(out.pages.len(), 300);
    let wrong: Vec<u32> = out
        .pages
        .iter()
        .filter(|p| !p.text.contains('Q'))
        .map(|p| p.index)
        .collect();
    assert!(wrong.is_empty(), "pages without the mapped text: {wrong:?}");
}

#[test]
fn a_cmap_over_budget_is_reported() {
    // Too small for the CMap even once: text falls back, and each page says why.
    let doc = open(3, cmap().len() as u64 / 2);
    let out = doc.extract(&ExtractOptions::default()).expect("extract");
    // Page warnings are collected on the document, each with its page index.
    for page in 0..3u32 {
        let warned = out.warnings.iter().any(|w| {
            w.page == Some(page)
                && w.code == WarningCode::LimitSoft
                && w.message.contains("ToUnicode for font F1")
        });
        assert!(warned, "page {page}: {:?}", out.warnings);
    }
}
