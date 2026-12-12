# PDF Parser Accuracy Scoreboard

**Suite:** `regression_hard` · **Docs:** 13 · **ICDAR excluded** (competitive-only)

## Executive summary — table quality

Primary ranking for table-engine work (mean over docs that produce table metrics):

| Rank | Library | cell F1 | detect F1 | shape exact | overall | ms |
|-----:|---------|--------:|----------:|------------:|--------:|---:|
| 1 | **pdfparser** ← **ours** | 0.971 | 0.974 | 0.962 | 97.439 | 31.1 |
| 2 | **pdfplumber** | 0.867 | 0.897 | 0.885 | 89.968 | 15.0 |
| 3 | **camelot_auto** | 0.853 | 0.974 | 0.846 | 86.669 | 540.1 |
| 4 | **tabula** | 0.818 | 0.949 | 0.846 | 82.127 | 513.6 |
| 5 | **camelot_lattice** | 0.817 | 0.821 | 0.808 | 77.741 | 59.1 |
| 6 | **pymupdf** | 0.810 | 0.897 | 0.885 | 88.044 | 21.7 |
| 7 | **img2table** | 0.797 | 0.821 | 0.808 | 77.064 | 497.8 |
| 8 | **camelot_stream** | 0.475 | 0.859 | 0.462 | 61.860 | 16.5 |
| 9 | **pdfminer.six** | 0.000 | 0.000 | 0.000 | 15.000 | 25.9 |
| 10 | **pypdf** | 0.000 | 0.000 | 0.000 | 15.000 | 4.5 |
| 11 | **pypdfium2** | 0.000 | 0.000 | 0.000 | 15.000 | 1.4 |

### Hard tier only (structure stress)

| Rank | Library | cell F1 | detect F1 | shape exact | overall |
|-----:|---------|--------:|----------:|------------:|--------:|
| 1 | **pdfparser** ← **ours** | 0.971 | 0.974 | 0.962 | 97.439 |
| 2 | **pdfplumber** | 0.867 | 0.897 | 0.885 | 89.968 |
| 3 | **camelot_auto** | 0.853 | 0.974 | 0.846 | 86.669 |
| 4 | **tabula** | 0.818 | 0.949 | 0.846 | 82.127 |
| 5 | **camelot_lattice** | 0.817 | 0.821 | 0.808 | 77.741 |
| 6 | **pymupdf** | 0.810 | 0.897 | 0.885 | 88.044 |
| 7 | **img2table** | 0.797 | 0.821 | 0.808 | 77.064 |
| 8 | **camelot_stream** | 0.475 | 0.859 | 0.462 | 61.860 |
| 9 | **pdfminer.six** | 0.000 | 0.000 | 0.000 | 15.000 |
| 10 | **pypdf** | 0.000 | 0.000 | 0.000 | 15.000 |
| 11 | **pypdfium2** | 0.000 | 0.000 | 0.000 | 15.000 |

### Overall product score (text+tables+objects)

| Rank | Library | overall | text F1 | table cell F1 | ms |
|-----:|---------|--------:|--------:|--------------:|---:|
| 1 | **pdfparser** ← **ours** | 97.439 | 1.000 | 0.971 | 31.1 |
| 2 | **pdfplumber** | 89.968 | 1.000 | 0.867 | 15.0 |
| 3 | **pymupdf** | 88.044 | 1.000 | 0.810 | 21.7 |
| 4 | **camelot_auto** | 86.669 | 0.714 | 0.853 | 540.1 |
| 5 | **tabula** | 82.127 | 0.542 | 0.818 | 513.6 |
| 6 | **camelot_lattice** | 77.741 | 0.559 | 0.817 | 59.1 |
| 7 | **img2table** | 77.064 | 0.559 | 0.797 | 497.8 |
| 8 | **camelot_stream** | 61.860 | 0.689 | 0.475 | 16.5 |
| 9 | **pdfminer.six** | 15.000 | 1.000 | 0.000 | 25.9 |
| 10 | **pypdf** | 15.000 | 1.000 | 0.000 | 4.5 |
| 11 | **pypdfium2** | 15.000 | 1.000 | 0.000 | 1.4 |

