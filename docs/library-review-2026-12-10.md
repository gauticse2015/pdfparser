# Library review (2026-12-10)

Review of `main` at `511bfef`: the goldens, the benchmark, and the code. **This is not a gate board;** gate PASS/FAIL stays in [`STATUS.md`](STATUS.md). No gold, scorer or engine file was changed. Corrected scores below come from a scratch copy.

Follows [`table-accuracy-assessment-2026-12-10.md`](table-accuracy-assessment-2026-12-10.md).

## Summary

1. **Most goldens are right, but six are not.** Of 25 structure goldens, 6 need correction, and 5 more are redundant duplicates. Wrong goldens were hiding one real parser false positive and charging the parser for a shape error it didn't make.
2. **The scorer overstates cell accuracy.** Wrong text costs the same as a blank, and output beyond the gold grid costs nothing. On corrected goldens with that bug fixed, cell F1 is **0.655**.
3. **The worst product bugs are invisible to the benchmark.** The scored path is `--no-stitch --page-tables`, which bypasses document-level filtering. On R003 that path gives 174 page tables, while default output (Fast preset) gives **0**.
4. **The parser can be crashed by small crafted PDFs.** Stack overflows, an abort on a bad predictor, a panic in ToUnicode parsing, and runaway memory all reproduce.
5. **Much of the table engine is corpus-shaped repair.** Layers of text-based recovery compensate for unsplit `TJ` runs, and they apply rules written for specific documents to every document.

## Evidence labels

| Label | Meaning |
|---|---|
| **Verified** | Reproduced or read directly during final verification |
| **Reviewer-run** | Reproduced by a review pass with a synthetic test or probe, but not re-run during final verification |
| **Read** | Confirmed by reading code only |

Most synthetic repros show that the behaviour exists, not how often it occurs on real documents.

## Baseline after corrections

Mean per doc. "Corrected" means the gold fixes below, with duplicates and R009 removed (17 docs, 15 with cell scores).

| Scenario | Cell F1 | Shape exact | Detection count F1 |
|---|--:|--:|--:|
| Published goldens, core 15 | 0.706 | 0.667 | 1.000 |
| Corrected goldens | 0.710 | 0.733 | 0.941 |
| **Corrected goldens + false-positive scorer fix** | **0.655** | **0.733** | **0.941** |
| Same, with the `TJ` split spike | 0.713 | 0.733 | 0.941 |

- **Detection falls** because R008's false table is now counted as an error.
- **Not yet included:** optimal table assignment (it lifted census from 0.004 to 0.421 under the old scoring), penalties for output outside the gold grid, and any fix for R009.
- **Detection IoU** reports 1.000, but only on docs with a gold bbox. Of the core 15, 31, 32, R003, R010, 42 and 45 have no bbox and are not measured.

## Goldens

**How they were checked:** every unique page was rendered and read by eye, except 33, which passed the text checks and is byte-identical to R017. Every gold row was also compared against the PDF's x-ordered text line, and gold characters were checked against the page's character counts.

### Structure goldens (25)

| Gold | Verdict | Problem |
|---|---|---|
| `31_real_background_checks` | **Wrong** | See below |
| `32_real_census_table324` | **Wrong** | See below |
| `42_real_insurance_italian` | **Wrong** | A cell contains the literal text `[nested table → expected_tables[1]]`, which no extractor can output |
| `R008_cdc_mmwr_sample` | **Wrong** | Page 0 has no table; gold has a 47x2 table built from prose |
| `R009_sec_10q_sample` | **Wrong** | Page 0 is form instructions; gold has 3 tables. At most the OMB box is table-like |
| `R016_tabula_12s0324` | **Wrong** | Same PDF as census, with contradictory packed cells; the census gold's own notes call that lattice output a failure |
| `R017`, `R019`, `R021`, `R022` | Redundant | Byte-identical PDFs to 33, 35, 36, 37, with the same golds after normalization. They double-count |
| `37_real_liabilities_superscript` | Correct, with a policy question | `24.91²` is stored as `24.912`, which reads as a different number |
| `43_real_row_span_gmc` | Correct | Wrapped and spanned cells checked by eye |
| `R010_bea_nipa_highlights` | Correct, minor | Spanned `2020` sits in column 7, not its first column 5 |
| `30`, `33`, `34`, `35`, `36`, `44`, `45`, `R003`, `R018` | Correct | Rows match the PDF, apart from wrapped header rows checked by eye |
| `R005_census_acs_sample` | Correct | Title page, 0 tables |
| `70`, `71` (synthetic) | Not scored | Generator truth, tracking only; not in the scored manifest |

