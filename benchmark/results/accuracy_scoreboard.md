# PDF Parser Accuracy Scoreboard

**Suite:** `regression` · **Docs:** 33 · **ICDAR excluded** (competitive-only)

## Executive summary — table quality

Primary ranking for table-engine work (mean over docs that produce table metrics):

| Rank | Library | cell F1 | detect F1 | shape exact | overall | ms |
|-----:|---------|--------:|----------:|------------:|--------:|---:|
| 1 | **pdfparser** ← **ours** | 0.962 | 0.960 | 0.979 | 95.443 | 30.4 |
| 2 | **pdfplumber** | 0.823 | 0.919 | 0.812 | 88.282 | 50.9 |
| 3 | **camelot_auto** | 0.816 | 0.917 | 0.792 | 68.612 | 314.7 |
| 4 | **camelot_lattice** | 0.797 | 0.885 | 0.771 | 60.322 | 22.0 |
| 5 | **pymupdf** | 0.776 | 0.889 | 0.812 | 87.868 | 57.9 |
| 6 | **camelot_stream** | 0.357 | 0.698 | 0.333 | 63.410 | 17.4 |
| 7 | **pdfminer.six** | 0.000 | 0.242 | 0.000 | 35.975 | 51.5 |
| 8 | **pypdf** | 0.000 | 0.242 | 0.000 | 39.394 | 4.5 |
| 9 | **pypdfium2** | 0.000 | 0.242 | 0.000 | 36.073 | 1.7 |
| 10 | **img2table** | — | — | — | — | — |

### Hard tier only (structure stress)

| Rank | Library | cell F1 | detect F1 | shape exact | overall |
|-----:|---------|--------:|----------:|------------:|--------:|
| 1 | **pdfparser** ← **ours** | 0.971 | 0.974 | 0.962 | 97.439 |
| 2 | **pdfplumber** | 0.867 | 0.897 | 0.885 | 89.968 |
| 3 | **camelot_auto** | 0.853 | 0.974 | 0.846 | 86.669 |
| 4 | **camelot_lattice** | 0.817 | 0.821 | 0.808 | 77.741 |
| 5 | **pymupdf** | 0.810 | 0.897 | 0.885 | 88.044 |
| 6 | **camelot_stream** | 0.475 | 0.859 | 0.462 | 61.860 |
| 7 | **pdfminer.six** | 0.000 | 0.000 | 0.000 | 15.000 |
| 8 | **pypdf** | 0.000 | 0.000 | 0.000 | 15.000 |
| 9 | **pypdfium2** | 0.000 | 0.000 | 0.000 | 15.000 |

### Overall product score (text+tables+objects)

| Rank | Library | overall | text F1 | table cell F1 | ms |
|-----:|---------|--------:|--------:|--------------:|---:|
| 1 | **pdfparser** ← **ours** | 95.443 | 0.970 | 0.962 | 30.4 |
| 2 | **pdfplumber** | 88.282 | 0.992 | 0.823 | 50.9 |
| 3 | **pymupdf** | 87.868 | 0.992 | 0.776 | 57.9 |
| 4 | **camelot_auto** | 68.612 | 0.603 | 0.816 | 314.7 |
| 5 | **camelot_stream** | 63.410 | 0.788 | 0.357 | 17.4 |
| 6 | **camelot_lattice** | 60.322 | 0.470 | 0.797 | 22.0 |
| 7 | **pypdf** | 39.394 | 1.000 | 0.000 | 4.5 |
| 8 | **pypdfium2** | 36.073 | 0.992 | 0.000 | 1.7 |
| 9 | **pdfminer.six** | 35.975 | 0.985 | 0.000 | 51.5 |
| 10 | **img2table** | — | — | — | — |

> Table-primary tools (`camelot_*`, `img2table`) get lower **overall** when outside-table tokens are missing — judge them on **cell F1 / detect F1**.

---

