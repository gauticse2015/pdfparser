# Status (single source of truth)

**Updated:** 2026-12-12 (TA-2 complete: baseline signed off, nightly green on `main`)
**This file is the only place that may say PASS/FAIL for gates.** Other docs (README, CHANGELOG, freeze notes, phase reports) point here.
How each row is checked, and what is planned next: [the plan](implementation-plan-table-accuracy-cycle.md). The old `GATE-0` to `GATE-5` and `G0.x` to `G5.x` labels are retired; section 13 of the plan maps them to the rows below (VLD-9).

Every number on this page comes from [`freezes/g4_baseline.json`](../benchmark/real_track/freezes/g4_baseline.json): commit `964d722`, engine sources clean, scorer version 2, macOS arm64, 2026-12-11. CI recomputes the gated values live on every PR; results are CI artifacts, not committed files (VLD-10).

---

## Board

| Row | Status | Checked by | Evidence |
|---|:--:|---|---|
| **Owned floors** | **PASS** | `check_owned_gates.py`, run live in CI by `validate.py output` (every PR) and nightly on `main` | All floors in [`owned_gates_v1.json`](../benchmark/real_track/freezes/owned_gates_v1.json) met at the baseline; no doc below its per-doc floor |
| **Quality targets** | **Not met** | Measured against TA-9 targets (below); not a merge bar | Mean cell F1 0.651 vs target 0.80; shape 0.689 vs 0.85 |
| **Robustness** | **PASS** | `validate.py robustness` in CI on every PR and nightly: each file's outcome, no crash or hang, under 5 s and 400 MB (stress: 8 s) | 60 files (57 default, 3 stress): 0 panics, 0 aborts, 0 hangs; slowest 0.6 s, largest 295 MB. Was 8 aborts, 2 panics, 4 hangs. TA-3 |
| **Determinism** | **PASS** | `validate.py stable`: 25 PDFs twice per PR, the full corpus 8 times nightly | 0 of 247 corpus PDFs vary |
| **Default output** | **Not met** (report only) | `run_output_report.py` (nightly) | R003 loses all 174 page tables; 383 of 468 page tables are dropped by the scrub across 25 docs. TA-4 |

### Owned floors

Floors are the baseline minus a band, or the baseline itself where one more failing doc is a regression. Means are per-doc means over all 18 real-track docs (MET-9).

| Gate | Baseline | Floor |
|---|--:|--:|
| Mean cell F1 | 0.651 | 0.621 |
| Mean detection count F1 | 0.861 | 0.841 |
| Mean detection IoU F1 | 0.833 | 0.803 |
| Per-doc cell F1 (CHK-7) | per doc | freeze − 0.05, unless named in [`per_doc_exceptions.json`](../benchmark/real_track/freezes/per_doc_exceptions.json) |
| Discipline exact count rate (25 docs) | 0.88 | 0.88 |
| Discipline over-count rate | 0.08 | ≤ 0.08 |
| Discipline under-count rate | 0.04 | ≤ 0.04 |
| FP strict zero rate (7 docs) | 1.00 | 1.00 |
| Nested doc 42: 2 tables, cell F1 | 0.905 | 0.855 |

The gates also fail on missing or failed core docs (CHK-1), results from another engine, preset or scorer (CHK-3), unscored docs (CHK-2), and missing or unreadable inputs (CHK-9). `test_check_owned_gates.py` and `test_mutations.py` prove each failure path.

### Quality targets (BASE-5)

These replace the retired GATE-3 (shape) and GATE-4 (cells) thresholds, which were set under the old scorer. Measured with scorer 2 on the corrected goldens.

| Metric | Baseline | TA-9 target |
|---|--:|--:|
| Mean cell F1, tuning set | 0.651 | ≥ 0.80 |
| Shape exact rate, tuning set | 0.689 | ≥ 0.85 |
| Held-out cell F1 | TA-7 builds the set | ≥ 0.70, within 0.10 of tuning |
| Docs with cell F1 under 0.30 | 3 (34: 0.14, 37: 0.21, R010: 0.00) | ≤ 1 |
| ICDAR TEDS (report only) | 0.464 (old scorer, matched pairs) | no target |

The targets are the plan's proposals. The baseline matches the plan's estimate (~0.65), so they stand unchanged; TA-9 revises them only with a written reason.

### More baseline figures

| Measure | Value |
|---|--:|
| Pooled micro cell F1 (every cell counts once) | 0.600 |
| Row-tolerant mean cell F1 (MET-11, not gated) | 0.686 |
| Missed gold cells, by cause (MET-10) | 2,630: 52% absent, 11% wrong column, 10% glued, 10% glued into another column, 7% row shift |
| Synthetic `regression` suite (33 docs): overall, cell F1, detection F1 | 95.4, 0.962, 0.960 |
| Fast latency p50 / p95 (local macOS) | 11 ms / 71 ms |

---

## Why the numbers changed

The July board claimed core cell F1 0.770 (full suite 0.656). Neither can be reproduced, even with the July engine, so neither is used as a target or a floor.

| Step | Mean cell F1 | Why |
|---|--:|---|
| Published goldens, old scorer, `511bfef` | 0.706 | Starting point, measured 2026-12-10 |
| TA-1 corrected goldens | 0.679 | Golds fixed to match their PDFs: invented values removed, duplicates dropped, doc 37's wrapped headers merged (DEC-3) |
| GLD-16 sign-off | 0.612 | Doc 33 gained its two summary tables; greedy table pairing then scored doc 33 at 0 |
| TA-2 scorer | 0.651 | Optimal pairing (doc 33 0 → 0.904, census 0.004 → 0.360); wrong text and extra content now count as errors (11 docs lower); unit-aware numbers |

The engine didn't change during TA-1 and TA-2, apart from the TA-0 font fixes, which change no scored value. The g2 freeze (0.637 under the old scorer, 15 docs) is kept for history in `freezes/` and no longer sets floors.

---

## Latency freeze

[`latency_fast_v0.json`](../benchmark/real_track/freezes/latency_fast_v0.json) is unchanged: budget p95 ~725 ms (local macOS sample, 2026-07-18). Two independent fail rules, run nightly by `.github/workflows/nightly-latency-fast.yml`:

1. fail if live p95 > `budget_p95_ms`
2. fail if live p95 > `prev_commit_p95 * 1.10` on the same machine class

Fast never full-page-renders. Don't claim a tighter budget until an ubuntu-latest sample exists.

---

## ICDAR (external, report only)

Never in CI, the corpus, or tuning; `assert_no_icdar.py` enforces it. Re-run 2026-12-11 and 2026-12-12 (identical) with 10 extractors on all 67 PDFs, using a Camelot checkout kept outside this repo and this repo's recall-aware scorer (MET-17). pdfparser ranks **#3 on detection F1** (0.836; tabula stream 0.923, Camelot auto 0.864) and **#9 of 10 on TEDS** (0.420; Camelot auto 0.741). Full tables: [benchmark-report-2026-12-12.md](benchmark-report-2026-12-12.md).

---

## Product Auto (as-built)

- `TablePreset::Auto` / `Full` = Engine V2 (`use_engine_v2=true`) then `finalize_engine_v2`.
- Rollback: `TableOptions.legacy_router = true` / CLI `--legacy-router` only.
- `PDFPARSER_TABLE_LEGACY` and `--tables-legacy` are **unimplemented**.
- `TableOptions::default()` stays tables-off / legacy. Product path is `from_preset(Auto)`.

Maturity (customer): text and table **detection** are production quality on owned suites; **cell content and shape are Beta**, and default output can drop tables on some documents (TA-4).
