//! Content-stream lexer and interpreter on arbitrary bytes (SEC-22).
#![no_main]
use libfuzzer_sys::fuzz_target;
use pdfparser_content::{interpret_page, tokenize, InterpretOptions};
use std::collections::HashMap;

fuzz_target!(|data: &[u8]| {
    let _ = tokenize(data);
    let opts = InterpretOptions {
        capture_rules: true,
        capture_image_placements: true,
        ..InterpretOptions::default()
    };
    let _ = interpret_page(data, &HashMap::new(), &opts);
});