**Doc 31 is marked `human_confirmed`, yet has several errors:**

| Error | Detail |
|---|---|
| Wrong value | Grand total is `2,236,547`; the page says `2,236,457` |
| Invented values | `0` in both Rentals columns on 55 rows; the page leaves them blank |
| Fake row | Footnote stored as row 58, padded with 23 invented `0` cells |
| Non-page headers | `Pre-Pawn Handgun` where the page has `Handgun` under a `Pre-Pawn` banner, and banners repeated across columns |
| Normalized values | `98,452` where the page prints `98 452` (harmless, the scorer strips separators) |

The fake row is why the parser was charged with a shape miss: it gives 58x25, which is correct once that row goes. The parser's row 0 is still wrong, though: it contains the page title and loses the banner row.

**Doc 32 is marked `human_confirmed` and "perfect", yet has errors:**

| Error | Detail |
|---|---|
| Wrong character | 14 cells use `-` where the page has `–`; the scorer treats these as different |
| Truncated labels | `manslaughter` and `children`, where the page has `Murder and nonnegligent manslaughter` and `Offenses against the family and children` |

### Count goldens (36)

- **Wrong:** `R008` (1, should be 0) and `R009` (3, should be 0 or 1).
- **Tool-derived:** `R016`'s note says "Camelot lattice finds 2 tables". The value is right, but the source isn't a human.
- **Provenance:** 28 files labelled `human_count_from_layout_review` carry timestamps from one minute, and 4 more `human_count_prose_chrome` from the next, which suggests a batch stamp. R008 and R009 show that label can't be trusted.
- **Zero-table pages:** by eye, `39`, `40`, `R005` and `R006` are clearly 0. See the policy question below for the forms and notices.

### Why these errors got through

- **`status: reviewed` isn't evidence.** 7 goldens are `automated_promote_phase2`. The promotion code isn't in the repo, and the peer builder's policy says never to auto-promote.
- **Validators check labels, not content.** `validate_structure_gold.py` and `check_g1_golds_reviewed.py` never compare a gold with its PDF, and neither runs in CI.
- **Peers can score against their own output.** The generating tool gets exactly 1.000 on R008, R009 and R016.

### Decisions needed

| Question | Examples | Suggested |
|---|---|---|
| Are forms and ruled key-value boxes tables? | Schedule D, 1040, NIST notice, OMB box | Forms: not tables. Key-value boxes: decide, then apply everywhere |
| Where does spanned text go? | Three different conventions today | First covered cell, others blank |
| Are wrapped headers one row or several? | One in lattice golds, several in doc 37 | One logical row |
| How is a footnote mark stored? | `24.91²` | Value and mark kept separate, or stripped, so numbers stay correct |
| Should an outer cell include a nested table's text? | Doc 42 | Exclude it |

## Benchmark and gates

