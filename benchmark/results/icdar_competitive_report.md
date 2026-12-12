# ICDAR-2013 Competitive Analysis (external)

**Policy:** ICDAR is **not** part of the regression corpus. This report is for competitive measurement only.

**Docs:** 67 · **Gold:** ICDAR `*-str.xml` · **Metrics:** Camelot `bench/_metrics.score` (F1, TEDS proxy, row/col)

## Leaderboard

| Rank | Tool | F1 | TEDS | row | col | time (s) |
|-----:|------|---:|-----:|----:|----:|---------:|
| 1 | **tabula_stream** | 0.923 | 0.576 | 0.342 | 0.437 | 205.89 |
| 2 | **camelot_auto** | 0.864 | 0.741 | 0.532 | 0.747 | 81.41 |
| 3 | **pdfparser** ← **ours** | 0.836 | 0.420 | 0.456 | 0.468 | 38.36 |
| 4 | **pymupdf** | 0.776 | 0.465 | 0.399 | 0.443 | 10.13 |
| 5 | **camelot_lattice_vector** | 0.766 | 0.511 | 0.487 | 0.525 | 7.59 |
| 6 | **img2table** | 0.763 | 0.502 | 0.487 | 0.487 | 42.96 |
| 7 | **camelot_hybrid_vector** | 0.726 | 0.722 | 0.443 | 0.684 | 6.74 |
| 8 | **pdfplumber** | 0.662 | 0.432 | 0.380 | 0.354 | 8.53 |
| 9 | **camelot_stream** | 0.585 | 0.449 | 0.051 | 0.468 | 6.74 |
| 10 | **tabula_lattice** | 0.434 | 0.348 | 0.323 | 0.247 | 63.37 |

## pdfparser vs Camelot (headline)

| Metric | pdfparser | camelot lattice/vector | camelot auto | Δ vs lattice |
|--------|----------:|-----------------------:|-------------:|-------------:|
| f1 | 0.836 | 0.766 | 0.864 | +0.070 |
| teds | 0.420 | 0.511 | 0.741 | -0.091 |
| row | 0.456 | 0.487 | 0.532 | -0.032 |
| col | 0.468 | 0.525 | 0.747 | -0.057 |

## Improvement vs previous ICDAR run

| Metric | Previous | Now | Δ |
|--------|---------:|----:|--:|
| f1 | 0.836 | 0.836 | +0.000 |
| teds | 0.420 | 0.420 | +0.000 |
| row | 0.456 | 0.456 | +0.000 |
| col | 0.468 | 0.468 | +0.000 |

## Failure mode histogram (pdfparser)

| Mode | Docs |
|------|-----:|
| WRONG_SHAPE | 45 |
| ROW_MISCOUNT | 39 |
| BAD_STRUCTURE | 37 |
| COL_MISCOUNT | 34 |
| MULTI_PAGE_DOC | 28 |
| OVER_DETECT | 21 |
| MULTI_TABLE_PAGE | 17 |
| UNDER_DETECT | 8 |
| MISS_ALL | 3 |

### Buckets

- **miss_all:** 3
- **under:** 5
- **over:** 21
- **bad_struct_ok_count:** 15
- **good:** 19

## Multi-table vs single-table

- Multi-table docs (n=33): mean F1 us=0.831, camelot=0.631; TEDS us=0.391, camelot=0.468
- Single-table docs (n=34): mean F1 us=0.819, camelot=0.775; TEDS us=0.559, camelot=0.519

## Worst TEDS gap vs Camelot lattice (top 15)

| Doc | ΔTEDS | F1 us/c | TEDS us/c | n_gt/us/c | modes |
|------|------:|--------:|----------:|----------:|-------|
| `eu-014.pdf` | -1.000 | 0.00/1.00 | 0.000/1.000 | 1/0/1 | MISS_ALL, UNDER_DETECT |
| `us-016.pdf` | -0.875 | 0.00/1.00 | 0.000/0.875 | 1/0/1 | MISS_ALL, UNDER_DETECT |
| `us-012.pdf` | -0.811 | 1.00/1.00 | 0.095/0.906 | 1/1/1 | ROW_MISCOUNT, WRONG_SHAPE, BAD_STRUCTURE |
| `eu-015.pdf` | -0.775 | 0.57/1.00 | 0.170/0.945 | 5/2/5 | UNDER_DETECT, MULTI_TABLE_PAGE, MULTI_PAGE_DOC, ROW_MISCOUNT |
| `eu-013.pdf` | -0.657 | 0.67/0.80 | 0.098/0.755 | 4/5/6 | OVER_DETECT, MULTI_PAGE_DOC, ROW_MISCOUNT, COL_MISCOUNT |
| `us-013.pdf` | -0.650 | 1.00/1.00 | 0.074/0.724 | 1/1/1 | ROW_MISCOUNT, WRONG_SHAPE, BAD_STRUCTURE |
| `eu-012.pdf` | -0.635 | 0.83/1.00 | 0.365/1.000 | 5/7/5 | OVER_DETECT, MULTI_TABLE_PAGE, MULTI_PAGE_DOC, COL_MISCOUNT |
| `us-031a.pdf` | -0.572 | 0.50/1.00 | 0.215/0.787 | 1/3/1 | OVER_DETECT, ROW_MISCOUNT, COL_MISCOUNT, WRONG_SHAPE |
| `us-015.pdf` | -0.547 | 1.00/1.00 | 0.103/0.650 | 2/2/2 | MULTI_PAGE_DOC, ROW_MISCOUNT, COL_MISCOUNT, WRONG_SHAPE |
| `us-004.pdf` | -0.524 | 1.00/1.00 | 0.238/0.762 | 1/1/1 | BAD_STRUCTURE |
| `us-038.pdf` | -0.467 | 1.00/1.00 | 0.212/0.679 | 1/1/1 | ROW_MISCOUNT, COL_MISCOUNT, WRONG_SHAPE, BAD_STRUCTURE |
| `us-014.pdf` | -0.431 | 1.00/1.00 | 0.345/0.776 | 2/2/2 | MULTI_PAGE_DOC, ROW_MISCOUNT, WRONG_SHAPE, BAD_STRUCTURE |
| `us-040.pdf` | -0.430 | 0.33/1.00 | 0.215/0.645 | 1/5/1 | OVER_DETECT, ROW_MISCOUNT, COL_MISCOUNT, WRONG_SHAPE |
| `eu-007.pdf` | -0.427 | 1.00/1.00 | 0.573/1.000 | 6/6/6 | MULTI_TABLE_PAGE, MULTI_PAGE_DOC, COL_MISCOUNT, WRONG_SHAPE |
| `eu-004.pdf` | -0.323 | 1.00/1.00 | 0.662/0.985 | 12/12/12 | MULTI_TABLE_PAGE, MULTI_PAGE_DOC, COL_MISCOUNT, WRONG_SHAPE |