**Generated:** auto · **Docs scored:** 33 · **Libraries:** camelot_auto, camelot_lattice, camelot_stream, img2table, pdfminer.six, pdfparser, pdfplumber, pymupdf, pypdf, pypdfium2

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
| pdfparser | 95.443 | 96.970 | 0.970 | 0.000 | 95.126 | 0.960 | 0.962 | 100.000 | 30.4 |
| pdfplumber | 88.282 | 98.432 | 0.992 | 0.267 | 88.498 | 0.919 | 0.823 | 98.485 | 50.9 |
| pymupdf | 87.868 | 99.242 | 0.992 | 0.000 | 85.544 | 0.889 | 0.776 | 100.000 | 57.9 |
| camelot_auto | 68.612 | 59.464 | 0.603 | 0.770 | 83.475 | 0.917 | 0.816 | 0.000 | 314.7 |
| camelot_stream | 63.410 | 77.942 | 0.788 | 0.276 | 43.239 | 0.698 | 0.357 | 0.000 | 17.4 |
| camelot_lattice | 60.322 | 46.975 | 0.470 | 1.000 | 85.477 | 0.885 | 0.797 | 0.000 | 22.0 |
| pypdf | 39.394 | 100.000 | 1.000 | 0.000 | 24.242 | 0.242 | 0.000 | 100.000 | 4.5 |
| pypdfium2 | 36.073 | 99.179 | 0.992 | 0.021 | 24.242 | 0.242 | 0.000 | 0.000 | 1.7 |
| pdfminer.six | 35.975 | 97.638 | 0.985 | 0.279 | 24.242 | 0.242 | 0.000 | 98.485 | 51.5 |
| img2table | — | — | — | — | — | — | — | — | — |

## Grid-gold subset (synthetic tables with full cell grids)
Best apples-to-apples table quality comparison.

| Library | n | detect F1 | shape exact | cell F1 | table score |
|---------|--:|----------:|------------:|--------:|------------:|
| pdfparser | 24 | 0.986 | 0.979 | 0.962 | 97.465 |
| pdfplumber | 24 | 0.903 | 0.812 | 0.823 | 84.833 |
| pymupdf | 24 | 0.861 | 0.812 | 0.776 | 81.512 |
| camelot_auto | 24 | 0.986 | 0.792 | 0.816 | 86.948 |
| camelot_stream | 24 | 0.910 | 0.333 | 0.357 | 54.458 |
| camelot_lattice | 24 | 0.861 | 0.771 | 0.797 | 81.283 |
| pypdf | 24 | 0.000 | 0.000 | 0.000 | 0.000 |
| pypdfium2 | 24 | 0.000 | 0.000 | 0.000 | 0.000 |
| pdfminer.six | 24 | 0.000 | 0.000 | 0.000 | 0.000 |
| img2table | 0 | — | — | — | — |

## By tier

### basic

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|
| pdfparser | 12 | 91.667 | 91.667 | 91.667 | 0.917 | 1.000 | 1.000 | 100.000 |
| pdfplumber | 12 | 84.543 | 97.772 | 86.250 | 0.917 | 0.600 | 0.600 | 95.833 |
| pymupdf | 12 | 87.422 | 100.000 | 83.235 | 0.833 | 0.594 | 0.600 | 100.000 |
| camelot_auto | 11 | 41.102 | 45.421 | 79.091 | 0.909 | 0.600 | 0.600 | 0.000 |
| camelot_stream | 11 | 75.792 | 92.337 | 27.727 | 0.455 | 0.400 | 0.400 | 0.000 |
| camelot_lattice | 11 | 29.811 | 29.697 | 85.000 | 0.909 | 0.600 | 0.600 | 0.000 |
| pypdf | 12 | 70.417 | 100.000 | 58.333 | 0.583 | 0.000 | 0.000 | 100.000 |
| pypdfium2 | 12 | 63.367 | 99.825 | 58.333 | 0.583 | 0.000 | 0.000 | 0.000 |
| pdfminer.six | 12 | 61.016 | 93.506 | 58.333 | 0.583 | 0.000 | 0.000 | 95.833 |

