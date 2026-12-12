# PDF Parser Accuracy Scoreboard

**Suite:** `regression_basic_stress` · **Docs:** 20 · **ICDAR excluded** (competitive-only)

## Executive summary — table quality

Primary ranking for table-engine work (mean over docs that produce table metrics):

| Rank | Library | cell F1 | detect F1 | shape exact | overall | ms |
|-----:|---------|--------:|----------:|------------:|--------:|---:|
| 1 | **pdfparser** ← **ours** | 0.951 | 0.950 | 1.000 | 94.146 | 54.1 |
| 2 | **tabula** | 0.858 | 0.930 | 0.818 | 53.336 | 773.4 |
| 3 | **camelot_lattice** | 0.773 | 0.930 | 0.727 | 48.403 | 55.5 |
| 4 | **camelot_auto** | 0.773 | 0.877 | 0.727 | 56.256 | 466.4 |
| 5 | **pdfplumber** | 0.771 | 0.933 | 0.727 | 87.187 | 131.8 |
| 6 | **pymupdf** | 0.737 | 0.883 | 0.727 | 87.754 | 143.5 |
| 7 | **img2table** | 0.694 | 0.825 | 0.727 | 43.890 | 410.1 |
| 8 | **camelot_stream** | 0.217 | 0.588 | 0.182 | 64.471 | 46.8 |
| 9 | **pdfminer.six** | 0.000 | 0.400 | 0.000 | 49.609 | 123.8 |
| 10 | **pypdf** | 0.000 | 0.400 | 0.000 | 55.250 | 10.6 |
| 11 | **pypdfium2** | 0.000 | 0.400 | 0.000 | 49.770 | 3.6 |

### Overall product score (text+tables+objects)

| Rank | Library | overall | text F1 | table cell F1 | ms |
|-----:|---------|--------:|--------:|--------------:|---:|
| 1 | **pdfparser** ← **ours** | 94.146 | 0.950 | 0.951 | 54.1 |
| 2 | **pymupdf** | 87.754 | 0.988 | 0.737 | 143.5 |
| 3 | **pdfplumber** | 87.187 | 0.988 | 0.771 | 131.8 |
| 4 | **camelot_stream** | 64.471 | 0.856 | 0.217 | 46.8 |
| 5 | **camelot_auto** | 56.256 | 0.527 | 0.773 | 466.4 |
| 6 | **pypdf** | 55.250 | 1.000 | 0.000 | 10.6 |
| 7 | **tabula** | 53.336 | 0.453 | 0.858 | 773.4 |
| 8 | **pypdfium2** | 49.770 | 0.988 | 0.000 | 3.6 |
| 9 | **pdfminer.six** | 49.609 | 0.975 | 0.000 | 123.8 |
| 10 | **camelot_lattice** | 48.403 | 0.409 | 0.773 | 55.5 |
| 11 | **img2table** | 43.890 | 0.365 | 0.694 | 410.1 |

> Table-primary tools (`camelot_*`, `img2table`) get lower **overall** when outside-table tokens are missing — judge them on **cell F1 / detect F1**.

---

**Generated:** auto · **Docs scored:** 20 · **Libraries:** camelot_auto, camelot_lattice, camelot_stream, img2table, pdfminer.six, pdfparser, pdfplumber, pymupdf, pypdf, pypdfium2, tabula

## Metric definitions
| Metric | Meaning | Range |
|--------|---------|-------|
| **overall_score** | Weighted blend of text / tables / objects (per-doc weights in GT) | 0–100 |
| **text_token_f1** | F1 on required substrings (`must_contain`) | 0–1 |
| **text_cer** | Character Error Rate vs `reference_text` (lower better) | 0–1+ |
| **table_detect_f1** | F1 on table *count* vs expected | 0–1 |
| **table_row/col_accuracy** | Fraction of gold tables with exact row/col counts | 0–1 |
| **table_cell_f1** | Micro F1 of normalized cell text after table alignment | 0–1 |
| **images/forms/links/outline** | Count or set accuracy vs gold | 0–1 |

Scores are only computed when gold exists for that component. Synthetic docs have full table grids; real docs often have count-only gold.