## Detect OK, structure bad (F1≥0.9, TEDS&lt;0.35) — n=11

- `us-003.pdf`: shapes us=[[[6, 4]]] gt=[[[5, 4]]] TEDS=0.043
- `us-004.pdf`: shapes us=[[[15, 7]]] gt=[[[15, 7]]] TEDS=0.238
- `us-012.pdf`: shapes us=[[[23, 6]]] gt=[[[21, 6]]] TEDS=0.095
- `us-013.pdf`: shapes us=[[[16, 5]]] gt=[[[4, 5]]] TEDS=0.074
- `us-014.pdf`: shapes us=[[[8, 3]], [[8, 3]]] gt=[[[6, 3]], [[6, 3]]] TEDS=0.345
- `us-015.pdf`: shapes us=[[[6, 4]], [[29, 4]]] gt=[[[10, 2]], [[7, 4]]] TEDS=0.103
- `us-018.pdf`: shapes us=[[[48, 17]], [[48, 19]], [[33, 2]], [[4, 2]], [[7, 2]], [[32, 10]], [[13, 10], [14, 8]]] gt=[[[58, 11]], [[58, 10]], [[59, 5]], [[32, 7]], [[29, 4]], [[32, 6]], [[32, 6]]] TEDS=0.066
- `us-020.pdf`: shapes us=[[[45, 7]], [[13, 6]], [[42, 3]], [[4, 3]]] gt=[[[46, 7]], [[9, 7]], [[46, 8]], [[9, 8]]] TEDS=0.135
- `us-025.pdf`: shapes us=[[[6, 9], [13, 24]], [[10, 24], [14, 20], [10, 18]]] gt=[[[14, 7], [17, 13]], [[9, 13], [17, 13], [9, 13]], [[53, 7]]] TEDS=0.058
- `us-032.pdf`: shapes us=[[[18, 3]]] gt=[[[8, 4]]] TEDS=0.252
- `us-038.pdf`: shapes us=[[[8, 2]]] gt=[[[9, 3]]] TEDS=0.212

## MISS_ALL (n=3)

- `eu-014.pdf`: gt=1 camelot=1 camelot TEDS=1.000
- `us-011a.pdf`: gt=2 camelot=2 camelot TEDS=0.025
- `us-016.pdf`: gt=1 camelot=1 camelot TEDS=0.875

## Gap analysis (where we still lack)

pdfparser F1=0.836 TEDS=0.420 row=0.456 col=0.468 vs camelot lattice F1=0.766 TEDS=0.511.

### Primary remaining gaps

1. **Structure quality (TEDS / row / col)** — Detection has improved more than content alignment. ROW_MISCOUNT=39, COL_MISCOUNT=34, WRONG_SHAPE=45, BAD_STRUCTURE=37.
2. **MISS_ALL / UNDER_DETECT** — MISS_ALL=3, UNDER_DETECT=8. Often stream-only or faint/incomplete rules where lattice CC has too few joints; Camelot raster/auto recovers some of these.
3. **MULTI_TABLE_PAGE** — 17 docs. Multi-region CC helps; residual fusion or order-mismatch vs gold still hurts F1/TEDS (order-based matching).
4. **Spans & partial rules** — High F1 / low TEDS cases usually have wrong row/col counts from extra decorative lines or missing span merge on real competition layouts.
5. **Metric sensitivity** — ICDAR matching is **page order**, not IoU. Correct tables in wrong order look like structure failures. TEDS is a difflib proxy, not tree-edit TEDS.
6. **No raster line engine** — Camelot `auto`/`combined` can find painted/faint rules; we are vector-only.

---
*Generated by `benchmark/scripts/run_icdar_competitive.py`. ICDAR files remain external; never copied into `benchmark/corpus/`.*
