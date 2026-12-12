//! ToUnicode CMap parser on arbitrary bytes (SEC-22).
#![no_main]
use libfuzzer_sys::fuzz_target;
use pdfparser_fonts::ToUnicodeMap;

fuzz_target!(|data: &[u8]| {
    if let Ok(map) = ToUnicodeMap::parse(data) {
        for code in [0u32, 1, 0x41, 0xFFFF] {
            let _ = map.get(code);
        }
    }
});
