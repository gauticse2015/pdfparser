# Status (single source of truth)

**Updated:** 2026-08-08 (P0.1 through P0.6)  
**This file is the only place that may say PASS/FAIL for gates.** `GATE-n` labels below come from an older plan and are retired at VLD-9.  
Other docs (README, CHANGELOG, AUTONOMOUS_PROGRESS, freeze notes, phase reports) must not invent a second status plane. Point here.

**Numbers below predate the TA-1 gold corrections (2026-12-10).** Current figures are in section 2 of [the plan](implementation-plan-table-accuracy-cycle.md); TA-2 records the new baseline here.

As-built hardening bible: [`design-zero-regression-hardening.md`](design-zero-regression-hardening.md) (A1.12 / A3.23 / A4.8 evidence columns are **pre-P0.1**; living board is this file).  
As-built pointer (not status): [`ARCHITECTURE.md`](ARCHITECTURE.md).

---

## Hard rules

| Rule | Meaning |
|------|---------|
| Do **not** claim GATE-3 / GATE-4 / GATE-5 green | Shape, cells, industry polish are **not** promoted |
| `g3_industry.json` is **INVALID** | Revoked (`revoked_at` set). Do not cite as PASS or as a freeze lock |
| Core cell freeze = `g2.json` | Auto micro cell F1 **0.637** (n=15). That is the regression lock |
| README **0.738** is not a freeze | Dated 2026-07-18 snapshot in `results/archive/phase_ab_baseline.json` `real_core_cell_f1` (also `phase1_structure_framework.json`). **Not** `real_structure_latest.json` |
| ICDAR never in CI / corpus / tuning | External honesty check only. Never a PR merge bar |
| No `impl Deref` on `TableOptions` | Advanced knobs live on `opts.advanced` (serde flatten only) |
| Fast preset never full-page-renders | `allow_auto_render=false` and `enable_full_page_render=false` |

Committed `*_latest.json` is **not** a live `--binary` re-run. Detector PRs must not claim PASS from committed JSON alone (nightly live after P0.6).

---

## Gate board

Owned detection is the strength. Quality (shape / cells / TEDS) is not.

| Gate | Status | Evidence (owned) | Must not claim |
|------|:------:|------------------|----------------|
| **GATE-0** measurement foundation | **PASS** | Discipline manifest n=34; fp_strict n=12; T3 gold files **25**; count golds >=25; `baseline_pre_v3.json`; `assert_no_icdar.py`; `latency_fast_v0.json` + required nightly Fast probe | - |
| **GATE-1** over-detect / precision | **PASS** (owned detection) | `detect_discipline_latest.json` exact **0.941**, over_doc **0.029**, pred/gt **1.0**, severe over **0**; `real_fp_strict_latest.json` zero_rate **1.000** (n=12); g2 core det F1 **0.964** | ICDAR F1 as a CI gate |
| **GATE-2** completeness | **PASS** (owned detection) | Discipline under_doc **0.029**; nested doc **42** keep is a product invariant (outer + inner) | ICDAR under-detect as a CI gate |
| **GATE-3** shape / topology | **NOT green** | Core freeze shape exact **0.533** (`g2.json`); latest committed full-suite shape **0.565** (`real_structure_latest.json`) still below honest G3 floors | GATE-3 PASS |
| **GATE-4** cells / TEDS | **NOT green** | Freeze core cell **0.637**; census / NIPA cell F1 still near-zero on live structure; ICDAR TEDS ~0.46 | GATE-4 PASS; g3 cell **0.787** |
| **GATE-5** industry / production polish | **NOT green** | `g3_industry.json` phase4/5 **INVALID**; freeze README must not cite it | GATE-5 PASS; production-ready |

CI merge bar is `validate.py pr --only python` plus `check_owned_gates.py` on committed JSON (H8/H21). The older `--phase N` commands are retired; see [the plan](implementation-plan-table-accuracy-cycle.md), section 13. Phase 3-5 of the old plan are **not** green; do not label them PASS.

---

## Freeze lock vs live numbers

| Artifact | Role | Core cell (Auto) | Notes |
|----------|------|-----------------:|-------|
| [`g2.json`](../benchmark/real_track/freezes/g2.json) | **Steady freeze / regression lock** | **0.637** | Active. Shape exact **0.533**; det count F1 **0.964** |
| [`phase_ab_baseline.json`](../benchmark/real_track/results/archive/phase_ab_baseline.json) | Dated 2026-07-18 snapshot | **0.738** | Field `real_core_cell_f1`. Same value in `phase1_structure_framework.json`. **Not** latest. **Not** a freeze |
| [`real_structure_latest.json`](../benchmark/real_track/results/real_structure_latest.json) | Latest committed run (2026-07-19) | core mean **0.770** / full **0.656** | Core = equal-weight mean of 15 g2 ids; full = summary n=23 (cell 0.656, shape 0.565, det 0.935, IoU 0.844). **Not** a freeze |
| AUTONOMOUS_PROGRESS "core 0.820" | Retracted claim | - | Ignore |
| [`g3_industry.json`](../benchmark/real_track/freezes/archive/g3_industry.json) | Revoked industry freeze | claimed 0.787 | **INVALID** |