| # | Severity | Finding | Location | Status |
|---|---|---|---|---|
| B1 | High | Wrong cell text never counts as a false positive, so precision is nearly meaningless. Spanning: reported precision 1.000, real 0.300 | `metriclib/tables.py:122-129` | Verified |
| B2 | High | Predicted content outside the gold grid, and unmatched tables, cost no cell score. R003's extra column still scores 1.000 | `tables.py:100-105,239-241` | Verified (R003) |
| B3 | High | The scored path skips default output, so scrub, stitch and ordering bugs can't lower any score | `run_real_structure.py:8` | Verified |
| B4 | High | The owned gate has no coverage check: 21 of 23 docs failing still printed `n_core=15`, cell 0.972, exit 0 | `check_phase_gates.py:296-336` | Reviewer-run |
| B5 | High | Discipline rates exclude failed docs, and `--strict` with `/usr/bin/false` exits 0 | `run_detect_discipline.py:213-242` | Reviewer-run |
| B6 | Medium | Gate ignores results provenance; preset `full`, a 2020 date and a missing binary all pass | `check_phase_gates.py:770,869` | Reviewer-run |
| B7 | Medium | No test covers cell scoring or a gate failure, which is how B1 survived | `benchmark/scripts/test_*.py` | Reviewer-grep |
| B8 | Medium | IoU drops gold without a bbox, and a doc with zero predictions leaves the mean rather than scoring 0 | `run_real_structure.py:267-279` | Reviewer-run |
| B9 | Medium | `assert_no_icdar` misses `eu-001-str.xml`-style names and doesn't scan `benchmark/results`, where ICDAR per-doc analysis is committed | `assert_no_icdar.py:16-28` | Reviewer-run |
| B10 | Low | Soft numeric match treats `100%` and `$100`, or `1,5` and `15`, as equal | `tables.py:91` | Reviewer-run |
| B11 | Low | `micro_*` metrics are per-doc means; peers get free F1 on some skipped docs | `run_real_structure.py:297`, `run_accuracy_benchmark.py:661` | Reviewer-run |
| B12 | Low | Rust tests assert little: `>=2` tables passes when gold is 2, and raster tests accept about 75% of the true shape | `phase14_multitable.rs`, `phase15_census.rs`, `raster_image_table.rs` | Read |

Fixing B1 changes the meaning of the g2 floors, so they must be re-baselined in the same change.

**No held-out data:** the documents used as gates also motivated engine rules (see "Corpus-fitted rules"). Owned scores can't show how well the engine generalizes until a held-out set exists.

## Code: silent data loss

These are the highest-priority code bugs. Nearly all are small changes.

| # | Finding | Location | Repro | Status |
|---|---|---|---|---|
| D1 | **Document scrub deletes numeric tables.** Above 8 tables per document, `is_ascii_hexdigit` makes decimals look like hex | `form.rs:20,61,202` | R003: 174 to 0 | Verified |
| D2 | **Same scrub caps output at 8 and scrambles order.** `max_logical_tables` (default 32) can never take effect | `form.rs:35,43-49` | R005 pages `[67,144,161,...]` | Code verified; run by reviewer |
| D3 | **K26 "rejoin" deletes tables.** Merged stacks emit only one source | `router/mod.rs:186-206`, `engine_v2.rs:100-113` | 6x4 above 8x6 at 12pt: only the 8x6 | Merge code verified; run by reviewer |
| D4 | **Stitch merges unrelated tables** on adjacent pages, bypassing the header check | `stitch.rs:263-272` | `Employee` header became a data row | Reviewer-run |
| D5 | **False gutter drops real columns.** The comment says the gutter is false, yet only the larger side is kept | `split.rs:14-31` | 8x8 became 8x5 and lost its labels | Reviewer-run |
| D6 | **Small lattices die if any wide table is on the page,** with no overlap check | `prefer.rs:120-132` | 3x2 dropped because of a distant 5x5 | Reviewer-run |
| D7 | **Caption stripping deletes rows,** by substring | `network/build.rs:416-435` | `Stable fund` matches `table ` | Code verified; run by reviewer |
| D8 | **Trailing totals are deleted,** with a comment citing gold | `builders/ruled/cells.rs:480,584-649` | `Total||150` removed | Reviewer-run |
| D9 | **One keyword vetoes a whole table** | `classify.rs:179-184`, `form.rs:329-336` | One `Internal Revenue` row: 0 tables | Reviewer-run |
| D10 | **Wrapped and section rows vanish** in network tables | `network/mod.rs:78,111`, `build.rs:119-121` | 9 rows became 6 | Reviewer-run |
| D11 | **Colspan redistribution drops tokens** | `cells.rs:35,47-53`, `emit.rs:143-153` | `12 34 56` keeps `12` | Reviewer-run |
| D12 | **A 40x40 image changes lattice thresholds** for the whole page | `raster/mod.rs:62`, `ruled/mod.rs:78` | Blank image: 5x2 became 5x3 | Reviewer-run |
| D13 | **Exterior columns fuse side-by-side tables** | `densify.rs:260-269` | Each table contains the other's text | Reviewer-run |
| D14 | **`max_tables_per_page=12` cuts by position,** no warning | `engine_v2.rs:77` | 14 tables became 12 | Reviewer-run |

