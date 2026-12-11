# Table accuracy assessment (2026-12-10)

Point-in-time measurement of `main` at `511bfef`. **This is not a gate board.** Gate PASS/FAIL stays in [`STATUS.md`](STATUS.md), so thresholds here are reported as "met" or "not met" only.

All numbers are live runs on this machine unless marked otherwise, using a clean `git archive` export. Committed `*_latest.json` files were not changed.

**Update:** the follow-up [library review](library-review-2026-12-10.md) found further scorer and gold defects. Its corrected baseline and work order replace the numbers and "Next work item" section here.

## Summary

- **Detection is strong, but its numbers are overstated.** Counts are close to perfect, but some golds are wrong, the suites contain duplicates, and most scoped checks only look at one page.
- **Cell and structure quality remain the gap.** Core cell F1 is 0.706, not the documented 0.770. Camelot still leads on TEDS on ICDAR (0.786 vs 0.464).
- **The largest finding is a single parser defect.** `TJ` kerning gaps never break a text run, so whole table rows become one run. A throwaway patch took ICDAR TEDS from 0.464 to 0.748 and core cell F1 from 0.706 to 0.755, but it also regressed two docs and is not ready to ship.
- **The benchmark needs repair before it can gate that fix.** It has a nondeterministic parser path, a greedy scorer that can flip a whole doc, and a suite that crashes.

## Current numbers

### Real-structure track

| Metric | g2 freeze (Jul 12, n=15) | README / committed (Jul 19) | **Live core (n=15)** | **Live full (23 listed, 22 scored)** |
|---|--:|--:|--:|--:|
| Cell F1 | 0.637 | 0.770 core / 0.656 full | **0.706** | **0.648** |
| Shape exact | 0.533 | 0.667 core / 0.565 full | **0.667** | **0.591** |
| Detection count F1 | 0.964 | 1.000 core / 0.935 full | **1.000** | **0.978** |
| Detection IoU F1 | 0.941 | 1.000 core / 0.844 full | **1.000** | **0.844** |

The metrics labelled `micro_*` are equal-weight means per document, not pooled micro averages.

### Other owned suites

| Suite | Live | Documented | Note |
|---|--:|--:|---|
| Detect discipline, exact count (n=34) | **0.971** | 0.941 | over 0.000, under 0.029; see gaps M3 and M5 |
| FP strict, zero-table rate (n=12) | **1.000** | 1.000 | first page only, 7 unique PDFs |
| Fast latency p95 | **67 ms** | 409 ms | within freeze budget of ~725 ms; different machine |
| Workspace tests | **280 pass, 0 fail** | n/a | |
| `check_phase_gates.py --owned-only` | **all floors met** | n/a | on live JSON and on committed JSON |
| Synthetic regression (33 docs) | **cell 0.972, det 0.990, shape 0.979, overall 98.7** | 0.975 / 0.969 / 0.938 / 98.5 | only runs after a scratch fix for M4 |
| Synthetic hard (13 docs) | **cell 0.971, overall 97.4** | 1.000 / 100 | doc 60 finds 1 of 2 tables; same at `c1482b8` (Jul 19), so not a recent regression |
| Synthetic compete hard (81 docs) | **cell 0.799, det 0.934, shape 0.796, overall 84.9** | same | reproduces |

### Quality thresholds from the gated plan

| Requirement | Target | Live core | Met? |
|---|--:|--:|:-:|
| G3.2 shape exact | >= 0.70 | 0.667 | not met |
| G3.3 docs with shape exact = 0 | <= 3 | 5 of 15 | not met |
| G3.4 row accuracy | >= 0.75 | 0.733 | not met |
| G3.5 col accuracy | >= 0.80 | 0.733 | not met |
| G3.8 ICDAR col (external) | >= 0.55 | 0.517 | not met |
| G4.2 cell F1 | >= 0.78 | 0.706 | not met |
| G4.3 docs with cell F1 = 0 | 0 | R010 = 0.000; census = 0.004 | not met |
| G4.5 R010 and census cell F1 | each >= 0.40 | 0.000 / 0.004 | not met |
| G4.6 ICDAR TEDS (external) | >= 0.50 | 0.464 | not met |

### Peers on the real-structure set (camelot-py 2.2.0, pdfplumber 0.11.11)