> Table-primary tools (`camelot_*`, `img2table`) get lower **overall** when outside-table tokens are missing — judge them on **cell F1 / detect F1**.

---

**Generated:** auto · **Docs scored:** 13 · **Libraries:** camelot_auto, camelot_lattice, camelot_stream, img2table, pdfminer.six, pdfparser, pdfplumber, pymupdf, pypdf, pypdfium2, tabula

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
| pdfparser | 97.439 | 100.000 | 1.000 | — | 96.987 | 0.974 | 0.971 | 100.000 | 31.1 |
| pdfplumber | 89.968 | 100.000 | 1.000 | — | 88.198 | 0.897 | 0.867 | 100.000 | 15.0 |
| pymupdf | 88.044 | 100.000 | 1.000 | — | 85.934 | 0.897 | 0.810 | 100.000 | 21.7 |
| camelot_auto | 86.669 | 71.374 | 0.714 | — | 89.369 | 0.974 | 0.853 | — | 540.1 |
| tabula | 82.127 | 54.176 | 0.542 | — | 87.059 | 0.949 | 0.818 | — | 513.6 |
| camelot_lattice | 77.741 | 55.861 | 0.559 | — | 81.603 | 0.821 | 0.817 | — | 59.1 |
| img2table | 77.064 | 55.861 | 0.559 | — | 80.805 | 0.821 | 0.797 | — | 497.8 |
| camelot_stream | 61.860 | 68.865 | 0.689 | — | 60.623 | 0.859 | 0.475 | — | 16.5 |
| pdfminer.six | 15.000 | 100.000 | 1.000 | — | 0.000 | 0.000 | 0.000 | 100.000 | 25.9 |
| pypdf | 15.000 | 100.000 | 1.000 | — | 0.000 | 0.000 | 0.000 | 100.000 | 4.5 |
| pypdfium2 | 15.000 | 100.000 | 1.000 | — | 0.000 | 0.000 | 0.000 | — | 1.4 |

## Grid-gold subset (synthetic tables with full cell grids)
Best apples-to-apples table quality comparison.

| Library | n | detect F1 | shape exact | cell F1 | table score |
|---------|--:|----------:|------------:|--------:|------------:|
| pdfparser | 13 | 0.974 | 0.962 | 0.971 | 96.987 |
| pdfplumber | 13 | 0.897 | 0.885 | 0.867 | 88.198 |
| pymupdf | 13 | 0.897 | 0.885 | 0.810 | 85.934 |
| camelot_auto | 13 | 0.974 | 0.846 | 0.853 | 89.369 |
| tabula | 13 | 0.949 | 0.846 | 0.818 | 87.059 |
| camelot_lattice | 13 | 0.821 | 0.808 | 0.817 | 81.603 |
| img2table | 13 | 0.821 | 0.808 | 0.797 | 80.805 |
| camelot_stream | 13 | 0.859 | 0.462 | 0.475 | 60.623 |
| pdfminer.six | 13 | 0.000 | 0.000 | 0.000 | 0.000 |
| pypdf | 13 | 0.000 | 0.000 | 0.000 | 0.000 |
| pypdfium2 | 13 | 0.000 | 0.000 | 0.000 | 0.000 |

## By tier

### basic

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|

### stress

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|

### hard

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|
| pdfparser | 13 | 97.439 | 100.000 | 96.987 | 0.974 | 0.971 | 0.962 | 100.000 |
| pdfplumber | 13 | 89.968 | 100.000 | 88.198 | 0.897 | 0.867 | 0.885 | 100.000 |
| pymupdf | 13 | 88.044 | 100.000 | 85.934 | 0.897 | 0.810 | 0.885 | 100.000 |
| camelot_auto | 13 | 86.669 | 71.374 | 89.369 | 0.974 | 0.853 | 0.846 | — |
| tabula | 13 | 82.127 | 54.176 | 87.059 | 0.949 | 0.818 | 0.846 | — |
| camelot_lattice | 13 | 77.741 | 55.861 | 81.603 | 0.821 | 0.817 | 0.808 | — |
| img2table | 13 | 77.064 | 55.861 | 80.805 | 0.821 | 0.797 | 0.808 | — |
| camelot_stream | 13 | 61.860 | 68.865 | 60.623 | 0.859 | 0.475 | 0.462 | — |
| pdfminer.six | 13 | 15.000 | 100.000 | 0.000 | 0.000 | 0.000 | 0.000 | 100.000 |
| pypdf | 13 | 15.000 | 100.000 | 0.000 | 0.000 | 0.000 | 0.000 | 100.000 |
| pypdfium2 | 13 | 15.000 | 100.000 | 0.000 | 0.000 | 0.000 | 0.000 | — |