### stress

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|
| pdfparser | 8 | 97.865 | 100.000 | 97.289 | 1.000 | 0.910 | 1.000 | 100.000 |
| pdfplumber | 8 | 91.152 | 96.875 | 92.358 | 0.958 | 0.914 | 0.833 | 100.000 |
| pymupdf | 8 | 88.253 | 96.875 | 88.374 | 0.958 | 0.856 | 0.833 | 100.000 |
| camelot_auto | 8 | 77.092 | 59.420 | 79.927 | 0.833 | 0.916 | 0.833 | — |
| camelot_stream | 8 | 48.905 | 72.902 | 36.319 | 0.771 | 0.065 | 0.000 | — |
| camelot_lattice | 8 | 73.967 | 56.295 | 92.427 | 0.958 | 0.916 | 0.833 | — |
| pypdf | 8 | 32.500 | 100.000 | 12.500 | 0.125 | 0.000 | 0.000 | 100.000 |
| pypdfium2 | 8 | 29.375 | 96.875 | 12.500 | 0.125 | 0.000 | 0.000 | — |
| pdfminer.six | 8 | 32.500 | 100.000 | 12.500 | 0.125 | 0.000 | 0.000 | 100.000 |

### hard

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|
| pdfparser | 13 | 97.439 | 100.000 | 96.987 | 0.974 | 0.971 | 0.962 | 100.000 |
| pdfplumber | 13 | 89.968 | 100.000 | 88.198 | 0.897 | 0.867 | 0.885 | 100.000 |
| pymupdf | 13 | 88.044 | 100.000 | 85.934 | 0.897 | 0.810 | 0.885 | 100.000 |
| camelot_auto | 13 | 86.669 | 71.374 | 89.369 | 0.974 | 0.853 | 0.846 | — |
| camelot_stream | 13 | 61.860 | 68.865 | 60.623 | 0.859 | 0.475 | 0.462 | — |
| camelot_lattice | 13 | 77.741 | 55.861 | 81.603 | 0.821 | 0.817 | 0.808 | — |
| pypdf | 13 | 15.000 | 100.000 | 0.000 | 0.000 | 0.000 | 0.000 | 100.000 |
| pypdfium2 | 13 | 15.000 | 100.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |
| pdfminer.six | 13 | 15.000 | 100.000 | 0.000 | 0.000 | 0.000 | 0.000 | 100.000 |

### real

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|

## Per-document matrix (overall score)