| Scope | pdfparser cell / det | Camelot lattice | Camelot stream | pdfplumber |
|---|--:|--:|--:|--:|
| As published (n=22) | **0.648 / 0.978** | 0.571 / 0.790 | 0.392 / 0.884 | 0.517 / 0.733 |
| Unique PDFs only (n=17) | **0.623 / 0.972** | 0.503 / 0.787 | 0.400 / 0.880 | 0.509 / 0.760 |
| Excluding auto-promoted golds (n=15) | **0.706 / 1.000** | 0.570 / 0.854 | 0.320 / 0.865 | 0.577 / 0.824 |

pdfparser leads on mean score, but Camelot lattice is best on 10 docs against pdfparser's 4 (duplicates included). Most golds were built with peer tools, so treat this table as directional.

### External ICDAR-2013 check (67 docs, not CI, not used for tuning)

| Tool | F1 | TEDS (difflib proxy) | Row | Col | Time |
|---|--:|--:|--:|--:|--:|
| Camelot auto | 0.864 | 0.786 | 0.564 | 0.792 | 62.0 s |
| **pdfparser at HEAD** | **0.834** | **0.464** | **0.503** | **0.517** | 1.0 s |
| PyMuPDF | 0.776 | 0.674 | 0.578 | 0.642 | 8.1 s |
| Camelot lattice | 0.766 | 0.784 | 0.748 | 0.806 | 4.1 s |
| pdfplumber | 0.662 | 0.650 | 0.571 | 0.533 | 7.0 s |

pdfparser is #2 on F1 and last on TEDS. This run used the script's built-in fallback scorer so that no code from the downloaded Camelot clone was executed. All four peers still reproduced the README's values to three decimals (time aside).

## Gaps

### Measurement integrity (fix first)

| ID | Gap | Evidence | Effect |
|---|---|---|---|
| M1 | **Output is nondeterministic.** `resolve_font` falls back to `fonts.iter().next()` on a randomly seeded `HashMap` (`vm/text.rs:18`). | R003 output splits between runs. A deterministic key made 23 of 23 docs stable over 8 runs. Affected text is on a page the suite doesn't score, and is CJK garbage (`-14.4 偡来 ㄵQ`), so the wrong font is being used. | Dump-compare can give false diffs. Users get unstable text. **Update:** this check only covered table cells. Full output on 247 PDFs showed more: a second cause in `lopdf`. Both are fixed (FNT-1, FNT-30). |
| M2 | **Greedy table assignment can flip a whole doc.** `_best_table_assignment` matches gold in order. | Census: 0.004 greedy vs 0.421 with optimal assignment, decided by a 0.006 vs 0.005 near-tie. Suite mean goes 0.648 to 0.667; core would be about 0.734 (derived). | Tiny text changes create large swings. |
| M3 | **Some golds are wrong and marked `reviewed`.** 7 of 23 are `automated_promote_phase2` from peer output. | R008 page 0 is prose, yet gold has a 47x2 table. R009 is form instructions, yet gold has 3 tables (at most the OMB box is table-like). R016 and census are the same PDF with contradictory golds; R016 stores the packed lattice output that the census gold notes call a failure. The generating peer scores exactly 1.000 on R008, R009 and R016. | Peers are flattered; pdfparser is misjudged. See M5. |
| M4 | **`regression` suite crashes.** `metriclib/objects.py` uses `normalize_cell` without importing it (since `9eb2354`). | `NameError`. A one-line import fixes it in scratch. | Main accuracy board can't be regenerated. |
| M5 | **Discipline errors are mislabelled.** | R008's prediction is an author list on a page with no table, yet it counts as correct. R009's "under-detect", the suite's only miss, comes from the bad gold. | The real error may be over-detection, which is reported as 0.000. |
| M6 | **Duplicate PDFs inflate suites.** | Unique PDFs: structure 18 of 23, discipline 25 of 34, FP strict 7 of 12. | Effective sample sizes are smaller, and each fix or bug counts twice. |
| M7 | **Most output is never scored.** | 315 of 343 predicted tables fall on unscored pages. FP strict checks page 1 only; on all pages, `39_real_fed_beigebook` gives 28 tables on 56 pages and `R006_fed_beigebook` 42 on 54. Some of these may be real. | Multi-page precision is unknown. |
| M8 | **Committed boards can't be reproduced on this machine.** | July engine `c1482b8` with the `efdf63c` harness gives 0.602 vs the committed 0.656 (schools 0.195 vs 0.466, spanning 0.405 vs 0.706). Committed JSON came from a different machine, and installing poppler did not close the gap. | Documented baselines can't be trusted. See open question 1. |
| M9 | **No scheduled live quality run.** | Neither workflow runs `run_real_structure`, `run_detect_discipline` or `run_fp_strict`, although H15 requires it. CI reads July JSON, and G3.8 still reads stale ICDAR JSON. | Merges can't regress a gate, even when quality moves. |
| M10 | **Aggregate floors hide per-doc drops.** | Floor is 0.607 vs live 0.706, yet against g2, spanning went 0.706 to 0.462 and schools 0.46 to 0.195. | Doc-level regressions pass. |
| M11 | **"No table change" PRs changed tables.** | P2.2c (inline Resources) moved fuel and spanning, by way of text changes. Scores improved, but no dump-compare result or changelog note records it. | The bit-identical contract is not being enforced. |
| M12 | **Cell scoring is strictly positional.** | A single row offset can score near zero even when content is right. TEDS is a difflib proxy. | Understates near-correct tables; no true structure metric. |
| M13 | **Minor harness drift.** | `test_structure_track.py` has 5 failures for missing directories and is not in CI. README and `STATUS.md` numbers are out of date. | Low severity. |