### real

| Library | n | overall | text | table | detect F1 | cell F1 | shape exact | objects |
|---------|--:|--------:|-----:|------:|----------:|--------:|------------:|--------:|

## Per-document matrix (overall score)

| Doc | camelot_auto | camelot_lattice | camelot_stream | img2table | pdfminer.six | pdfparser | pdfplumber | pymupdf | pypdf | pypdfium2 | tabula |
|-----|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| `50_multi_table_stacked_page` | 96.2 | 96.2 | 96.2 | 96.2 | 15.0 | 100.0 | 100.0 | 98.1 | 15.0 | 15.0 | 96.2 |
| `51_multi_table_multipage` | 93.6 | 93.6 | 59.5 | 93.6 | 15.0 | 100.0 | 97.6 | 96.4 | 15.0 | 15.0 | 85.6 |
| `52_page_border_noise` | 44.8 | 90.0 | 90.0 | 90.0 | 15.0 | 100.0 | 100.0 | 98.3 | 15.0 | 15.0 | 35.9 |
| `53_column_span_header` | 97.5 | 97.5 | 42.2 | 95.8 | 15.0 | 100.0 | 100.0 | 95.5 | 15.0 | 15.0 | 95.7 |
| `54_row_span_categories` | 97.5 | 97.5 | 44.8 | 95.2 | 15.0 | 100.0 | 100.0 | 93.9 | 15.0 | 15.0 | 93.9 |
| `55_gap_broken_corners` | 96.2 | 0.0 | 96.2 | 0.0 | 15.0 | 100.0 | 100.0 | 96.6 | 15.0 | 15.0 | 96.2 |
| `56_stacked_uneven_tables` | 95.0 | 95.0 | 50.9 | 94.0 | 15.0 | 100.0 | 98.0 | 97.0 | 15.0 | 15.0 | 82.0 |
| `57_wide_statistical_grid` | 97.9 | 97.9 | 44.8 | 97.9 | 15.0 | 100.0 | 100.0 | 99.3 | 15.0 | 15.0 | 97.9 |
| `58_multipage_continued_table` | 95.0 | 95.0 | 95.0 | 95.0 | 15.0 | 100.0 | 100.0 | 99.1 | 15.0 | 15.0 | 95.0 |
| `59_stream_multi_region` | 65.1 | 0.0 | 34.8 | 0.0 | 15.0 | 100.0 | 15.0 | 15.0 | 15.0 | 15.0 | 65.1 |
| `60_mixed_lattice_stream_page` | 56.7 | 56.7 | 24.8 | 55.3 | 15.0 | 66.7 | 63.9 | 63.9 | 15.0 | 15.0 | 48.9 |
| `61_decorative_hline_noise` | 95.0 | 95.0 | 95.0 | 95.0 | 15.0 | 100.0 | 100.0 | 96.2 | 15.0 | 15.0 | 95.0 |
| `62_two_close_grids` | 96.2 | 96.2 | 29.9 | 93.8 | 15.0 | 100.0 | 95.1 | 95.1 | 15.0 | 15.0 | 80.1 |

## Per-document table cell F1 (grid gold only)

