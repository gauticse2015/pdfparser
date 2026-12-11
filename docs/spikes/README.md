# Spikes

Throwaway code from the December 2026 review, kept so later items don't have to recreate it. **None of this is production code,** and nothing imports it. Delete each file once its plan item lands.

| File | What | Plan item |
|---|---|---|
| `tj-split-spike.diff` | Splits runs at large `TJ` gaps, set by a `TJ_SPLIT` env var. It also changes font fallback; FNT-1 landed differently, so drop that part. It has known regressions (docs 37 and R018) | TJ-1 |
| `missed_cell_taxonomy.py` | Classifies missed gold cells by failure mode | MET-10 |
| `optimal_assignment_rescore.py` | Rescores with optimal table assignment | MET-3 |
| `determinism_check.py` | Repeats extraction and compares table text. **Too narrow:** it missed most of the nondeterminism, so MET-14 must compare full output, on all corpus PDFs | MET-14 |

Run the scripts from the repo root. `tj-split-spike.diff` applies at `511bfef` with `git apply`.
