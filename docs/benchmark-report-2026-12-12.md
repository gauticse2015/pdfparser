# Benchmark report: pdfparser vs peers

**Run:** 2026-12-12 · `main` at `a933667` (engine sources unchanged since `964d722`, the `g4_baseline` freeze) · first run 2026-12-11, re-run with identical results · scorer version 2 · macOS arm64. Report only; gate status lives in [STATUS.md](STATUS.md).

**Peers (11 libraries):** Camelot 2.2.0 (lattice, stream, auto, hybrid), pdfplumber, PyMuPDF, tabula-py 2.11.0 (OpenJDK 27), img2table 2.0.0 (Python 3.12 bridge), pdfminer.six, pypdf, pypdfium2.

## Summary

| Benchmark | Gold | Docs | pdfparser rank (cell F1, or detection F1 for ICDAR) | Leader |
|---|---|--:|---|---|
| Synthetic regression | generated | 33 | #1 of 11 (0.962) | pdfparser 0.962 |
| Synthetic basic + stress | generated | 20 | #1 of 11 (0.951) | pdfparser 0.951 |
| Synthetic hard (50–62) | generated | 13 | #1 of 11 (0.971) | pdfparser 0.971 |
| Synthetic compete-hard | generated | 81 | #1 of 11 (0.749) | pdfparser 0.749 |
| Whole corpus | generated + real | 225 | #1 of 11 (0.866) | pdfparser 0.866 |
| Real-track peer board | human-reviewed | 18 | #2 of 10 (0.651); #1 on independent docs | camelot_hybrid_vector 0.683 |
| ICDAR-2013 (external) | ICDAR | 67 | #3 of 10 on detection F1 (0.836); TEDS 0.420 | tabula_stream F1 0.923 |

## 1. Real-track peer board (primary)

18 real PDFs with human-reviewed gold, scored on gold pages only, stitching off. Several goldens were drafted with Camelot or pdfplumber before a person reviewed them, so those tools' scores on those docs aren't independent (MET-21). The independent column leaves those docs out.

| Rank | Library | Mean cell F1 | Cell F1, independent docs | Docs not independent | Detection F1 | Shape exact | Wins (best cell) |
|--:|---|--:|--:|--:|--:|--:|--:|
| 1 | camelot_hybrid_vector | 0.683 | 0.504 | 15 | 0.859 | 0.656 | 0 |
| 2 | **pdfparser (Auto)** | 0.651 | 0.651 | 0 | 0.861 | 0.689 | 4 |
| 3 | pymupdf | 0.558 | 0.558 | 0 | 0.878 | 0.489 | 1 |
| 4 | camelot_lattice | 0.553 | 0.251 | 15 | 0.787 | 0.489 | 5 |
| 5 | pdfplumber | 0.537 | 0.312 | 10 | 0.760 | 0.522 | 2 |
| 6 | camelot_auto | 0.508 | 0.251 | 15 | 0.843 | 0.467 | 0 |
| 7 | img2table | 0.492 | 0.492 | 0 | 0.806 | 0.489 | 0 |
| 8 | tabula_lattice | 0.432 | 0.432 | 0 | 0.760 | 0.422 | 0 |
| 9 | tabula_stream | 0.237 | 0.237 | 0 | 0.898 | 0.156 | 0 |
| 10 | camelot_stream | 0.221 | 0.004 | 15 | 0.796 | 0.133 | 3 |

`pdfparser_engine_v2` scores the same as Auto (Auto runs Engine V2) and is left out.

## 2. ICDAR-2013 (external, report only)

67 PDFs and their `*-str.xml` gold from a Camelot checkout kept outside this repo. Scored with this repo's recall-aware scorer (MET-17): TEDS, row and col count every gold table, a missed table scoring 0; `*_matched` columns are over matched tables only. TEDS is the difflib proxy, not tree-edit TEDS (MET-12 deferred). Never a gate or tuning target.

| Rank | Library | Detection F1 | TEDS | Row | Col | TEDS, matched | Tables matched (of 158) | Time (s) |
|--:|---|--:|--:|--:|--:|--:|--:|--:|
| 1 | tabula_stream | 0.923 | 0.576 | 0.342 | 0.437 | 0.607 | 150 | 224.8 |
| 2 | camelot_auto | 0.864 | 0.741 | 0.532 | 0.747 | 0.786 | 149 | 91.4 |
| 3 | **pdfparser** | 0.836 | 0.420 | 0.456 | 0.468 | 0.464 | 143 | 33.5 |
| 4 | pymupdf | 0.776 | 0.465 | 0.399 | 0.443 | 0.674 | 109 | 12.8 |
| 5 | camelot_lattice_vector | 0.766 | 0.511 | 0.487 | 0.525 | 0.784 | 103 | 6.9 |
| 6 | img2table | 0.763 | 0.502 | 0.487 | 0.487 | 0.810 | 98 | 43.8 |
| 7 | camelot_hybrid_vector | 0.726 | 0.722 | 0.443 | 0.684 | 0.755 | 151 | 9.1 |
| 8 | pdfplumber | 0.662 | 0.432 | 0.380 | 0.354 | 0.650 | 105 | 11.3 |
| 9 | camelot_stream | 0.585 | 0.449 | 0.051 | 0.468 | 0.470 | 151 | 7.0 |
| 10 | tabula_lattice | 0.434 | 0.348 | 0.323 | 0.247 | 0.474 | 116 | 68.5 |