| Doc | camelot_auto | camelot_lattice | camelot_stream | img2table | pdfminer.six | pdfparser | pdfplumber | pymupdf | pypdf | pypdfium2 | tabula |
|-----|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| `50_multi_table_stacked_page` | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.946 | 0.000 | 0.000 | 1.000 |
| `51_multi_table_multipage` | 1.000 | 1.000 | 0.727 | 1.000 | 0.000 | 1.000 | 0.929 | 0.893 | 0.000 | 0.000 | 0.893 |
| `52_page_border_noise` | 0.000 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.950 | 0.000 | 0.000 | 0.032 |
| `53_column_span_header` | 1.000 | 1.000 | 0.000 | 0.950 | 0.000 | 1.000 | 1.000 | 0.868 | 0.000 | 0.000 | 0.947 |
| `54_row_span_categories` | 1.000 | 1.000 | 0.000 | 0.933 | 0.000 | 1.000 | 1.000 | 0.821 | 0.000 | 0.000 | 0.893 |
| `55_gap_broken_corners` | 1.000 | 0.000 | 1.000 | 0.000 | 0.000 | 1.000 | 1.000 | 0.900 | 0.000 | 0.000 | 1.000 |
| `56_stacked_uneven_tables` | 1.000 | 1.000 | 0.455 | 0.971 | 0.000 | 1.000 | 0.941 | 0.912 | 0.000 | 0.000 | 0.912 |
| `57_wide_statistical_grid` | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.981 | 0.000 | 0.000 | 1.000 |
| `58_multipage_continued_table` | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.974 | 0.000 | 0.000 | 1.000 |
| `59_stream_multi_region` | 0.462 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.552 |
| `60_mixed_lattice_stream_page` | 0.625 | 0.625 | 0.000 | 0.583 | 0.000 | 0.625 | 0.542 | 0.542 | 0.000 | 0.000 | 0.542 |
| `61_decorative_hline_noise` | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.889 | 0.000 | 0.000 | 1.000 |
| `62_two_close_grids` | 1.000 | 1.000 | 0.000 | 0.929 | 0.000 | 1.000 | 0.857 | 0.857 | 0.000 | 0.000 | 0.857 |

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

- **Suite:** `regression_hard` (ICDAR never included in regression)
- **Documents scored:** 13
- **Libraries:** pdfparser, camelot_lattice, camelot_stream, camelot_auto, img2table, pdfplumber, pymupdf, pdfminer.six, pypdf, pypdfium2, tabula
- **Note:** `camelot_*` / `img2table` / `tabula` are table-primary; text scores use cell-concatenated text only (outside-table tokens may miss).
- **Tabula:** skipped when no working JRE is installed.

## Table-quality leaderboard (mean over docs with table gold)

| Rank | Library | detect F1 | shape exact | cell F1 | table score | ms |
|-----:|---------|----------:|------------:|--------:|------------:|---:|
| 1 | **pdfparser** | 0.974 | 0.962 | 0.971 | 96.987 | 31.1 |
| 2 | **pdfplumber** | 0.897 | 0.885 | 0.867 | 88.198 | 15.0 |
| 3 | **camelot_auto** | 0.974 | 0.846 | 0.853 | 89.369 | 540.1 |
| 4 | **tabula** | 0.949 | 0.846 | 0.818 | 87.059 | 513.6 |
| 5 | **camelot_lattice** | 0.821 | 0.808 | 0.817 | 81.603 | 59.1 |
| 6 | **pymupdf** | 0.897 | 0.885 | 0.810 | 85.934 | 21.7 |
| 7 | **img2table** | 0.821 | 0.808 | 0.797 | 80.805 | 497.8 |
| 8 | **camelot_stream** | 0.859 | 0.462 | 0.475 | 60.623 | 16.5 |
| 9 | **pdfminer.six** | 0.000 | 0.000 | 0.000 | 0.000 | 25.9 |
| 10 | **pypdf** | 0.000 | 0.000 | 0.000 | 0.000 | 4.5 |
| 11 | **pypdfium2** | 0.000 | 0.000 | 0.000 | 0.000 | 1.4 |

## Hard tier (structure stress 50–62)

| Library | n | detect F1 | shape exact | cell F1 | table score | overall |
|---------|--:|----------:|------------:|--------:|------------:|--------:|
| pdfparser | 13 | 0.974 | 0.962 | 0.971 | 96.987 | 97.439 |
| pdfplumber | 13 | 0.897 | 0.885 | 0.867 | 88.198 | 89.968 |
| camelot_auto | 13 | 0.974 | 0.846 | 0.853 | 89.369 | 86.669 |
| tabula | 13 | 0.949 | 0.846 | 0.818 | 87.059 | 82.127 |
| camelot_lattice | 13 | 0.821 | 0.808 | 0.817 | 81.603 | 77.741 |
| pymupdf | 13 | 0.897 | 0.885 | 0.810 | 85.934 | 88.044 |
| img2table | 13 | 0.821 | 0.808 | 0.797 | 80.805 | 77.064 |
| camelot_stream | 13 | 0.859 | 0.462 | 0.475 | 60.623 | 61.860 |
| pdfminer.six | 13 | 0.000 | 0.000 | 0.000 | 0.000 | 15.000 |
| pypdf | 13 | 0.000 | 0.000 | 0.000 | 0.000 | 15.000 |
| pypdfium2 | 13 | 0.000 | 0.000 | 0.000 | 0.000 | 15.000 |

