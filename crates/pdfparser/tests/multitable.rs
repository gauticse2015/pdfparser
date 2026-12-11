//! Phase 14 multi-table recovery.
use pdfparser::{Document, TableOptions, TablePreset, TextOptions};
use std::path::PathBuf;

fn corpus(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../benchmark/corpus/real")
        .join(name)
}

#[test]
fn disease_two_tables_36_finds_two() {
    let doc = Document::open(corpus("36_real_two_tables.pdf")).unwrap();
    let opts = TableOptions::from_preset(TablePreset::Auto);
    let tabs = doc
        .page(0)
        .unwrap()
        .tables(&TextOptions::default(), &opts)
        .unwrap();
    // Gold: exactly two tables, 3x10 and 5x9.
    assert_eq!(
        tabs.iter().map(|t| (t.rows, t.cols)).collect::<Vec<_>>(),
        vec![(3, 10), (5, 9)],
        "36 should give the two gold tables"
    );
}

#[test]
fn census_32_finds_both_tables() {
    let doc = Document::open(corpus("32_real_census_table324.pdf")).unwrap();
    let opts = TableOptions::from_preset(TablePreset::Auto);
    let tabs = doc
        .page(0)
        .unwrap()
        .tables(&TextOptions::default(), &opts)
        .unwrap();
    assert_eq!(tabs.len(), 2, "gold has 2 tables");
}
