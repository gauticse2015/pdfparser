//! Whole-document open, text, objects and tables on arbitrary bytes (SEC-22).
#![no_main]
use libfuzzer_sys::fuzz_target;
use pdfparser::{
    Document, ExtractOptions, OpenOptions, ResourceLimits, TableOptions, TablePreset, TextOptions,
};

fuzz_target!(|data: &[u8]| {
    let limits = ResourceLimits {
        max_total_expanded_bytes: 16 << 20,
        max_page_ops: 200_000,
        ..ResourceLimits::default()
    };
    let Ok(doc) = Document::from_bytes(data, OpenOptions { limits }) else {
        return;
    };
    let _ = doc.extract(&ExtractOptions::default());
    let _ = doc.objects();
    // Fast never starts an external renderer.
    let _ = doc.tables(
        &TextOptions::default(),
        &TableOptions::from_preset(TablePreset::Fast),
    );
});