## Hard suite — per-doc table detect F1

| Doc | pdfparser | camelot_lattice | camelot_stream | camelot_auto | img2table | pdfplumber | pymupdf | pdfminer.six | pypdf | pypdfium2 | tabula |
|-----|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| `50_multi_table_stacked_page` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| `51_multi_table_multipage` | 1.00 | 1.00 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| `52_page_border_noise` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.67 |
| `53_column_span_header` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| `54_row_span_categories` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| `55_gap_broken_corners` | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| `56_stacked_uneven_tables` | 1.00 | 1.00 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| `57_wide_statistical_grid` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| `58_multipage_continued_table` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| `59_stream_multi_region` | 1.00 | 0.00 | 0.67 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| `60_mixed_lattice_stream_page` | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 | 0.67 | 0.00 | 0.00 | 0.00 | 0.67 |
| `61_decorative_hline_noise` | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| `62_two_close_grids` | 1.00 | 1.00 | 0.50 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |

## Hard suite — per-doc table cell F1

| Doc | pdfparser | camelot_lattice | camelot_stream | camelot_auto | img2table | pdfplumber | pymupdf | pdfminer.six | pypdf | pypdfium2 | tabula |
|-----|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|-----:|
| `50_multi_table_stacked_page` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.946 | 0.000 | 0.000 | 0.000 | 1.000 |
| `51_multi_table_multipage` | 1.000 | 1.000 | 0.727 | 1.000 | 1.000 | 0.929 | 0.893 | 0.000 | 0.000 | 0.000 | 0.893 |
| `52_page_border_noise` | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.950 | 0.000 | 0.000 | 0.000 | 0.032 |
| `53_column_span_header` | 1.000 | 1.000 | 0.000 | 1.000 | 0.950 | 1.000 | 0.868 | 0.000 | 0.000 | 0.000 | 0.947 |
| `54_row_span_categories` | 1.000 | 1.000 | 0.000 | 1.000 | 0.933 | 1.000 | 0.821 | 0.000 | 0.000 | 0.000 | 0.893 |
| `55_gap_broken_corners` | 1.000 | 0.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.900 | 0.000 | 0.000 | 0.000 | 1.000 |
| `56_stacked_uneven_tables` | 1.000 | 1.000 | 0.455 | 1.000 | 0.971 | 0.941 | 0.912 | 0.000 | 0.000 | 0.000 | 0.912 |
| `57_wide_statistical_grid` | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 0.981 | 0.000 | 0.000 | 0.000 | 1.000 |
| `58_multipage_continued_table` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.974 | 0.000 | 0.000 | 0.000 | 1.000 |
| `59_stream_multi_region` | 1.000 | 0.000 | 0.000 | 0.462 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.552 |
| `60_mixed_lattice_stream_page` | 0.625 | 0.625 | 0.000 | 0.625 | 0.583 | 0.542 | 0.542 | 0.000 | 0.000 | 0.000 | 0.542 |
| `61_decorative_hline_noise` | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.889 | 0.000 | 0.000 | 0.000 | 1.000 |
| `62_two_close_grids` | 1.000 | 1.000 | 0.000 | 1.000 | 0.929 | 0.857 | 0.857 | 0.000 | 0.000 | 0.000 | 0.857 |

## How to re-run

```bash
cargo build --release -p pdfparser-cli
source .venv/bin/activate
python benchmark/scripts/run_accuracy_benchmark.py --suite regression
python benchmark/scripts/run_accuracy_benchmark.py --suite regression_hard
```

Competitive ICDAR (external, not this scoreboard): see `docs/camelot-comparison-replication.md`.