## Overall leaderboard (mean over successful runs)
| Library | overall | text | text F1 | CER↓ | table | detect F1 | cell F1 | objects | ms |
|---------|--------:|-----:|--------:|-----:|------:|----------:|--------:|--------:|---:|
| pdfparser | 94.146 | 95.000 | 0.950 | 0.000 | 93.916 | 0.950 | 0.951 | 100.000 | 54.1 |
| pymupdf | 87.754 | 98.750 | 0.988 | 0.000 | 85.291 | 0.883 | 0.737 | 100.000 | 143.5 |
| pdfplumber | 87.187 | 97.413 | 0.988 | 0.267 | 88.693 | 0.933 | 0.771 | 97.500 | 131.8 |
| camelot_stream | 64.471 | 84.154 | 0.856 | 0.276 | 31.345 | 0.588 | 0.217 | 0.000 | 46.8 |
| camelot_auto | 56.256 | 51.315 | 0.527 | 0.770 | 79.443 | 0.877 | 0.773 | 0.000 | 466.4 |
| pypdf | 55.250 | 100.000 | 1.000 | 0.000 | 40.000 | 0.400 | 0.000 | 100.000 | 10.6 |
| tabula | 53.336 | 45.282 | 0.453 | 1.000 | 87.987 | 0.930 | 0.858 | 0.000 | 773.4 |
| pypdfium2 | 49.770 | 98.645 | 0.988 | 0.021 | 40.000 | 0.400 | 0.000 | 0.000 | 3.6 |
| pdfminer.six | 49.609 | 96.104 | 0.975 | 0.279 | 40.000 | 0.400 | 0.000 | 97.500 | 123.8 |
| camelot_lattice | 48.403 | 40.896 | 0.409 | 1.000 | 88.127 | 0.930 | 0.773 | 0.000 | 55.5 |
| img2table | 43.890 | 36.510 | 0.365 | 1.000 | 78.253 | 0.825 | 0.694 | 0.000 | 410.1 |

## Grid-gold subset (synthetic tables with full cell grids)
Best apples-to-apples table quality comparison.

| Library | n | detect F1 | shape exact | cell F1 | table score |
|---------|--:|----------:|------------:|--------:|------------:|
| pdfparser | 11 | 1.000 | 1.000 | 0.951 | 98.029 |
| pymupdf | 11 | 0.818 | 0.727 | 0.737 | 76.286 |
| pdfplumber | 11 | 0.909 | 0.727 | 0.771 | 80.856 |
| camelot_stream | 11 | 0.970 | 0.182 | 0.217 | 47.172 |
| camelot_auto | 11 | 1.000 | 0.727 | 0.773 | 84.088 |
| pypdf | 11 | 0.000 | 0.000 | 0.000 | 0.000 |
| tabula | 11 | 1.000 | 0.818 | 0.858 | 89.756 |
| pypdfium2 | 11 | 0.000 | 0.000 | 0.000 | 0.000 |
| pdfminer.six | 11 | 0.000 | 0.000 | 0.000 | 0.000 |
| camelot_lattice | 11 | 0.909 | 0.727 | 0.773 | 80.906 |
| img2table | 11 | 0.818 | 0.727 | 0.694 | 74.558 |

## By tier

### basic

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|
| pdfparser | 12 | 91.667 | 91.667 | 91.667 | 0.917 | 1.000 | 1.000 | 100.000 |
| pymupdf | 12 | 87.422 | 100.000 | 83.235 | 0.833 | 0.594 | 0.600 | 100.000 |
| pdfplumber | 12 | 84.543 | 97.772 | 86.250 | 0.917 | 0.600 | 0.600 | 95.833 |
| camelot_stream | 11 | 75.792 | 92.337 | 27.727 | 0.455 | 0.400 | 0.400 | 0.000 |
| camelot_auto | 11 | 41.102 | 45.421 | 79.091 | 0.909 | 0.600 | 0.600 | 0.000 |
| pypdf | 12 | 70.417 | 100.000 | 58.333 | 0.583 | 0.000 | 0.000 | 100.000 |
| tabula | 11 | 38.523 | 37.273 | 85.000 | 0.909 | 0.800 | 0.800 | 0.000 |
| pypdfium2 | 12 | 63.367 | 99.825 | 58.333 | 0.583 | 0.000 | 0.000 | 0.000 |
| pdfminer.six | 12 | 61.016 | 93.506 | 58.333 | 0.583 | 0.000 | 0.000 | 95.833 |
| camelot_lattice | 11 | 29.811 | 29.697 | 85.000 | 0.909 | 0.600 | 0.600 | 0.000 |
| img2table | 11 | 25.530 | 22.121 | 72.727 | 0.727 | 0.600 | 0.600 | 0.000 |

