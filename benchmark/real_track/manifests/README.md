# Real-track manifests

Suite pointers and coverage inventory for the **primary** quality track.
See parent [`../README.md`](../README.md) and `docs/design-table-engine-v2.md` (Corpus Strategy).

## Files

| File | Purpose |
|------|---------|
| `detect_discipline_v1.json` | Strict count suite |
| `real_fp_smoke_v1_strict.json` | Expect-zero suite: forms, chrome, prose |
| `coverage_matrix.json` | Mode tag → detect/structure docs + explicit waivers |
| `demotion_list.json` | **C0 signed** list of synthetic bulk demoted from primary (PDFs not deleted) |
| `latency_probe.json` | Doc ids for Fast p50/p95 timing (probe budget 30000 informational; freeze is `freezes/latency_fast_v0.json`) |

Planned (later corpus PRs):

| File | Purpose |
|------|---------|
| `real_structure_core_vN.json` | T3 cell-grid structure core (5 → 15 → 25) |

## Suite roles

| Suite id | Primary? | Gold | Runner |
|----------|----------|------|--------|
| `detect_discipline` | Yes (gate) | Strict count | `scripts/run_detect_discipline.py` |
| `real_structure` | Yes (G1 gate) | T3 cells; **stitch off** | accuracy harness (PR6c+) |
| `real_fp_smoke_v1_strict` | Yes (gate) | Expect 0 | `scripts/run_fp_strict.py` |
| `geom_unit` | No (unit only) | Synthetic ≤20 | cargo + optional light Python |
| `legacy_synthetic_*` | No | Full grids | Multi-lib regression only |

## Policy reminders

1. **No ICDAR** files under `benchmark/corpus`, `real_track`, or CI ground truth (`assert_no_icdar.py`).
2. Demoted compete/hard synthetic PDFs stay on disk until C1 archive move; they are **not** primary README claims.
3. Structure eval must use **`stitch_multipage=false`** when CLI supports it (document product default separately).
4. New real PDF: add SOURCES.md entry + matrix mode tags before merge.

## Running

Use `benchmark/scripts/validate.py`; see the table in [the plan](../../../docs/implementation-plan-table-accuracy-cycle.md) (section 1).

IoU unit tests (no PDF needed):

```bash
python3 benchmark/scripts/test_iou_metrics.py
```
