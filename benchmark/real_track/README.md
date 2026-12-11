# Real-PDF evaluation track

Primary quality signal for table structure (see `docs/design-table-engine-v2.md`).

## Policy

| Allowed | Forbidden |
|---------|-----------|
| Licensed public / gov / academic PDFs | **ICDAR-2013 competition set** in this tree |
| Soft detect gold + phased full cell grids | Tuning code to named docs |
| Mode tags (`over_detect`, `partial_rules`, …) | File-oriented special cases |

ICDAR remains an **optional external** competitive script only (`run_icdar_competitive.py` + external checkout). Never copy ICDAR PDFs or `*-str.xml` here. Enforced by `benchmark/scripts/assert_no_icdar.py`.

**Corpus program** (archive happy-path synthetic, add hard real PDFs, gold tiers T0–T3, anti self-approval):  
see [`docs/design-table-engine-v2.md`](../../docs/design-table-engine-v2.md) section **Corpus Strategy**.

Synthetic multi-lib boards are **regression only**. Primary quality claims come from this `real_track`.

## Suites

| Suite | Purpose | Gold |
|-------|---------|------|
| `detect_discipline` | Strict table counts (tol=0) | Count gold |
| `real_structure` | Structure quality (phased 5→15→25 **real** docs; soft-gold seed n=5, G1 locked) | Full cell grids (T3) |
| `real_fp_smoke_v1_strict` | Forms / chrome / prose over-detect | Expect 0 tables |
| `geom_unit` (under `corpus/`) | ≤20 synthetic geometry units | Not a market scoreboard |

Manifest index: [`manifests/README.md`](manifests/README.md).

Gold rules, including what counts as a table: [`GOLD_POLICY.md`](GOLD_POLICY.md).

## Provenance & demotion (C0)

| File | Role |
|------|------|
| [`SOURCES.md`](SOURCES.md) | License + URL template and inventory per real doc |
| [`manifests/demotion_list.json`](manifests/demotion_list.json) | compete_synthetic / solved hard demoted from **primary** (PDFs kept) |
| [`manifests/coverage_matrix.json`](manifests/coverage_matrix.json) | Mode → detect/structure docs + waivers |

## Gold schema (v1)

See `schema/gold_table_v1.md`. Structure core docs require `expected_tables[].cells` and preferably `bbox`.

## Stitch multipage (eval vs product)

| Context | `stitch_multipage` | Rationale |
|---------|-------------------|-----------|
| **Product** Auto default | typically **on** (when implemented) | End-user multipage ledgers |
| **`real_structure` / structure metrics** | **must be off** | Page-local gold; K27 exclusive ownership is per-page |
| **`detect_discipline`** | Per-doc page scope with `--no-stitch` where needed | Strict counts document- or page-level tables and records the policy note; structure eval still needs stitch **false** |

The CLI may not yet expose a stitch toggle. When it lands, structure runners must pass stitch off explicitly. Do not score structure F1 under stitched root tables against page-local gold.

## Freezes

`freezes/*.json` - Steady regression lock is **`g2.json`** (core cell Auto **0.637**).  
Retired freezes are in `freezes/archive/`, including the revoked `g3_industry.json`.  
Gate PASS/FAIL: [`docs/STATUS.md`](../../docs/STATUS.md) only.

## Latency

`manifests/latency_probe.json` lists docs for p50/p95 timing.  
Freeze: [`freezes/latency_fast_v0.json`](freezes/latency_fast_v0.json) (P0.5).  
Probe script `budget_p95_ms=30000` is **informational**. Nightly required: `.github/workflows/nightly-latency-fast.yml` (Fast never full-page-renders).  
Do not claim 30s→0.6s tightening until ubuntu-latest sample exists. GATE-5 is not claimed.

## Validating

Use `benchmark/scripts/validate.py`; see the table in [the plan](../../docs/implementation-plan-table-accuracy-cycle.md) (section 1). It runs these suites without changing committed results.

**Release CLI note:** build with `cargo build --release -p pdfparser-cli` (binary at
`target/release/pdfparser`). There is no required `benchmark/scripts/build_release_cli.sh`;
if you add a local helper script, keep it optional and document it here only.

Default live exit is **0** with a summary even when counts mismatch (soft gold).
Missing binary without `--build` exits **2**. Use `--strict` for CI hard fail on DIFF/ERR.

IoU matching lives in `benchmark/scripts/metrics.py` (`table_detection_metrics_iou`, thresh 0.5 greedy bipartite).