## Code: wrong values

| # | Finding | Repro | Location | Status |
|---|---|---|---|---|
| V1 | Labels split into columns | `Route 66` to `Route\|66`, `12 Jan 2024` to `12\|Jan\|2024` | `cells.rs:84,464` | Reviewer-run |
| V2 | Glued numerics corrupted | `Acme48.11-3.2640.45` to `48.11\|-\|3.26\|40.45` | `glued.rs:364-413` | Reviewer-run |
| V3 | Tokenizer rewrites content | `1,000,000-2,000,000` gains a fake negative; `1. 200` becomes `1.200` | `cells.rs:250-403` | Reviewer-run |
| V4 | CamelCase split on every row | `McDonald` to `Mc\|Donald`, `PayPal` to `Pay\|Pal` | `build.rs:410`, `glued.rs:514` | Reviewer-run |
| V5 | Text-derived lines raise `edge_score` | Invented rules count as real edges | `ruled/mod.rs:485-536` | Read |

## Parse stack

The operator maths is sound: Td/TD/T*/Tm, CTM and Form Matrix order, and rotation matrices all checked out. The weakness is the font layer.

| # | Severity | Finding | Location | Status |
|---|---|---|---|---|
| P1 | High | **Fonts aren't scoped to forms.** Root cause of R003's `偡来`; `/F0_0` misses, then ASCII decodes through a random Type0 font. Every page's footer is affected | `extract.rs:46`, `form_resolve.rs:91`, `vm/text.rs:18` | Determinism fix verified; diagnosis by reviewer |
| P2 | High | **WinAnsi 0x80-0x9F is unmapped,** so curly quotes and dashes become `�`. R002: `Treasury�Internal`, `spouse�s` | `encodings.rs:107-112` | Verified |
| P3 | High | **`TJ` gaps don't split runs** (known; see assessment) | `vm/text.rs:112-118` | Verified |
| P4 | High | **Indirect font values are ignored:** `/Widths`, `/W`, `/DescendantFonts`. Text geometry is then wrong | `font_load.rs:57,92,100` | Reviewer-run |
| P5 | High | **bfrange array handling loses mappings,** and ligature destinations keep only the first unit. R010: `the��dvance` | `tounicode.rs:196-231` | Reviewer-run |
| P6 | High | **Inline images are tokenized as content,** which can swallow later text or inject fake text | `lexer.rs:78`, `vm/mod.rs` | Reviewer-run |
| P7 | Medium | **Curves don't move the current point,** so rules after rounded corners are lost or invented | `vm/mod.rs:651-655` | Reviewer-run |
| P8 | Medium | **Standard-14 fonts without Widths get a flat 500;** a width of 0 is treated as missing | `fonts/lib.rs:97,144` | Reviewer-run |
| P9 | Medium | **Fonts are re-charged per page.** Once the budget is spent, ToUnicode is dropped with no error | `extract.rs:47`, `font_load.rs:266` | Reviewer-run |
| P10 | Medium | **Tc and Tw aren't scaled by Th** | `vm/text.rs:85,160` | Reviewer-run |
| P11 | Medium | **Indirect `/Kids`, `/MediaBox`, `/Filter` and direct font dicts are mishandled** | `page_tree.rs`, `filters.rs`, `core/lib.rs` | Reviewer-run |
| P12 | Medium | **XObject soft match** uses `ends_with` over HashMap order, so `/Im1` can resolve to `/AIm1` | `form_resolve.rs:36` | Reviewer-run |