### stress

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|
| pdfparser | 8 | 97.865 | 100.000 | 97.289 | 1.000 | 0.910 | 1.000 | 100.000 |
| pymupdf | 8 | 88.253 | 96.875 | 88.374 | 0.958 | 0.856 | 0.833 | 100.000 |
| pdfplumber | 8 | 91.152 | 96.875 | 92.358 | 0.958 | 0.914 | 0.833 | 100.000 |
| camelot_stream | 8 | 48.905 | 72.902 | 36.319 | 0.771 | 0.065 | 0.000 | — |
| camelot_auto | 8 | 77.092 | 59.420 | 79.927 | 0.833 | 0.916 | 0.833 | — |
| pypdf | 8 | 32.500 | 100.000 | 12.500 | 0.125 | 0.000 | 0.000 | 100.000 |
| tabula | 8 | 73.705 | 56.295 | 92.095 | 0.958 | 0.905 | 0.833 | — |
| pypdfium2 | 8 | 29.375 | 96.875 | 12.500 | 0.125 | 0.000 | 0.000 | — |
| pdfminer.six | 8 | 32.500 | 100.000 | 12.500 | 0.125 | 0.000 | 0.000 | 100.000 |
| camelot_lattice | 8 | 73.967 | 56.295 | 92.427 | 0.958 | 0.916 | 0.833 | — |
| img2table | 8 | 69.134 | 56.295 | 85.850 | 0.958 | 0.771 | 0.833 | — |

### hard

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|

### real

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|

## Per-document matrix (overall score)

| Doc | camelot_auto | camelot_lattice | camelot_stream | img2table | pdfminer.six | pdfparser | pdfplumber | pymupdf | pypdf | pypdfium2 | tabula |
|-----|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| `01_simple_text` | 0.0 | 0.0 | 99.4 | 0.0 | 99.5 | 100.0 | 100.0 | 100.0 | 100.0 | 99.4 | 0.0 |
| `02_multi_column` | 73.0 | 0.0 | 73.0 | 0.0 | 72.7 | 100.0 | 73.3 | 100.0 | 100.0 | 98.5 | 0.0 |
| `03_large_multipage` | — | — | — | — | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | — |
| `04_image_heavy` | 0.0 | 0.0 | 100.0 | 0.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| `05_special_objects` | 0.0 | 0.0 | 30.0 | 0.0 | 65.0 | 100.0 | 65.0 | 100.0 | 100.0 | 30.0 | 0.0 |
| `06_table_lattice` | 95.8 | 95.8 | 51.2 | 95.8 | 25.0 | 100.0 | 100.0 | 100.0 | 25.0 | 25.0 | 95.8 |
| `07_table_stream` | 51.2 | 0.0 | 51.2 | 0.0 | 25.0 | 100.0 | 25.0 | 25.0 | 25.0 | 25.0 | 95.8 |
| `08_table_partial_border` | 47.1 | 47.1 | 95.8 | 0.0 | 25.0 | 100.0 | 51.2 | 25.0 | 25.0 | 25.0 | 47.1 |
| `09_table_complex` | 100.0 | 100.0 | 48.0 | 100.0 | 20.0 | 100.0 | 100.0 | 99.1 | 20.0 | 20.0 | 100.0 |
| `10_mixed_document` | 85.0 | 85.0 | 85.0 | 85.0 | 50.0 | 100.0 | 100.0 | 100.0 | 50.0 | 37.5 | 85.0 |
| `11_rotated_page` | 0.0 | 0.0 | 100.0 | 0.0 | 50.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| `12_encrypted_password` | 0.0 | 0.0 | 100.0 | FAIL | 100.0 | FAIL | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| `20_bank_statement_multipage` | 72.0 | 72.0 | 79.4 | 59.5 | 30.0 | 100.0 | 89.1 | 76.7 | 30.0 | 30.0 | 72.0 |
| `21_table_overflow_cells` | 85.5 | 85.5 | 48.0 | 85.5 | 20.0 | 89.5 | 89.5 | 89.5 | 20.0 | 20.0 | 85.5 |
| `22_table_merged_headers` | 96.7 | 96.7 | 45.5 | 95.1 | 20.0 | 99.2 | 99.2 | 95.8 | 20.0 | 20.0 | 95.0 |
| `23_side_by_side_tables` | 95.0 | 95.0 | 46.1 | 95.0 | 20.0 | 98.2 | 100.0 | 96.4 | 20.0 | 20.0 | 95.0 |
| `24_invoice_line_items` | 64.3 | 64.3 | 38.8 | 39.7 | 25.0 | 96.0 | 76.4 | 76.4 | 25.0 | 25.0 | 63.9 |
| `25_dense_numeric_grid` | 96.2 | 96.2 | 41.0 | 96.2 | 15.0 | 100.0 | 100.0 | 99.9 | 15.0 | 15.0 | 96.2 |
| `26_watermark_overlap` | 25.0 | 0.0 | 50.0 | 0.0 | 100.0 | 100.0 | 75.0 | 75.0 | 100.0 | 75.0 | 0.0 |
| `27_table_with_footnotes` | 82.0 | 82.0 | 42.5 | 82.0 | 30.0 | 100.0 | 100.0 | 96.3 | 30.0 | 30.0 | 82.0 |