No-regress floor (G1.7): live core cell >= **g2 auto - 0.03** (0.607). Do not invent a `live-main - 0.02` floor.

### Latency freeze (P0.5)

[`latency_fast_v0.json`](../benchmark/real_track/freezes/latency_fast_v0.json) records Fast p50/p95/max from committed `latency_probe_latest.json` (2026-07-18 local macOS; n=8).

| Field | Value |
|-------|------:|
| recorded_p50_ms | ~10.9 |
| recorded_p95_ms | ~409 |
| recorded_max_ms | ~604 |
| budget_p95_ms | **~725.4** = max(p95*1.5, max*1.2) |

Hardware is **local macOS**, not ubuntu-latest. **Do not claim 30s->0.6s tightening** until a live ubuntu-latest sample exists. Probe script `budget_p95_ms=30000` stays informational.

Two independent fail rules (nightly required; **no `min()`**):

1. fail if live p95 > `budget_p95_ms`
2. fail if live p95 > `prev_commit_p95 * 1.10` on the **same machine class** (first sample on a class: rule 1 only)

Do **not** gate vs freeze `recorded_p95 * 1.10`. Fast never full-page-renders. Workflow: `.github/workflows/nightly-latency-fast.yml` (not optional). This is **not** GATE-5 PASS.

### T3 gold count (A4.9)

Pick both numbers; they measure different things:

| Count | What |
|------:|------|
| **15** | g2 core ids (`documents_auto`) - freeze comparison set |
| **23** | Latest `real_structure` scored suite (README full-suite board) |
| **25** | `benchmark/real_track/gold/*.json` files on disk (includes tracking 70/71) |

Do not claim G5.7 "T3 >= 25" as GATE-5 PASS. File count != promoted industry freeze.

---

## ICDAR (external honesty, not CI)

| Board | Peers | How to read |
|-------|------:|-------------|
| README multi-peer table (2026-07-19) | 5 | pdfparser detection F1 **#2** (0.825 vs Camelot auto 0.864). **Not #1** |
| `camelot_icdar_headtohead.json` / `docs/icdar-competitive-report.md` latest dump | **1** | pdfparser-only. **peers=1**. Solo board is not rank #1 |

Never copy ICDAR PDFs or `*-str.xml` into this repo. `assert_no_icdar.py` enforces that.

---

## Product Auto (as-built)

- `TablePreset::Auto` / `Full` = Engine V2 (`use_engine_v2=true`) then `finalize_engine_v2`.
- Rollback: `TableOptions.legacy_router = true` / CLI `--legacy-router` only.
- `PDFPARSER_TABLE_LEGACY` and `--tables-legacy` are **unimplemented** (do not document as working).
- `TableOptions::default()` stays tables-off / legacy. Product path is `from_preset(Auto)`.
- `impl Deref` for advanced knobs is **gone**.

Maturity labels (customer): text + ruled/borderless **detection** production; cell/TEDS **Beta**. See README.

---

## Landed: P0.2 taxonomy

`structure_error_taxonomy.py` reads `metrics.per_table[].pred_shape/gold_shape`. Default run is ICDAR-free. Census cell/shape is a **shadow metric only** (no 10-col e2e assert / H17). GATE-3/4/5 stay not green.

## Landed: P0.3 gold review (R005 / R010)

Opened both golds + PDFs. No detector math.

| Doc | Track | Before | After PDF open | Notes |
|-----|-------|--------|----------------|-------|
| **R005** ACS title | structure | n_exp=**1** fake 5×1 (Camelot title stub, full-page bbox) | n_exp=**0**, `expected_tables=[]` | Page 0 is title only. Live `n_pred_all_pages≈99` then page_filter → 0. Not an ACS miss. |
| **R005** | discipline | n_exp=**0** first_page | **unchanged** 0 | Do not copy the old 5×1 into discipline. |
| **R010** NIPA Table 1 | structure | n_exp=1, 51×22 on page 7 | **unchanged** | 1-based p8 is one wide grid. Pred 4×3 is P5.1c. |
| **R010** | discipline | n_exp=**1** gold_pages=[7] | **unchanged** 1 | Live 2 vs 1 is lattice+stream over-detect, not a second human table. |

Committed `real_structure_latest.json` still scores R005 as 0 vs 1 (stale until next live `--binary` run). Do not hand-edit that board.

## Landed: P0.5 latency freeze + nightly

`benchmark/real_track/freezes/latency_fast_v0.json` records Fast p50/p95/max + hardware (local macOS sample). `budget_p95_ms = max(p95*1.5, max*1.2)`. Two independent fail rules; do not gate vs freeze recorded_p95*1.10. Required nightly Fast probe; Fast never full-page-renders. Do not claim 30s->0.6s tightening until ubuntu-latest sample exists. Not GATE-5.

---

## What is still open (not this PR)

Current work and ordering: [implementation-plan-table-accuracy-cycle.md](implementation-plan-table-accuracy-cycle.md).