### Accuracy

Missed-cell classification below covers 15 unique docs with usable golds: 5,527 gold cells, 2,927 matched, recall 0.530. The categories are heuristic.

| Failure mode | Misses | Share |
|---|--:|--:|
| Elsewhere in table (800 of these are R010) | 863 | 33.2% |
| Glued into another column, same row | 546 | 21.0% |
| Right row, wrong column | 393 | 15.1% |
| Glued with neighbour in the same slot | 280 | 10.8% |
| Absent or garbled | 265 | 10.2% |
| Split across columns | 158 | 6.1% |
| Spurious whitespace only | 62 | 2.4% |
| Right column, wrong row | 33 | 1.3% |

| ID | Gap | Evidence | Status |
|---|---|---|---|
| Q1 | **`TJ` gaps don't break text runs (highest impact).** `show_text_array` only advances the matrix on `Token::Number`, so a row becomes one run with a union bbox, and the fallback then splits it on whitespace. | Raw stream: `(Lidstad)-15451.4(Dick)`. Schools has correct column edges (7 of 686 words cross one) yet scores 0.195 with exact shape. Output shows `LidstadDick`, `PaulMN55104`, `202120222023`. | Root cause confirmed; sized by spike below |
| Q2 | **R010 columns collapse.** 51x22 gold, 4x3 predicted: only 4 column edges despite 21 vertical rule segments. | 800 misses; still 0.016 with the spike. Structure fix needed. | Open (A3.2) |
| Q3 | **Census lattice loses columns.** 34x2 vs 34x10: 3 column edges, while the page has 168 short vertical segments (not yet examined). | `10.0 0.9 9.1` lands in one cell. | Open (A3.1) |
| Q4 | **Dot leaders stay in cells and displace values.** | Census second table: `Violent crime`, `. . . . . . .` with `456,965` missing from its cell. | New |
| Q5 | **Prose detected as a table.** | R008 author block becomes a 4x5 stream table. R009 merges the OMB box with the centred title. | New; hidden by M3 |
| Q6 | **Header and row loss on borderless tables.** Shape misses on liabilities (37x12 vs 36x11), background checks (58x25 vs 59x25) and GDP (30x10 vs 30x9). | 5 of 15 core docs have shape exact = 0. | Open (A3.12, A1.4) |
| Q7 | **Under-detection on mixed lattice and stream pages.** | Synthetic doc 60 finds 1 of 2 tables; cell 0.625. | Open; README's 1.000 is stale |
| Q8 | **Spurious spaces inside tokens.** | `1 ,693`, `11,062 . 6`, `ho urs`. | Open; small direct share |
| Q9 | **Wrong or unresolved fonts in forms.** | Linked to M1; form fonts use the page font map (A2.9). P2.4b not done. | Open |

### Remaining planned work

Still open in [`design-zero-regression-hardening.md`](design-zero-regression-hardening.md):