## Per-document table cell F1 (grid gold only)

| Doc | camelot_auto | camelot_lattice | camelot_stream | img2table | pdfminer.six | pdfparser | pdfplumber | pymupdf | pypdf | pypdfium2 | tabula |
|-----|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| `06_table_lattice` | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| `07_table_stream` | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 |
| `08_table_partial_border` | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| `09_table_complex` | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.971 | 0.000 | 0.000 | 1.000 |
| `10_mixed_document` | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 1.000 |
| `21_table_overflow_cells` | 0.673 | 0.673 | 0.000 | 0.673 | 0.000 | 0.673 | 0.673 | 0.673 | 0.000 | 0.000 | 0.673 |
| `22_table_merged_headers` | 0.974 | 0.974 | 0.000 | 0.925 | 0.000 | 0.974 | 0.974 | 0.868 | 0.000 | 0.000 | 0.921 |
| `23_side_by_side_tables` | 1.000 | 1.000 | 0.389 | 1.000 | 0.000 | 0.944 | 1.000 | 0.889 | 0.000 | 0.000 | 1.000 |
| `24_invoice_line_items` | 0.853 | 0.853 | 0.000 | 0.030 | 0.000 | 0.867 | 0.839 | 0.839 | 0.000 | 0.000 | 0.839 |
| `25_dense_numeric_grid` | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.997 | 0.000 | 0.000 | 1.000 |
| `27_table_with_footnotes` | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.867 | 0.000 | 0.000 | 1.000 |

## How to compare `pdfparser` later
1. Add an adapter returning the same extract fields.
2. Re-run `python benchmark/scripts/run_accuracy_benchmark.py`.
3. Read **overall_score**, **table_cell_f1** (grid subset), **table_detect_f1**, **text_cer**.
4. Target bars (from competitors on this harness):
   - text_token_f1 ≥ best competitor on basic/stress
   - table_cell_f1 ≥ pdfplumber on grid-gold subset
   - table_detect_f1 high on statements with multi-page tolerance
   - low false positives on IRS/NIST (detect F1 with expected 0)

---
*Machine-generated scoreboard. Re-run after corpus/gold changes.*

## Run metadata

- **Suite:** `regression_basic_stress` (ICDAR never included in regression)
- **Documents scored:** 20
- **Libraries:** pdfparser, camelot_lattice, camelot_stream, camelot_auto, img2table, pdfplumber, pymupdf, pdfminer.six, pypdf, pypdfium2, tabula
- **Note:** `camelot_*` / `img2table` / `tabula` are table-primary; text scores use cell-concatenated text only (outside-table tokens may miss).
- **Tabula:** skipped when no working JRE is installed.

## Table-quality leaderboard (mean over docs with table gold)

| Rank | Library | detect F1 | shape exact | cell F1 | table score | ms |
|-----:|---------|----------:|------------:|--------:|------------:|---:|
| 1 | **pdfparser** | 0.950 | 1.000 | 0.951 | 93.916 | 54.1 |
| 2 | **tabula** | 0.930 | 0.818 | 0.858 | 87.987 | 773.4 |
| 3 | **camelot_lattice** | 0.930 | 0.727 | 0.773 | 88.127 | 55.5 |
| 4 | **camelot_auto** | 0.877 | 0.727 | 0.773 | 79.443 | 466.4 |
| 5 | **pdfplumber** | 0.933 | 0.727 | 0.771 | 88.693 | 131.8 |
| 6 | **pymupdf** | 0.883 | 0.727 | 0.737 | 85.291 | 143.5 |
| 7 | **img2table** | 0.825 | 0.727 | 0.694 | 78.253 | 410.1 |
| 8 | **camelot_stream** | 0.588 | 0.182 | 0.217 | 31.345 | 46.8 |
| 9 | **pdfminer.six** | 0.400 | 0.000 | 0.000 | 40.000 | 123.8 |
| 10 | **pypdf** | 0.400 | 0.000 | 0.000 | 40.000 | 10.6 |
| 11 | **pypdfium2** | 0.400 | 0.000 | 0.000 | 40.000 | 3.6 |

## Hard tier (structure stress 50–62)

| Library | n | detect F1 | shape exact | cell F1 | table score | overall |
|---------|--:|----------:|------------:|--------:|------------:|--------:|

## How to re-run

```bash
cargo build --release -p pdfparser-cli
source .venv/bin/activate
python benchmark/scripts/run_accuracy_benchmark.py --suite regression
python benchmark/scripts/run_accuracy_benchmark.py --suite regression_hard
```

Competitive ICDAR (external, not this scoreboard): see `docs/camelot-comparison-replication.md`.