| Doc | camelot_auto | camelot_lattice | camelot_stream | img2table | pdfminer.six | pdfparser | pdfplumber | pymupdf | pypdf | pypdfium2 |
|-----|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| `01_simple_text` | 0.0 | 0.0 | 99.4 | FAIL | 99.5 | 100.0 | 100.0 | 100.0 | 100.0 | 99.4 |
| `02_multi_column` | 73.0 | 0.0 | 73.0 | FAIL | 72.7 | 100.0 | 73.3 | 100.0 | 100.0 | 98.5 |
| `03_large_multipage` | — | — | — | — | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| `04_image_heavy` | 0.0 | 0.0 | 100.0 | FAIL | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| `05_special_objects` | 0.0 | 0.0 | 30.0 | FAIL | 65.0 | 100.0 | 65.0 | 100.0 | 100.0 | 30.0 |
| `06_table_lattice` | 95.8 | 95.8 | 51.2 | FAIL | 25.0 | 100.0 | 100.0 | 100.0 | 25.0 | 25.0 |
| `07_table_stream` | 51.2 | 0.0 | 51.2 | FAIL | 25.0 | 100.0 | 25.0 | 25.0 | 25.0 | 25.0 |
| `08_table_partial_border` | 47.1 | 47.1 | 95.8 | FAIL | 25.0 | 100.0 | 51.2 | 25.0 | 25.0 | 25.0 |
| `09_table_complex` | 100.0 | 100.0 | 48.0 | FAIL | 20.0 | 100.0 | 100.0 | 99.1 | 20.0 | 20.0 |
| `10_mixed_document` | 85.0 | 85.0 | 85.0 | FAIL | 50.0 | 100.0 | 100.0 | 100.0 | 50.0 | 37.5 |
| `11_rotated_page` | 0.0 | 0.0 | 100.0 | FAIL | 50.0 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 |
| `12_encrypted_password` | 0.0 | 0.0 | 100.0 | FAIL | 100.0 | FAIL | 100.0 | 100.0 | 100.0 | 100.0 |
| `20_bank_statement_multipage` | 72.0 | 72.0 | 79.4 | FAIL | 30.0 | 100.0 | 89.1 | 76.7 | 30.0 | 30.0 |
| `21_table_overflow_cells` | 85.5 | 85.5 | 48.0 | FAIL | 20.0 | 89.5 | 89.5 | 89.5 | 20.0 | 20.0 |
| `22_table_merged_headers` | 96.7 | 96.7 | 45.5 | FAIL | 20.0 | 99.2 | 99.2 | 95.8 | 20.0 | 20.0 |
| `23_side_by_side_tables` | 95.0 | 95.0 | 46.1 | FAIL | 20.0 | 98.2 | 100.0 | 96.4 | 20.0 | 20.0 |
| `24_invoice_line_items` | 64.3 | 64.3 | 38.8 | FAIL | 25.0 | 96.0 | 76.4 | 76.4 | 25.0 | 25.0 |
| `25_dense_numeric_grid` | 96.2 | 96.2 | 41.0 | FAIL | 15.0 | 100.0 | 100.0 | 99.9 | 15.0 | 15.0 |
| `26_watermark_overlap` | 25.0 | 0.0 | 50.0 | FAIL | 100.0 | 100.0 | 75.0 | 75.0 | 100.0 | 75.0 |
| `27_table_with_footnotes` | 82.0 | 82.0 | 42.5 | FAIL | 30.0 | 100.0 | 100.0 | 96.3 | 30.0 | 30.0 |
| `50_multi_table_stacked_page` | 96.2 | 96.2 | 96.2 | FAIL | 15.0 | 100.0 | 100.0 | 98.1 | 15.0 | 15.0 |
| `51_multi_table_multipage` | 93.6 | 93.6 | 59.5 | FAIL | 15.0 | 100.0 | 97.6 | 96.4 | 15.0 | 15.0 |
| `52_page_border_noise` | 44.8 | 90.0 | 90.0 | FAIL | 15.0 | 100.0 | 100.0 | 98.3 | 15.0 | 15.0 |
| `53_column_span_header` | 97.5 | 97.5 | 42.2 | FAIL | 15.0 | 100.0 | 100.0 | 95.5 | 15.0 | 15.0 |
| `54_row_span_categories` | 97.5 | 97.5 | 44.8 | FAIL | 15.0 | 100.0 | 100.0 | 93.9 | 15.0 | 15.0 |
| `55_gap_broken_corners` | 96.2 | 0.0 | 96.2 | FAIL | 15.0 | 100.0 | 100.0 | 96.6 | 15.0 | 15.0 |
| `56_stacked_uneven_tables` | 95.0 | 95.0 | 50.9 | FAIL | 15.0 | 100.0 | 98.0 | 97.0 | 15.0 | 15.0 |
| `57_wide_statistical_grid` | 97.9 | 97.9 | 44.8 | FAIL | 15.0 | 100.0 | 100.0 | 99.3 | 15.0 | 15.0 |
| `58_multipage_continued_table` | 95.0 | 95.0 | 95.0 | FAIL | 15.0 | 100.0 | 100.0 | 99.1 | 15.0 | 15.0 |
| `59_stream_multi_region` | 65.1 | 0.0 | 34.8 | FAIL | 15.0 | 100.0 | 15.0 | 15.0 | 15.0 | 15.0 |
| `60_mixed_lattice_stream_page` | 56.7 | 56.7 | 24.8 | FAIL | 15.0 | 66.7 | 63.9 | 63.9 | 15.0 | 15.0 |
| `61_decorative_hline_noise` | 95.0 | 95.0 | 95.0 | FAIL | 15.0 | 100.0 | 100.0 | 96.2 | 15.0 | 15.0 |
| `62_two_close_grids` | 96.2 | 96.2 | 29.9 | FAIL | 15.0 | 100.0 | 95.1 | 95.1 | 15.0 | 15.0 |

