//! Stream filters and predictors on arbitrary bytes (SEC-22).
//!
//! The first bytes choose a filter chain and predictor parameters; the rest is data.
#![no_main]
use libfuzzer_sys::fuzz_target;
use lopdf::{Dictionary, Object};
use pdfparser_core::{decode_stream_data, ResourceGovernor, ResourceLimits};

const FILTERS: [&str; 6] = [
    "FlateDecode",
    "ASCIIHexDecode",
    "ASCII85Decode",
    "RunLengthDecode",
    "LZWDecode",
    "DCTDecode",
];

fuzz_target!(|data: &[u8]| {
    if data.len() < 4 {
        return;
    }
    let (head, body) = data.split_at(4);
    let mut dict = Dictionary::new();
    let chain: Vec<Object> = (0..(head[0] % 3) as usize + 1)
        .map(|i| {
            Object::Name(
                FILTERS[(head[i] as usize) % FILTERS.len()]
                    .as_bytes()
                    .to_vec(),
            )
        })
        .collect();
    dict.set("Filter", Object::Array(chain));
    if head[3] & 1 == 1 {
        let mut parms = Dictionary::new();
        parms.set(
            "Predictor",
            Object::Integer([2, 10, 12, 15][(head[3] >> 1) as usize % 4]),
        );
        parms.set("Columns", Object::Integer(i64::from(head[1]) - 8));
        parms.set("Colors", Object::Integer(i64::from(head[2] % 6)));
        parms.set(
            "BitsPerComponent",
            Object::Integer([1, 2, 4, 8, 16, 3][(head[3] >> 3) as usize % 6]),
        );
        dict.set("DecodeParms", Object::Dictionary(parms));
    }
    // A small budget keeps each run fast; bombs must stop at it.
    let gov = ResourceGovernor::new(ResourceLimits {
        max_total_expanded_bytes: 8 << 20,
        ..ResourceLimits::default()
    });
    let _ = decode_stream_data(&dict, body, &gov);
});