Reviewers found no font-name or producer special-casing in non-test code. The problem there is silent fallback.

## Security: untrusted PDFs

Run through the CLI with default `--tables`, with a 3 s limit on each file.

| # | Input | Result | Location | Status |
|---|---|---|---|---|
| S1 | `/Contents` cycle | Stack overflow abort | `core/lib.rs:255-293` | Verified |
| S2 | Negative or huge predictor `/Columns` | Abort | `filters.rs:127-136` | Verified |
| S3 | Form resource cycle | Stack overflow abort | `objects.rs:167`, `raster_images.rs:109` | Verified |
| S4 | Non-UTF-8 hex in ToUnicode | Panic, rc=101 | `tounicode.rs:112` | Verified |
| S5 | Deeply nested arrays | Stack overflow abort (in the lopdf dependency) | `core/lib.rs:49` | Verified |
| S6 | Page tree DAG | Still running at 3 s; reviewer saw 2.2 GB in 8 s | `page_tree.rs:189` | Verified (timeout) |
| S7 | Outline `/Next` cycle | Still running at 3 s; reviewer saw 4 GB in 6 s | `objects.rs:416` | Verified (timeout) |
| S8 | Decompression bomb | Reviewer saw 523 MB before rejection; the limit is checked after allocation | `filters.rs:88-93` | Reviewer-run |
| S9 | ToUnicode with an unsupported filter | Ungoverned inflate, 682 MB | `font_load.rs:269-287` | Reviewer-run |
| S10 | Image dimensions overflow | Panic, rc=101 | `raster_images.rs:138`, `morph.rs:718` | Reviewer-run |
| S11 | 100 MB of `[` in a content stream | 3.76 GB | `lexer.rs:31-135` | Reviewer-run |
| S12 | 50k `Tj` with a large CMap | 39 s; font deep-cloned per operator | `vm/text.rs:10` | Reviewer-run |
| S13 | Render fan-out | No page cap; temp files can collide across documents | `render.rs:31`, `external_cli.rs:78-110` | Read |

The inventory lists the governor as largely fixed (A2.13, A2.23). That understates these gaps. There is also no `catch_unwind`, so one bad file ends the host process.

## Corpus-fitted rules

Source in `pdfparser-tables` contains document names: `NIPA` (21 lines), `IRS` (10), `ICDAR` (9), `RBI` (9), `census` (8), `gold` (8), `campaign donors` (5), `liabilities` (5), `NIST` (5). A comment naming a document doesn't prove a rule is wrong, but these rules run on every document.

| Rule | Location | Fitted to |
|---|---|---|
| Literal header compounds such as `NSSFWMA`, `MarketLoans` | `glued.rs:500-508` | RBI liabilities |
| Caption keywords `billion`, `contd`, backtick rupee | `build.rs:416-435` | RBI |
| "Multi-col glued" gates, line-number parsing, column-1 section headers | `glued.rs`, `build.rs:280,320`, `page.rs:270` | BEA NIPA |
| Em cuts at 1.02, 1.05, 1.08 and 1.1 | `densify.rs:910-1048` | Census, BEA, NICS |
| Shape gates such as cols>=14 rows>=10, and "56x7" | `page.rs:199-236`, `classify.rs:111` | Campaign donors |
| Tax and notice phrases, `1.`/`2.` as notice metadata | `classify.rs:179-310`, `form.rs:329` | IRS, NIST |
| Prune below 45% area on 3+ streams | `engine_v2.rs:168,359` | Comments say "ICDAR shred" |
| Footer totals removal: "product/gold want the items body only" | `cells.rs:480` | Gold files |
| Placeholder rows so "row topology matches gold" | `glued.rs:76` | Gold files |