## Per-document table cell F1 (grid gold only)

| Doc | camelot_auto | camelot_lattice | camelot_stream | img2table | pdfminer.six | pdfparser | pdfplumber | pymupdf | pypdf | pypdfium2 |
|-----|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| `06_table_lattice` | 1.000 | 1.000 | 0.000 | — | 0.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `07_table_stream` | 0.000 | 0.000 | 0.000 | — | 0.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| `08_table_partial_border` | 0.000 | 0.000 | 1.000 | — | 0.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| `09_table_complex` | 1.000 | 1.000 | 0.000 | — | 0.000 | 1.000 | 1.000 | 0.971 | 0.000 | 0.000 |
| `10_mixed_document` | 1.000 | 1.000 | 1.000 | — | 0.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `21_table_overflow_cells` | 0.673 | 0.673 | 0.000 | — | 0.000 | 0.673 | 0.673 | 0.673 | 0.000 | 0.000 |
| `22_table_merged_headers` | 0.974 | 0.974 | 0.000 | — | 0.000 | 0.974 | 0.974 | 0.868 | 0.000 | 0.000 |
| `23_side_by_side_tables` | 1.000 | 1.000 | 0.389 | — | 0.000 | 0.944 | 1.000 | 0.889 | 0.000 | 0.000 |
| `24_invoice_line_items` | 0.853 | 0.853 | 0.000 | — | 0.000 | 0.867 | 0.839 | 0.839 | 0.000 | 0.000 |
| `25_dense_numeric_grid` | 1.000 | 1.000 | 0.000 | — | 0.000 | 1.000 | 1.000 | 0.997 | 0.000 | 0.000 |
| `27_table_with_footnotes` | 1.000 | 1.000 | 0.000 | — | 0.000 | 1.000 | 1.000 | 0.867 | 0.000 | 0.000 |
| `50_multi_table_stacked_page` | 1.000 | 1.000 | 1.000 | — | 0.000 | 1.000 | 1.000 | 0.946 | 0.000 | 0.000 |
| `51_multi_table_multipage` | 1.000 | 1.000 | 0.727 | — | 0.000 | 1.000 | 0.929 | 0.893 | 0.000 | 0.000 |
| `52_page_border_noise` | 0.000 | 1.000 | 1.000 | — | 0.000 | 1.000 | 1.000 | 0.950 | 0.000 | 0.000 |
| `53_column_span_header` | 1.000 | 1.000 | 0.000 | — | 0.000 | 1.000 | 1.000 | 0.868 | 0.000 | 0.000 |
| `54_row_span_categories` | 1.000 | 1.000 | 0.000 | — | 0.000 | 1.000 | 1.000 | 0.821 | 0.000 | 0.000 |
| `55_gap_broken_corners` | 1.000 | 0.000 | 1.000 | — | 0.000 | 1.000 | 1.000 | 0.900 | 0.000 | 0.000 |
| `56_stacked_uneven_tables` | 1.000 | 1.000 | 0.455 | — | 0.000 | 1.000 | 0.941 | 0.912 | 0.000 | 0.000 |
| `57_wide_statistical_grid` | 1.000 | 1.000 | 0.000 | — | 0.000 | 1.000 | 1.000 | 0.981 | 0.000 | 0.000 |
| `58_multipage_continued_table` | 1.000 | 1.000 | 1.000 | — | 0.000 | 1.000 | 1.000 | 0.974 | 0.000 | 0.000 |
| `59_stream_multi_region` | 0.462 | 0.000 | 0.000 | — | 0.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| `60_mixed_lattice_stream_page` | 0.625 | 0.625 | 0.000 | — | 0.000 | 0.625 | 0.542 | 0.542 | 0.000 | 0.000 |
| `61_decorative_hline_noise` | 1.000 | 1.000 | 1.000 | — | 0.000 | 1.000 | 1.000 | 0.889 | 0.000 | 0.000 |
| `62_two_close_grids` | 1.000 | 1.000 | 0.000 | — | 0.000 | 1.000 | 0.857 | 0.857 | 0.000 | 0.000 |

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