By TEDS, pdfparser ranks #9 of 10; Camelot auto leads (0.741).

## 3. Owned synthetic suites

Fixtures this project generated and designed its engine against, so they favour pdfparser; read them as regression checks, not market rankings. "Not run" means the library skipped a heavy no-table scan or isn't applicable, and isn't scored; a crash scores 0 (MET-16).

### Main regression (basic + stress + hard) (33 docs)

| Rank | Library | Cell F1 | Detection F1 | Shape exact | Overall | Text F1 | Not run | Failed |
|--:|---|--:|--:|--:|--:|--:|--:|--:|
| 1 | **pdfparser** | 0.962 | 0.960 | 0.979 | 95.4 | 0.970 | 0 | 1 |
| 2 | tabula | 0.836 | 0.938 | 0.833 | 65.0 | 0.489 | 1 | 0 |
| 3 | pdfplumber | 0.823 | 0.919 | 0.812 | 88.3 | 0.992 | 0 | 0 |
| 4 | camelot_auto | 0.816 | 0.917 | 0.792 | 68.6 | 0.603 | 1 | 0 |
| 5 | camelot_lattice | 0.797 | 0.885 | 0.771 | 60.3 | 0.470 | 1 | 0 |
| 6 | pymupdf | 0.776 | 0.889 | 0.812 | 87.9 | 0.992 | 0 | 0 |
| 7 | img2table | 0.750 | 0.823 | 0.771 | 57.4 | 0.444 | 1 | 1 |
| 8 | camelot_stream | 0.357 | 0.698 | 0.333 | 63.4 | 0.788 | 1 | 0 |
| 9 | pdfminer.six | 0.000 | 0.242 | 0.000 | 36.0 | 0.985 | 0 | 0 |
| 10 | pypdf | 0.000 | 0.242 | 0.000 | 39.4 | 1.000 | 0 | 0 |
| 11 | pypdfium2 | 0.000 | 0.242 | 0.000 | 36.1 | 0.992 | 0 | 0 |

### Basic + stress (20 docs)

| Rank | Library | Cell F1 | Detection F1 | Shape exact | Overall | Text F1 | Not run | Failed |
|--:|---|--:|--:|--:|--:|--:|--:|--:|
| 1 | **pdfparser** | 0.951 | 0.950 | 1.000 | 94.1 | 0.950 | 0 | 1 |
| 2 | tabula | 0.858 | 0.930 | 0.818 | 53.3 | 0.453 | 1 | 0 |
| 3 | camelot_lattice | 0.773 | 0.930 | 0.727 | 48.4 | 0.409 | 1 | 0 |
| 4 | camelot_auto | 0.773 | 0.877 | 0.727 | 56.3 | 0.527 | 1 | 0 |
| 5 | pdfplumber | 0.771 | 0.933 | 0.727 | 87.2 | 0.988 | 0 | 0 |
| 6 | pymupdf | 0.737 | 0.883 | 0.727 | 87.8 | 0.988 | 0 | 0 |
| 7 | img2table | 0.694 | 0.825 | 0.727 | 43.9 | 0.365 | 1 | 1 |
| 8 | camelot_stream | 0.217 | 0.588 | 0.182 | 64.5 | 0.856 | 1 | 0 |
| 9 | pdfminer.six | 0.000 | 0.400 | 0.000 | 49.6 | 0.975 | 0 | 0 |
| 10 | pypdf | 0.000 | 0.400 | 0.000 | 55.2 | 1.000 | 0 | 0 |
| 11 | pypdfium2 | 0.000 | 0.400 | 0.000 | 49.8 | 0.988 | 0 | 0 |

### Hard (50–62) (13 docs)