- **Phase 2:** P2.3b flip, P2.4b, P2.4c, P2.5a, P2.5b, P2.6, P2.7a, P2.7c, P2.7d, P2.7e, P2.8a, P2.8b.
- **Phase 3:** P3.1 to P3.4 (exclusive-first shadow).
- **Phase 4:** P4.1 to P4.5 (score honesty), then H-Flip.
- **Phase 5:** P5.1 to P5.5 (quality).

The plan's inventory tables are also partly stale.

## Next work item

### Prerequisite: make the benchmark trustworthy (one small PR, no table logic)

1. Make the `resolve_font` fallback deterministic (M1) and add a repeat-run determinism check.
2. Add the missing import (M4).
3. Use optimal table assignment in the scorer (M2).
4. Report per-doc deltas against the freeze (M10), and report unique-PDF figures alongside the existing ones (M6).
5. Re-run and record a new baseline in `STATUS.md`, with machine and renderer recorded.

Gold corrections for R008, R009 and R016 (M3) should follow as a separate reviewed change, since they need a person to look at each PDF.

### Then: TJ-aware run segmentation (Q1)

Split `TextRun`s at large `TJ` displacements in `crates/pdfparser-content/src/vm/text.rs`, following the plan's pattern: opt-in first, then a default flip after dump-compare review.

**Spike results.** Scratch copy only; split threshold set by owned suites.

| Split at | Core cell | Full cell | Full det | Shape (full) |
|--:|--:|--:|--:|--:|
| off | 0.706 | 0.648 | 0.978 | 0.591 |
| 500 | 0.757 | 0.659 | 0.964 | 0.591 |
| **1000** | **0.755** | **0.657** | **0.978** | **0.591** |
| 1500 | 0.750 | 0.654 | 0.978 | 0.591 |
| 2000 | 0.709 | 0.626 | 0.978 | 0.591 |
| 3000 | 0.707 | 0.612 | 0.978 | 0.591 |

At 1000:

| Document | Before | After |
|---|--:|--:|
| 34 schools | 0.195 | **0.970** |
| 44 spanning | 0.462 | **0.988** |
| 31 background checks | 0.797 | **0.878** |
| R010 | 0.000 | 0.016 |
| 35 fuel | 0.735 | 0.716 |
| R018 health | 0.992 | **0.843** |
| 37 liabilities | 0.801 | **0.301** |

Discipline, FP strict, hard-suite score and all 280 tests were unchanged. External ICDAR (sizing only, solo run with the fallback scorer):

| Metric | HEAD | Spike |
|---|--:|--:|
| F1 | 0.834 | 0.878 |
| TEDS | 0.464 | 0.748 |
| Row | 0.503 | 0.517 |
| Col | 0.517 | 0.707 |

**Work required to make it shippable:**

- Fix the 37 regression: shape moved from 37x12 to 32x11, losing header rows.
- Fix the R018 regression: row text like `3.` and `1969` now merges into `3.1969`, shifting the row one column left.
- Replace the fixed threshold with a font-relative or gap-distribution rule. Do not tune it on ICDAR.
- Check text extraction output, which also consumes these runs and was not measured.
- Keep the wide-run whitespace fallback working for rows with no `TJ` gaps.

**Exit criteria:** no core doc falls by more than an agreed band, doc 42 stays at 2 tables, `07` and `59` fixtures stay green, FP strict holds, and core cell F1 is at least 0.75.

### After that

1. Column recovery on sparse-rule pages: R010 and census (Q2, Q3), which now need the most attention.
2. Dot leader stripping (Q4).
3. Prose rejection for R008-type false positives (Q5), measured on the corrected golds.
4. Multi-page golds and a nightly live run (M7, M9).

## Open questions

1. **Do external render tools change scores? Answered: no.** With poppler installed, every doc's cell score on `real_structure` was identical to the run without it. Only latency changed (R005 46 s, R003 7.4 s), which explains the timing gap but not M8. The cause of M8 is still unknown; the committed July numbers may have come from a build that was never committed. Do not treat them as a reachable baseline.
2. **Should Q1 jump the queue?** The plan puts quality work in Phase 5, after P3 and P4. Q1 is a parse correctness fix, so it fits Phase 2's opt-in pattern, but it would go ahead of the remaining P2 to P4 items.
3. **What should the R008, R009 and R016 golds become?** Suggested: R008 expects 0 tables on page 0; R009 expects 0 or 1 depending on whether the OMB box counts; R016 is removed as a duplicate of census.