- **Suite:** `regression` (ICDAR never included in regression)
- **Documents scored:** 33
- **Libraries:** pdfparser, camelot_lattice, camelot_stream, camelot_auto, img2table, pdfplumber, pymupdf, pdfminer.six, pypdf, pypdfium2
- **Note:** `camelot_*` / `img2table` / `tabula` are table-primary; text scores use cell-concatenated text only (outside-table tokens may miss).
- **Tabula:** skipped when no working JRE is installed.

## Table-quality leaderboard (mean over docs with table gold)

| Rank | Library | detect F1 | shape exact | cell F1 | table score | ms |
|-----:|---------|----------:|------------:|--------:|------------:|---:|
| 1 | **pdfparser** | 0.960 | 0.979 | 0.962 | 95.126 | 30.4 |
| 2 | **pdfplumber** | 0.919 | 0.812 | 0.823 | 88.498 | 50.9 |
| 3 | **camelot_auto** | 0.917 | 0.792 | 0.816 | 83.475 | 314.7 |
| 4 | **camelot_lattice** | 0.885 | 0.771 | 0.797 | 85.477 | 22.0 |
| 5 | **pymupdf** | 0.889 | 0.812 | 0.776 | 85.544 | 57.9 |
| 6 | **camelot_stream** | 0.698 | 0.333 | 0.357 | 43.239 | 17.4 |
| 7 | **pdfminer.six** | 0.242 | 0.000 | 0.000 | 24.242 | 51.5 |
| 8 | **pypdf** | 0.242 | 0.000 | 0.000 | 24.242 | 4.5 |
| 9 | **pypdfium2** | 0.242 | 0.000 | 0.000 | 24.242 | 1.7 |
| 10 | **img2table** | — | — | — | — | — |

## Hard tier (structure stress 50–62)

| Library | n | detect F1 | shape exact | cell F1 | table score | overall |
|---------|--:|----------:|------------:|--------:|------------:|--------:|
| pdfparser | 13 | 0.974 | 0.962 | 0.971 | 96.987 | 97.439 |
| pdfplumber | 13 | 0.897 | 0.885 | 0.867 | 88.198 | 89.968 |
| camelot_auto | 13 | 0.974 | 0.846 | 0.853 | 89.369 | 86.669 |
| camelot_lattice | 13 | 0.821 | 0.808 | 0.817 | 81.603 | 77.741 |
| pymupdf | 13 | 0.897 | 0.885 | 0.810 | 85.934 | 88.044 |
| camelot_stream | 13 | 0.859 | 0.462 | 0.475 | 60.623 | 61.860 |
| pdfminer.six | 13 | 0.000 | 0.000 | 0.000 | 0.000 | 15.000 |
| pypdf | 13 | 0.000 | 0.000 | 0.000 | 0.000 | 15.000 |
| pypdfium2 | 13 | 0.000 | 0.000 | 0.000 | 0.000 | 15.000 |

## Hard suite — per-doc table detect F1