| Rank | Library | Cell F1 | Detection F1 | Shape exact | Overall | Text F1 | Not run | Failed |
|--:|---|--:|--:|--:|--:|--:|--:|--:|
| 1 | **pdfparser** | 0.971 | 0.974 | 0.962 | 97.4 | 1.000 | 0 | 0 |
| 2 | pdfplumber | 0.867 | 0.897 | 0.885 | 90.0 | 1.000 | 0 | 0 |
| 3 | camelot_auto | 0.853 | 0.974 | 0.846 | 86.7 | 0.714 | 0 | 0 |
| 4 | tabula | 0.818 | 0.949 | 0.846 | 82.1 | 0.542 | 0 | 0 |
| 5 | camelot_lattice | 0.817 | 0.821 | 0.808 | 77.7 | 0.559 | 0 | 0 |
| 6 | pymupdf | 0.810 | 0.897 | 0.885 | 88.0 | 1.000 | 0 | 0 |
| 7 | img2table | 0.797 | 0.821 | 0.808 | 77.1 | 0.559 | 0 | 0 |
| 8 | camelot_stream | 0.475 | 0.859 | 0.462 | 61.9 | 0.689 | 0 | 0 |
| 9 | pdfminer.six | 0.000 | 0.000 | 0.000 | 15.0 | 1.000 | 0 | 0 |
| 10 | pypdf | 0.000 | 0.000 | 0.000 | 15.0 | 1.000 | 0 | 0 |
| 11 | pypdfium2 | 0.000 | 0.000 | 0.000 | 15.0 | 1.000 | 0 | 0 |

### Compete-hard (81 docs)

| Rank | Library | Cell F1 | Detection F1 | Shape exact | Overall | Text F1 | Not run | Failed |
|--:|---|--:|--:|--:|--:|--:|--:|--:|
| 1 | **pdfparser** | 0.749 | 0.950 | 0.709 | 81.5 | 0.920 | 0 | 0 |
| 2 | camelot_stream | 0.586 | 0.913 | 0.549 | 68.3 | 0.525 | 0 | 0 |
| 3 | camelot_auto | 0.284 | 0.795 | 0.284 | 46.4 | 0.481 | 0 | 0 |
| 4 | img2table | 0.268 | 0.611 | 0.272 | 38.5 | 0.303 | 0 | 0 |
| 5 | camelot_lattice | 0.264 | 0.735 | 0.247 | 42.0 | 0.340 | 0 | 0 |
| 6 | pdfplumber | 0.258 | 0.735 | 0.247 | 44.7 | 0.920 | 0 | 0 |
| 7 | pymupdf | 0.256 | 0.735 | 0.247 | 44.6 | 0.920 | 0 | 0 |
| 8 | tabula | 0.190 | 0.798 | 0.185 | 39.8 | 0.340 | 0 | 0 |
| 9 | pdfminer.six | 0.000 | 0.000 | 0.000 | 4.6 | 0.920 | 0 | 0 |
| 10 | pypdf | 0.000 | 0.000 | 0.000 | 4.6 | 0.920 | 0 | 0 |
| 11 | pypdfium2 | 0.000 | 0.000 | 0.000 | 4.6 | 0.920 | 0 | 0 |

### Whole corpus (synthetic and real, document-level scoring) (225 docs)

Real documents here use the older weak-gold scoring (whole-document, no page scope), so section 1 is the better real-document measure.

| Rank | Library | Cell F1 | Detection F1 | Shape exact | Overall | Text F1 | Not run | Failed |
|--:|---|--:|--:|--:|--:|--:|--:|--:|
| 1 | **pdfparser** | 0.866 | 0.943 | 0.848 | 90.1 | 0.945 | 0 | 1 |
| 2 | camelot_stream | 0.594 | 0.861 | 0.558 | 70.4 | 0.635 | 6 | 0 |
| 3 | camelot_lattice | 0.509 | 0.771 | 0.465 | 56.3 | 0.437 | 6 | 0 |
| 4 | pdfplumber | 0.505 | 0.769 | 0.471 | 64.3 | 0.949 | 0 | 0 |
| 5 | img2table | 0.501 | 0.694 | 0.481 | 53.5 | 0.403 | 6 | 1 |
| 6 | camelot_auto | 0.499 | 0.864 | 0.463 | 61.4 | 0.577 | 6 | 0 |
| 7 | tabula | 0.486 | 0.854 | 0.457 | 58.1 | 0.430 | 6 | 0 |
| 8 | pymupdf | 0.481 | 0.774 | 0.471 | 64.1 | 0.949 | 0 | 0 |
| 9 | pdfminer.six | 0.000 | 0.066 | 0.000 | 15.5 | 0.947 | 0 | 0 |
| 10 | pypdf | 0.000 | 0.066 | 0.000 | 16.0 | 0.950 | 0 | 0 |
| 11 | pypdfium2 | 0.000 | 0.066 | 0.000 | 15.5 | 0.949 | 0 | 0 |

## Notes and caveats

- **Text-only libraries** (pdfminer.six, pypdf, pypdfium2) don't extract tables, so their cell F1 is 0 by design.
- **Failures:** pdfparser fails `12_encrypted_password` (password decryption isn't supported yet); img2table fails the same file (pypdfium2 can't open it). Both score 0.
- **Speed:** the suites ran in parallel, so the ms columns are inflated and only roughly comparable.
- **Fixed during this run:** the tabula adapter dropped each table's first row (pandas header) and wrote empty cells as `nan`, scoring tabula near 0. With the fix, tabula's main-suite cell F1 is 0.836.
- **img2table:** its current releases don't install on Python 3.15, so it runs through a Python 3.12 helper (`IMG2TABLE_PYTHON`).