**ICDAR policy:** comments suggest ICDAR failures influenced rules, despite the "never a tuning target" policy. That is comment evidence only; commits were not traced.

**Workarounds for `TJ`:** a review pass mapped code likely to shrink once runs are split at the source. It includes the wide-run split in `geom.rs:132-219`, redistribution in `cells.rs`, `multi_number_left_fracs` in `densify.rs`, and much of `network/glued.rs`. Remove these only after the split lands, against a before/after comparison. Not every glued page is confirmed to come from `TJ`, so some token logic may need to stay.

## Over-engineering

All confirmed by grep during review.

| Category | Items |
|---|---|
| Dead types | `TableMethod::DenseNumeric`, `SuperscriptRecovered`, `Structure`; `RegionKind::Residual`; `VmWarning::ClipAabbOnly`, `IgnoredOperator`; `ToUnicodeParseError` |
| Dead functions | `interpret_text`, `tables_available`, `stamp_vector_rules_into_gray`, `detect_line_segments`, `TableDetector::name()` |
| Unreachable branches | `page.rs:137-140`, `prefer.rs:152-162`, `engine_v2.rs:393-402`, `stream.rs:373-384` |
| Knobs nothing uses | `min_structure_score_emit`, `allow_text_densify` (tests only), `advanced.lattice_overdense_h_factor`, `max_logical_tables` |
| Redundant presets | `Full` is the same as `Auto`; `EngineV2` adds only a diagnostic note |
| Hand-copied config | `TableTuning` has 32 keys repeated across struct, key list and get/set, and 5 documented defaults no longer match the code |
| Duplicated logic | Glyph loop in `vm/text.rs` (twice), XObject walkers (3 copies), median font size (5 copies), y-banding (3 copies), `CellStats` re-derived with different definitions |
| Possibly dead scripts | 7 benchmark scripts with no references, including `run_table_extractor_bakeoff.py` and `assess_phase_progress.py` |

The architecture is also layered: lattice, hybrid and network run on every page, then up to three recovery re-runs, then filters, then document-level scrub. Several stages repeat the same checks, and the after-form pass can re-add tables the form filter just removed, without re-checking them (`page.rs:270-301`).

## Recommended order

**Track A: measurement (do first)**

1. **Goldens.** Decide the policy questions, correct the six wrong goldens, remove the duplicates, and record real provenance.
2. **Gold validation.** Compare gold text against the PDF, and check shape and count fields. Run it in CI.
3. **Scorer and gates.** Fix B1 to B8 with tests that prove a gate can fail, add optimal assignment, and add an eval of default output.
4. **Re-baseline** on a recorded commit and machine.

**Track B: robustness (can run in parallel)**

5. **Crash fixes,** S1 to S11: cycle guards, checked allocation and arithmetic, and streaming limits. Add a small fuzz corpus.

**Track C: correctness (after step 4, so the effect can be measured)**

6. **Data loss,** D1 to D8, starting with the scrub.
7. **Text foundation,** P1, P2, P4 and P5. These change text that later steps depend on, so they should precede the split.
8. **`TJ` split,** opt-in first, then a default flip after dump-compare, resolving the doc 37 and R018 regressions.
9. **Cleanup.** Remove `TJ` workarounds and corpus-fitted rules one family at a time, then dead code.
10. **Held-out set.** Add new, independently labelled PDFs, ideally before step 9, so removals are judged on documents the rules weren't fitted to.

Steps 1 to 4 are the next work. Every later number depends on them, and step 1 needs decisions from a person.

## Scope and limits

- **Not audited:** synthetic ground truth under `benchmark/ground_truth`, and multi-page gold coverage, which doesn't exist yet.
- **Not reproduced during final verification:** rows marked Reviewer-run. Each has a repro in the review's scratch area, but that area is temporary.
- **Doc 31 review note:** visual checks of dense tables were backed by text-layer checks, not a cell-by-cell read of every number. More value errors could remain in golds typed from vision, though row text matched the PDF elsewhere.