| Doc | pdfparser | camelot_lattice | camelot_stream | camelot_auto | img2table | pdfplumber | pymupdf | pdfminer.six | pypdf | pypdfium2 |
|-----|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| `50_multi_table_stacked_page` | 1.00 | 1.00 | 1.00 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| `51_multi_table_multipage` | 1.00 | 1.00 | 0.67 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| `52_page_border_noise` | 1.00 | 1.00 | 1.00 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| `53_column_span_header` | 1.00 | 1.00 | 1.00 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| `54_row_span_categories` | 1.00 | 1.00 | 1.00 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| `55_gap_broken_corners` | 1.00 | 0.00 | 1.00 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| `56_stacked_uneven_tables` | 1.00 | 1.00 | 0.67 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| `57_wide_statistical_grid` | 1.00 | 1.00 | 1.00 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| `58_multipage_continued_table` | 1.00 | 1.00 | 1.00 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| `59_stream_multi_region` | 1.00 | 0.00 | 0.67 | 1.00 | FAIL | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| `60_mixed_lattice_stream_page` | 0.67 | 0.67 | 0.67 | 0.67 | FAIL | 0.67 | 0.67 | 0.00 | 0.00 | 0.00 |
| `61_decorative_hline_noise` | 1.00 | 1.00 | 1.00 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |
| `62_two_close_grids` | 1.00 | 1.00 | 0.50 | 1.00 | FAIL | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 |

## Hard suite — per-doc table cell F1

| Doc | pdfparser | camelot_lattice | camelot_stream | camelot_auto | img2table | pdfplumber | pymupdf | pdfminer.six | pypdf | pypdfium2 |
|-----|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| `50_multi_table_stacked_page` | 1.000 | 1.000 | 1.000 | 1.000 | FAIL | 1.000 | 0.946 | 0.000 | 0.000 | 0.000 |
| `51_multi_table_multipage` | 1.000 | 1.000 | 0.727 | 1.000 | FAIL | 0.929 | 0.893 | 0.000 | 0.000 | 0.000 |
| `52_page_border_noise` | 1.000 | 1.000 | 1.000 | 0.000 | FAIL | 1.000 | 0.950 | 0.000 | 0.000 | 0.000 |
| `53_column_span_header` | 1.000 | 1.000 | 0.000 | 1.000 | FAIL | 1.000 | 0.868 | 0.000 | 0.000 | 0.000 |
| `54_row_span_categories` | 1.000 | 1.000 | 0.000 | 1.000 | FAIL | 1.000 | 0.821 | 0.000 | 0.000 | 0.000 |
| `55_gap_broken_corners` | 1.000 | 0.000 | 1.000 | 1.000 | FAIL | 1.000 | 0.900 | 0.000 | 0.000 | 0.000 |
| `56_stacked_uneven_tables` | 1.000 | 1.000 | 0.455 | 1.000 | FAIL | 0.941 | 0.912 | 0.000 | 0.000 | 0.000 |
| `57_wide_statistical_grid` | 1.000 | 1.000 | 0.000 | 1.000 | FAIL | 1.000 | 0.981 | 0.000 | 0.000 | 0.000 |
| `58_multipage_continued_table` | 1.000 | 1.000 | 1.000 | 1.000 | FAIL | 1.000 | 0.974 | 0.000 | 0.000 | 0.000 |
| `59_stream_multi_region` | 1.000 | 0.000 | 0.000 | 0.462 | FAIL | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| `60_mixed_lattice_stream_page` | 0.625 | 0.625 | 0.000 | 0.625 | FAIL | 0.542 | 0.542 | 0.000 | 0.000 | 0.000 |
| `61_decorative_hline_noise` | 1.000 | 1.000 | 1.000 | 1.000 | FAIL | 1.000 | 0.889 | 0.000 | 0.000 | 0.000 |
| `62_two_close_grids` | 1.000 | 1.000 | 0.000 | 1.000 | FAIL | 0.857 | 0.857 | 0.000 | 0.000 | 0.000 |

## How to re-run

```bash
cargo build --release -p pdfparser-cli
source .venv/bin/activate
python benchmark/scripts/run_accuracy_benchmark.py --suite regression
python benchmark/scripts/run_accuracy_benchmark.py --suite regression_hard
```

Competitive ICDAR (external, not this scoreboard): see `docs/camelot-comparison-replication.md`.
