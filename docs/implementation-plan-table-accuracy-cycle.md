# Implementation Plan: Table Accuracy Cycle

| Field | Value |
|---|---|
| **Status** | Active. TA-0 and TA-1 complete on 2026-12-11. TA-2 complete on 2026-12-12: new baseline `g4_baseline`, mean cell F1 0.651. TA-3 complete on 2026-12-12: no crash, hang or unbounded allocation in the robustness corpus, output unchanged. TA-4 can start |
| **Date** | 2026-12-10; TA-0 and TA-1 closed 2026-12-11; TA-2 and TA-3 closed 2026-12-12 |
| **Base commit** | `511bfef` (`main`) at the start of the cycle; TA-0 and TA-1 merged as `028265e` |
| **Scope** | Goldens, validation, benchmark and gate fixes, crash hardening, data-loss fixes, font fixes, `TJ` split, cleanup, accuracy improvements |
| **Evidence** | [`library-review-2026-12-10.md`](library-review-2026-12-10.md), [`table-accuracy-assessment-2026-12-10.md`](table-accuracy-assessment-2026-12-10.md) |
| **Gate board** | [`STATUS.md`](STATUS.md) stays the only place for gate PASS/FAIL |

This is the source of truth for **what to work on next and how to know it's done**. It replaces the ordering in [`design-zero-regression-hardening.md`](design-zero-regression-hardening.md) and [`implementation-plan-v3-gated.md`](implementation-plan-v3-gated.md) for this cycle. Section 10 maps their open items into this plan. Those documents stay as design references.

## 1. How to use this document

### Tracking work

- Tick an item in the same PR that completes it, and put its ID in the PR title, for example `fix(bench): count wrong text as FP (MET-1)`.
- A phase is done only when every item is ticked or explicitly deferred, and **all** of its exit criteria are met. Record it in the completion log (section 12) and update `STATUS.md`.
- To defer or drop an item, leave it unticked and add `Deferred: <reason>, <date>` beneath it.
- Add newly found issues to the right phase with a new ID. Don't renumber existing IDs.

### Item format

```text
- [ ] **ID** [effort] Description. `files`. [source] Done when: ...
```

| Effort | Meaning |
|---|---|
| **S** | Up to half a day |
| **M** | Half a day to 3 days |
| **L** | 3 to 10 days |
| **XL** | More than 2 weeks; split it before starting |

Effort figures are estimates for one engineer who knows the codebase. Within each phase, items are ordered from quickest to largest unless a dependency requires otherwise.

File names are shortened where unambiguous. `form.rs`, `cells.rs`, `glued.rs`, `page.rs`, `classify.rs`, `prefer.rs`, `densify.rs`, `stitch.rs`, and `engine_v2.rs` are under `crates/pdfparser-tables/src/`; `vm/`, `lexer.rs`, and `fonts/` are in the `pdfparser-content` and `pdfparser-fonts` crates; `core/` is `pdfparser-core`; `extract.rs`, `font_load.rs`, `form_resolve.rs`, and `raster_images.rs` are in `crates/pdfparser/src/`. Line numbers are from `511bfef` and will drift. Search by function name if one doesn't match.

`[source]` refers to the IDs in the review (`B`, `D`, `V`, `P`, `S`), the assessment (`M`, `Q`), or the hardening inventory (`A`). **Rev** means a finding reported by a review pass but not listed in the summary tables of the review doc.

### Rules for every PR

1. **One concern per PR.** Don't mix a scorer change with an engine change, because neither result could then be interpreted.
2. **No document-specific logic.** No document names, ids, or row and column counts in engine code. Derive thresholds from page geometry or font size.
3. **Don't tune on ICDAR.** ICDAR is an external report only; it is never a merge bar or tuning target.
4. **Never promote tool output to gold.** That includes pdfparser, peers, and vision tools, without a person checking against the PDF.
5. **Never edit gold to raise a score.** Every gold change needs a reason based on what the PDF shows.
6. **Behaviour changes report their effect.** After TA-2, every engine PR includes the per-document before and after table from the benchmark.
7. **"No behaviour change" must be proven.** Claims need `compare_table_dumps.py` output showing identical results.
8. **Every bug fix adds a test** that fails before the fix.

### Naming: TA phases

This plan's phases are named **TA-0 to TA-10** ("Table Accuracy"). The plain phrase "Phase 3" is ambiguous here, because the repo has older, unrelated numbering (section 13). If a command, flag, or file says only "phase", it isn't from this plan.

### Validation

**Find your change in this table and run that command.** Every check is named for what it checks, never for a phase number.

| You changed | Run | What it does |
|---|---|---|
| Anything | `validate.py pr` | `cargo fmt`, `clippy`, `test`, Python unit tests, `assert_no_icdar`, gold validators |
| Code that can change output | `validate.py output` | Build, run owned suites live, check floors, print per-document changes |
| Code that must not change output | `validate.py identical` | Compare dumps with the current baseline |
| Parsing or anything order-related | `validate.py stable` | Repeat extraction on the corpus and compare full output |
| Malformed-input handling | `validate.py robustness` | Crash corpus outcomes against `MANIFEST.json` |
| Finishing a TA phase | `validate.py exit ta-N` | Automated exit criteria for TA-N, and a list of the manual ones |

All commands are `python3 benchmark/scripts/validate.py ...`. They write results to `target/validate/<timestamp>-<command>/`, and fail if a file in the repo changes. The exception is `identical --update-baseline`, which deliberately rewrites the baseline.

**Timing:** with a renderer such as poppler installed, Auto calls it on many pages, so `output` takes about 4 minutes and `stable` several minutes more. Without one, `output` takes under a minute. Scores are the same either way. `exit ta-N` reports RESULT: INCOMPLETE while any criterion isn't automated yet, and never passes in that state.

`check_phase_gates.py --phase N` is retired: it exits 2 and prints the replacement. See section 13.

## 2. Starting point

These figures were measured on `511bfef`, with `cargo test` at 280 passing. Means are per document.

| Measure | Value | Note |
|---|--:|---|
| Core cell F1, old goldens | 0.706 | Docs claim 0.770; not reproducible |
| Cell F1, corrected goldens (TA-1) | **0.679** | Current scorer; 15 docs with cell scores. 0.612 after doc 33 gained 2 tables at GLD-16 sign-off |
| Cell F1, corrected goldens and false-positive fix | About 0.63 | Estimate: 0.655 measured before DEC-3 changed doc 37. TA-2 measures it |
| Shape exact, corrected goldens | 0.733 | 0.667 on the old goldens |
| Detection count F1, corrected goldens | 0.889 | R008 and R009 false positives now visible (DEC-1); 18 docs |
| Discipline exact count | 0.92 | 23 of 25 unique PDFs; R008 and R009 are real false positives |
| Detection IoU, core | 0.967 | Now measured on all 15 core docs, up from 9 |
| FP strict zero rate | 1.000 | 7 unique PDFs; first page only |
| Default output tables vs page tables, 18 unique docs | 43 vs 336 | Includes legitimate stitching; R003 is 174 to 0 |
| Crash corpus, 55 PDFs, 3 s limit | 39 exit 0, 8 aborts, 2 panics, 4 hangs, 2 refusals | Excludes the large bomb and token files. Exit 0 can still mean wrong output on font test files |
| Non-deterministic docs, full output, 247 PDFs | 0 | After FNT-1 and FNT-30. Before them: R003, R007, R008, R010, doc 40 and doc 41 varied, in more than one corpus copy |
| Fast latency p95 | 67 ms | Freeze budget ~725 ms; local macOS |
| ICDAR F1 / TEDS / row / col (report only) | 0.834 / 0.464 / 0.503 / 0.517 | Camelot auto 0.864 / 0.786 / 0.564 / 0.792 |

`TJ` spike on corrected goldens with the false-positive fix: cell F1 0.713. Schools went 0.142 to 0.955 and spanning 0.300 to 0.977, but liabilities fell 0.734 to 0.202 and R018 fell 0.990 to 0.778.

The July figures in the README (0.770 core, 0.656 full) can't be reproduced, even with the July engine. Installing poppler didn't change any score. Don't use them as a target or a floor.

## 3. Phase overview

| TA phase | Goal | Effort | Can start after | Headline exit |
|---|---|---|---|---|
| **0** | Decisions and setup | 1 day | Now | Decisions recorded; crash files saved |
| **1** | Correct goldens, add validation | 3-5 days | 0 | Validator clean, no duplicates |
| **2** | Honest scorer and gates; new baseline | 5-8 days | 1 | Gates proven to fail; new freeze |
| **3** | Crash and resource hardening | 5-8 days | 0 (parallel) | Crash corpus: no aborts, panics or hangs |
| **4** | Stop silent data loss | 6-10 days | 2 | R003 default output has tables; no silent drops |
| **5** | Font and text foundation | 6-10 days | 2 | R003 and R002 text correct; deterministic |
| **6** | `TJ` run segmentation | 6-10 days | 5 | Schools, spanning at or above 0.90; no doc regresses |
| **7** | Held-out and multi-page data | 6-12 days | 1 | Held-out baseline recorded |
| **8** | Remove workarounds, fitted rules, dead code | 10-20 days | 6, 7 | Rules removed without held-out regression |
| **9** | Accuracy improvements | 4-8 weeks | 6, 7 | Shape and cell targets met |
| **10** | Architecture (exclusive-first) | 3-6 weeks | 8, 9 | Optional; flip only if behaviour holds |

**Size:** 264 checklist items, of which 126 are small and 113 medium. As a rough estimate, TA-0 to TA-8 take about 3 months for one engineer, less where tracks run in parallel. TA-9 adds 1 to 2 months. TA-10 is optional. Item IDs are prefixed by area; `CHK-n` items are gate fixes, unrelated to the `GATE-n` labels in `STATUS.md`.

```text
 TA-0  decisions + setup
    |
    +---------------------------+
    |                           |
 TA-1  goldens            TA-3  crash hardening (parallel)
    |
 TA-2  scorer + gates --> NEW BASELINE
    |
    +---------------+-----------------+
    |               |                 |
 TA-4         TA-5           TA-7
 data loss       fonts + text      held-out data (labelling can
    |               |              start any time after TA-1)
    |            TA-6  TJ split    |
    |               |                 |
    +-------+-------+-----------------+
            |
         TA-8  remove workarounds + fitted rules
            |
         TA-9  accuracy improvements
            |
         TA-10 architecture (optional)
```

**Why not simply fix the engine first?** Every engine result depends on the goldens and scorer. If TA-4 or 6 were judged by today's benchmark, wrong text would cost no precision, and `R008` would count as correct. TA-1 and TA-2 are small and make all later numbers trustworthy.

## 4. Quick wins

The quickest high-value items, in suggested order. Each is detailed in its phase. Those marked "any time" don't depend on the new baseline. The others should land once it exists, so their effect can be measured.

| # | ID | Effort | What | Value | When |
|---|---|---|---|---|---|
| 0 | VLD-2, VLD-3 | S each | Retire old `--phase` commands | Removes the main source of confusion, and CI won't break at GLD-8 | **Done** |
| 1 | MET-0 | S | Add the missing `normalize_cell` import | `regression` suite runs again | Any time |
| 1a | CHK-14 | S | Fix 3 clippy errors on stable 1.100 | Standard validation can pass | **Done** |
| 2 | FNT-1, FNT-30 | S, M | Deterministic font fallback, correct object revisions | Stable output | **Done** |
| 3 | GLD-1 to GLD-6 | S each | Fix doc 31, census, 42, R008, R009, R016 | Correct goldens | TA-1 |
| 4 | MET-1 | S | Count wrong text as a false positive | Honest precision | TA-2 |
| 5 | SEC-1 | S | Fix the ToUnicode panic | Removes a crash | Any time |
| 6 | SEC-2, SEC-3, SEC-5 | S each | Cycle guards for Contents, forms, outline | Remove aborts and hangs | Any time |
| 7 | SEC-4 | S | Validate predictor values | Removes an abort | Any time |
| 8 | SEC-6 | S | Checked image dimensions | Removes a panic | Any time |
| 9 | LOSS-1 | S | Fix decimal-as-hex in the scrub | R003 stops returning 0 tables | After baseline |
| 10 | LOSS-2 | S | Remove the 8-table cap and restore order | Default output keeps tables | After baseline |
| 11 | LOSS-3 | S | Keep a table on a false gutter | Stops losing row labels | After baseline |
| 12 | LOSS-4 | S | Add an overlap check to the small-lattice demotion | Stops losing small tables | After baseline |
| 13 | LOSS-5 | S | Stop substring caption deletion | Stops deleting data rows | After baseline |
| 14 | FNT-2 | S | Map WinAnsi 0x80-0x9F | Fixes `�` for quotes and dashes | After baseline |
| 15 | FNT-3 | S | Resolve indirect `/Widths`, `/W`, `/DescendantFonts` | Correct geometry | After baseline |
| 16 | CHK-1, CHK-2 | S each | Coverage checks in the gates | Gates can fail on missing docs | TA-2 |
| 17 | DEAD-1 | S | Remove dead types and functions | Less code to reason about | Any time, dump-identical |

## 5. TA-0: Decisions and setup

**Goal:** remove blockers and protect what would otherwise be lost.

### Decisions

All answered by the project owner on 2026-12-10. Each took the recommendation.

- [x] **DEC-1** Are forms and ruled key-value boxes tables? **Decided:** forms (1040, Schedule C, D) are not tables; ruled key-value boxes (OMB box, NIST notice) are not tables unless they have a header row. R009 becomes 0 tables, since the OMB box has a title but no header row. R020, 38, 41, R001, R002 and R007 stay at 0.
- [x] **DEC-2** Spanned text placement. **Decided:** text in the first covered cell, others blank.
- [x] **DEC-3** Wrapped headers. **Decided:** one logical row with text joined by a space.
- [x] **DEC-4** Footnote marks. **Decided:** strip superscript marks from numeric cells in gold, and add a metric-free `notes` field for the mark. `24.91²` scores as `24.91`.
- [x] **DEC-5** Nested tables. **Decided:** the outer cell excludes the inner table's text, which belongs only to the inner table. Engine change tracked as ACC-14.
- [x] **DEC-6** Permission to overwrite `human_confirmed` goldens where the PDF contradicts them (docs 31 and 32). **Decided:** yes, with a side-by-side in the PR.
- [x] **DEC-7** Typographic dashes. **Decided:** goldens stay faithful to the page, and the scorer treats `-`, `–`, `—`, `−` as equal (MET-4).
- [x] **DEC-8** Do totals rows count as table rows? **Decided:** yes. The extractor shouldn't delete content the PDF contains. Affects LOSS-10.
- [x] **DEC-9** Scrub behaviour on documents with many tables. **Decided:** the scrub only removes tables with positive evidence against them, never to reach a count.

### Setup

- [x] **SET-1** [S] Revert the modified `real_structure_latest.json` in the working tree, since its score came from uncorrected goldens. Done 2026-12-10. It can be regenerated with `run_real_structure.py`.
- [x] **SET-2** [S] Commit this plan, the review, and the assessment, and merge to `main`. Done when: merged to `main`.
  Deferred: by owner's choice, all TA-0 changes stay local and uncommitted until the owner publishes them at the end of the session, 2026-12-10.
  Published 2026-12-11: TA-0 and TA-1 are one commit, `11dd059`, on branch `ta-0-1-goldens-validation`, in [PR #56](https://github.com/gauticse2015/pdfparser/pull/56) against `main`. All 8 CI checks pass. Merged to `main` as `028265e` on 2026-12-11.
- [x] **SET-3** [S] Save the crash files and review code from temporary storage. Done 2026-12-10:
  - `benchmark/corpus/robustness/`: 58 PDFs (55 `default`, 3 `stress`), generators, and reviewer repros. **Local only and gitignored,** following the disclosure decision below.
  - `MANIFEST.json` (SHA-256 and baseline outcome per file) and `README.md`: tracked.
  - `benchmark/scripts/run_robustness_corpus.py`: reproduces the counts, and exits 2 when PDFs are missing.
  - `docs/spikes/`: the `TJ` spike patch, gold-correction preview, and analysis scripts.
- [x] **SET-4** [S] Create the environment record format used by every result file. Done 2026-12-10: `benchmark/real_track/schema/environment_record.md` and `benchmark/scripts/env_record.py`. Result runners adopt it in MET-13.
- [x] **SET-5** [S] Take a dump snapshot at `511bfef`. Done 2026-12-10: `benchmark/real_track/freezes/dump_511bfef_auto.json.gz`, with `dump_511bfef_auto.env.json`. `compare_table_dumps.py` now reads `.gz`.

### Disclosure decision

The repo is public, and `SECURITY.md` asks that exploitable issues not be disclosed publicly. Decided 2026-12-10: crash PDFs stay local until fixed, while docs stay public. **Each PDF is committed in the same PR as its fix.** The docs still describe the inputs in words, so don't delay TA-3 long after publishing.

### Exit criteria

- [x] All decisions have a recorded answer. See above.
- [x] Crash corpus saved and failure counts reproduce. Three runs of `run_robustness_corpus.py --check` gave 39 exit 0, 8 aborts, 2 panics, 4 hangs, 2 refusals. *Amended from "committed" by the disclosure decision.*
- [x] Working tree clean; plan on `main`. Merged in [PR #56](https://github.com/gauticse2015/pdfparser/pull/56) as `028265e`. `validate.py exit ta-0` passed on 2026-12-11: robustness, and the plan is on `origin/main`.

**Baseline note:** VLD-1 replaced this snapshot with `freezes/baseline_dump_auto.json.gz`, which includes the FNT-1 and FNT-30 changes. It was recorded from uncommitted sources, which the environment record shows. **After publishing, run `validate.py identical --update-baseline`** to re-record it from a clean commit. **Done 2026-12-11:** re-recorded at `028265e` with clean engine sources. The dump content is byte-identical; only its environment record changed.

## 6. TA-1: Golden corrections and validation

**Goal:** every gold reflects its PDF, and a machine can catch the next mistake.

**No engine or scorer changes in this phase**, apart from MET-0.

### Validation cleanup

Done first, because removing duplicates (GLD-8) would otherwise have failed `--phase 0` in CI. See section 13 for the reasoning.

- [x] **VLD-1** [M] Add `benchmark/scripts/validate.py` with `pr`, `output`, `identical`, `stable`, `robustness`, and `exit ta-N`. It should only call existing scripts and write under `target/validate/<timestamp>/`. Rename `test_phase0_tools.py` to `test_validation_tools.py`, and `run_fp_strict.py` gets `--out`. Done when: the section 1 table works from a clean checkout, and `git status` is unchanged after every command. `stable` and `exit` start small and grow as each TA phase adds its checks. Done 2026-12-10. The Rust half of `pr` is spelled out in CI, and `test_validation_tools.py` fails if the two differ. The owned gate gave byte-identical output before and after extraction.
- [x] **VLD-2** [S] Retire `check_phase_gates.py --phase 1` to `--phase 5` and `--with-icdar`. Delete `gate1` to `gate5`, and keep their thresholds documented in `implementation-plan-v3-gated.md` as history. Done when: `--phase N` exits 2 with a message pointing to `validate.py`. Done 2026-12-10.
- [x] **VLD-3** [S] Retire `--phase 0`, and remove it from `ci.yml` and `test_check_phase_gates.py`, which asserts CI keeps it. Keep what's useful: G0.4 failure-family tags move to the validators; G0.9 latency checks move to `test_latency_freeze.py`. Drop the rest: G0.1 to G0.3b become VAL and suite-size checks; G0.5 to G0.7 test frozen files; G0.8 duplicates `assert_no_icdar.py`. Done when: CI passes without it, and before GLD-8 lands. Done 2026-12-10. CI's Python job no longer calls it. The suite-size and tagging rules are now in `validate_structure_gold.py`, counting actual entries, and the nightly rules are in `test_latency_freeze.py`.
- [x] **VLD-4** [S] Rename the remaining script to `check_owned_gates.py`, with no `--owned-only` flag since that's its only job. Rename its test. Leave `check_phase_gates.py` as a shim that exits 2 with the new command, and delete the shim at the end of this cycle. Done when: CI uses the new name. Done 2026-12-10. The test is now `test_check_owned_gates.py`. Delete the shim at the end of this cycle.
- [x] **VLD-5** [M] Remove superseded scripts listed in section 13, and move `find_binary`, `try_build_release`, and `resolve_pdf` from `run_real_detect_smoke.py` into a shared `benchlib.py` first, because `run_detect_discipline.py` and `run_fp_strict.py` import them. Update `corpus/suites.json` and both benchmark READMEs. Done when: `validate.py output` still passes, and no reference to a removed script remains outside historical docs. Done 2026-12-10. Every document in the removed suites is also in a suite that stays.
  Follow-up 2026-12-11: removing `run_real_detect_smoke.py` also removed its 3 dry-run checks from `test_structure_track.py`, with no replacement. They now run against `run_detect_discipline.py --dry-run`, which also exercises the `benchlib.py` helpers.
- [x] **VLD-6** [S] Move retired result and freeze files listed in section 13 to `archive/` folders, with a README saying they're history. Update links in `STATUS.md` and the root README. Done when: `freezes/` and `results/` hold only live files. Done 2026-12-10.
- [x] **VLD-7** [S] Add a "Historical, not current" banner, pointing here, to `implementation-plan-v3-gated.md`, `phase-structure-gates.md`, `phase0-2-validation-report.md`, and `AUTONOMOUS_PROGRESS.md`. Add a note to `design-zero-regression-hardening.md` that its command blocks are replaced by section 1. Add the validation table to `CONTRIBUTING.md`. Done when: a reader of any old doc is sent here before running its commands. Done 2026-12-10.
- [x] **VLD-8** [S] Make `ci.yml` call the same checks as `validate.py pr`, so CI and local validation can't drift. Done when: one list of checks exists, and CI uses it. Done 2026-12-10. Checked on GitHub 2026-12-11 in [PR #56](https://github.com/gauticse2015/pdfparser/pull/56): the Python job ran the same `validate.py pr --only python` list, and all 8 CI checks passed.

### Corrections

- [x] **MET-0** [S] Add `from .text import normalize_cell` to `benchmark/scripts/metriclib/objects.py`. [M4] Done when: `run_accuracy_benchmark.py --suite regression --libs pdfparser` exits 0. Done 2026-12-10.
- [x] **GLD-1** [S] Correct `31_real_background_checks`. [M3] Done when all are true: Done 2026-12-10. The checker also proved the Rentals zeros, the total and the header text against the PDF. The fourth sub-item, a person comparing rows, is in GLD-16.
  - Total is `2,236,457`.
  - `0` removed from blank Rentals cells on state rows; Totals keeps its printed `0`s.
  - Footnote row 58 removed; shape is 58x25.
  - Header row 1 shows page text, such as `Handgun`, and banners follow DEC-2.
  - A person has compared each of the 58 rows to the page.
- [x] **GLD-2** [S] Correct `32_real_census_table324`. [M3] Done when: dashes follow DEC-7, labels read `Murder and nonnegligent manslaughter` and `Offenses against the family and children`, and every row of both tables has been compared to the page. Done 2026-12-10. A person comparing rows is in GLD-16.
- [x] **GLD-3** [S] Correct `42_real_insurance_italian`: remove the `[nested table → expected_tables[1]]` placeholder, following DEC-5. [Rev] Done when: no gold cell contains text absent from its page. Done 2026-12-10.
- [x] **GLD-4** [S] Correct `R008_cdc_mmwr_sample`, structure and count: 0 tables on page 0. [M3, M5] Done when: scoring shows the existing prediction as a false positive. Done 2026-12-10.
- [x] **GLD-5** [S] Correct `R009_sec_10q_sample`, structure and count, to 0 tables under DEC-1. [M3, M5] Done when: scoring shows the existing prediction as a false positive. Done 2026-12-10.
- [x] **GLD-6** [S] Remove `R016_tabula_12s0324` from structure and discipline suites as a duplicate of census. [M3, M6] Done when: no two suite entries share a PDF hash. Done 2026-12-10.
- [x] **GLD-7** [S] Remove `R017`, `R019`, `R021`, `R022` from the structure suite. [M6] Done when: 18 unique docs remain. Done 2026-12-10.
- [x] **GLD-8** [S] Remove duplicates from discipline (34 to 25) and FP strict (12 to 7). [M6] Done when: the counts are correct and gate minimums are updated to match (see GLD-15). Done 2026-12-10: 25 and 7 entries. Removed goldens are in `gold/archive/` and `gold/count/archive/`.
- [x] **GLD-9** [S] Apply DEC-2 to `R010`'s `2020`, `2021`, `2022`, `2023` span headers. [Rev] Done when: spanned text is in the first covered cell. Done 2026-12-10, including the `Seasonally adjusted` banner.
- [x] **GLD-10** [S] Apply DEC-4 to doc 37 (`24.912` becomes `24.91`) and to census labels such as `Stolen property 1`. [Rev] Done when: no gold numeric cell has a footnote mark merged in. Done 2026-12-10: doc 37, census, and R010, in `footnote_marks`.
- [x] **GLD-11** [S] Apply DEC-3 across doc 37 and any other gold with multi-row wrapped headers. [Rev] Done when: the convention is uniform. Done 2026-12-10. Only doc 37 needed it. **Effect:** doc 37 cell F1 falls 0.80 to 0.34, because the engine still splits these rows and strict scoring misaligns everything below. See TJ-5.
- [x] **GLD-12** [S] Fix or remove the stale legacy count in `benchmark/ground_truth/32_real_census_table324.json` (1 vs 2). [Rev] Done when: legacy truth and count gold agree, or the legacy file is marked unused. Done 2026-12-10: now 2. `regression` doesn't score this tier.
- [x] **GLD-13** [M] Add bboxes to the 6 core golds without one: 31, 32, R003, R010, 42, 45. [B8] Done when: every gold table in the suite has a bbox, checked against a rendered overlay. Done 2026-12-10. Derived from PDF text and rule positions, and checked on overlays; the method reproduced four existing bboxes at IoU 0.96 or better.
- [x] **GLD-14** [M] Rewrite provenance fields. Replace `reviewed`-by-stamp with `reviewer`, `method` (`pdf_visual`, `generator`, `peer_draft`), and `reviewed_at`. Mark anything not actually checked as `unverified`. [M3] Done when: all 25 structure and 36 count goldens carry honest fields, and the 28 batch-stamped count goldens are reviewed or marked `unverified`. Done 2026-12-10. Earlier claims moved to `provenance.prior_claims`. All live goldens say `ai_reviewed` or `generator`, and none claims a human.
- [x] **GLD-15** [S] Keep suite sizes meaningful after de-duplication. Update `owned_gates_v0.json` to use unique counts, and track the gap to 12 false-positive docs as a TA-7 task (HLD-3). `--phase 0` and its minimums are gone by then (VLD-3). [M6] Done when: gates pass on unique counts, and nothing silently lowers a bar without a note. Done 2026-12-10: FP strict floor is `n: 7`, with a note in `owned_gates_v0.json`.
- [x] **GLD-16** [M] Row-by-row human review of goldens built with vision input: 31, 32, R003, R010, 42, 43, 44, 45, R018. [Rev] Done when: each is signed off, with its `reviewed_at` updated.
  An AI review was done on 2026-12-10: each page viewed, with rows and characters machine-checked against the PDF text layer. **Signed off 2026-12-11 by gauticse2015:** each of the 9 goldens is `human_reviewed`, with `provenance.human_signoff` and `reviewed_at` set. `validate.py exit ta-1` now checks this (`gold_signoff`), so it can't silently regress.
  **Doc 33, decided at sign-off:** the two summary blocks above the vote grid are tables, because each has a header row (DEC-1). The gold now has 3 tables in reading order: attendance 3x4, vote totals 4x5, then the main grid. Bboxes come from the rules framing the blocks. `gold_content_check` passes, and `GOLD_POLICY.md` has a row for the case. The new cells were written by AI after the decision, so doc 33 stays `ai_reviewed` until a person checks them. **Effect:** the engine finds only the main grid, and the greedy pairing gives it to the first gold table, so doc 33 scores 0. MET-3 fixes the pairing.
  Also updated: count gold, discipline manifest (count 3, bucket `multi`) and legacy `ground_truth` for doc 33.
- [x] **GLD-17** [M] Review the 8 remaining FP pages and reclassify under DEC-1. [Rev] Done when: every zero-table gold has a reason recorded. Done 2026-12-10: each zero-table gold has `zero_table_reason`.

### Policy and validation

- [x] **VAL-1** [M] Write `benchmark/real_track/GOLD_POLICY.md`: what counts as a table, DEC-1 to DEC-8, allowed sources, and required review steps. Done when: linked from `real_track/README.md` and `CONTRIBUTING.md`. Done 2026-12-10.
- [x] **VAL-2** [S] Structural checks in `validate_structure_gold.py`. [Rev] Done when it rejects each of these, with a test case for each: Done 2026-12-10: `test_gold_validators.py` has a case for each. Bbox-outside-page is in `gold_content_check.py`, since it needs the PDF.
  - `rows` or `cols` not matching the grid
  - jagged rows
  - `expected_table_count` not matching `len(expected_tables)`
  - invalid bbox ordering, or a bbox outside the page
  - a missing `track`, or a status not on an allow-list (a blacklist currently misses `peer_consensus_draft`)
- [x] **VAL-3** [M] Content checks against the PDF. Done when it reports, using pdfplumber with no engine code: Done 2026-12-10: `gold_content_check.py`. It also found a date missing from doc 30. It treats row-order and x-order problems as errors, not warnings, and intended differences must be declared with a reason.
  - gold tokens absent from the page, which catches invented values such as Rentals zeros
  - page words inside a table's bbox missing from gold
  - placeholder text in cells
  - rows that don't match any x-ordered text line (warning only)
- [x] **VAL-4** [S] Duplicate check: fail when two entries in a suite share a PDF SHA-256. [M6] Done 2026-12-10.
- [x] **VAL-5** [S] Self-reference check: flag gold whose `builder` or `primary_source` names a tool, so the peer board can mark that tool's score on that doc as not independent. [M3] Done 2026-12-10: `not_independent()` and `provenance.draft_tools`. The peer board adopts it in MET-21.
- [x] **VAL-6** [S] Reject auto-promotion: fail on `automated_promote` in `builder`. [M3] Done 2026-12-10.
- [x] **VAL-7** [S] Add the validators and `check_g1_golds_reviewed.py`, or a replacement, to `ci.yml`. Done when: CI fails on a deliberately broken gold. Done 2026-12-10: `check_g1_golds_reviewed.py` was already replaced, and CI runs these through `validate.py pr --only python`. Tested on a local copy with an invented value, bad status, false human claim, wrong row count, and duplicate PDF. Ran on GitHub 2026-12-11 in [PR #56](https://github.com/gauticse2015/pdfparser/pull/56): `validate_structure_gold`, `test_gold_validators` and `gold_content_check` all passed in the Python job.
- [x] **VAL-8** [S] Reclassify the validator's known warnings as errors once the goldens pass. Done when: no warnings in the committed goldens. Done 2026-12-10: there are no warnings; every problem is an error.

### Exit criteria

**Validate:** `validate.py exit ta-1`. It passed on 2026-12-11 with no manual items: `pr`, dry-run scores, and `gold_signoff` (GLD-16).

`pr` needs `pdfplumber`: `python3 -m venv .venv && .venv/bin/pip install -r benchmark/requirements-validate.txt`. `validate.py` finds `.venv` itself.

**TA-1 is complete:** GLD-16 was signed off on 2026-12-11.

- [x] `validate_structure_gold.py` passes on all goldens, with no warnings.
- [x] No duplicate PDFs in any suite.
- [x] No gold contains tokens missing from its page (allow-list only for documented normalization).
- [x] All golds carry honest provenance; none claims a human review that didn't happen.
- [x] **Dry-run check:** cell 0.612, shape 0.667, detection 0.861 after doc 33 gained its summary tables at sign-off (0.679, 0.733 and 0.889 before). The first estimate for cell was 0.710; the 0.031 gap to 0.679 is exactly doc 37 under DEC-3 (GLD-11), and the rest is doc 33 (see GLD-16).
- [x] **Human sign-off (GLD-16)** on all 9 vision-built goldens. Signed off 2026-12-11; checked by `exit ta-1`.

**Re-verification, 2026-12-11.** Each ticked item's "Done when" was checked against the files, not just its tick:
- `exit ta-1`: PASS. `pr`: PASS. Live scores match the dry-run values, with 0 per-document changes against the previous `output` run.
- Suites: 18 structure, 25 discipline and 7 FP strict entries, with no shared PDF hashes.
- Goldens: every table has a consistent grid and a bbox, and every zero-table gold has a reason. GLD-1, GLD-2, GLD-10 and GLD-12 values are confirmed. No `human_signoff` is set.
- VLD: no remaining references to removed scripts; `freezes/` and `results/` hold only live files; banners are present; the shim exits 2.
- VAL-7, tested on a backed-up gold that was then restored byte for byte. Each of these fails validation: an invented value, a jagged row, `human_reviewed` without a sign-off, and a sign-off without `human_reviewed`.
- No regression. `cargo test`: 286 passed, 0 failed. `identical`: dump matches the baseline. `stable`: 247 PDFs, 3 runs each, all identical. `robustness`: outcomes match `MANIFEST.json`. `test_structure_track.py` has the same 5 failures as at `511bfef` (CHK-12), and no new ones.
- Benchmarks, rerun 2026-12-11 from a clean start. The same scripts and corrected goldens were run with the current engine and with a `511bfef` release build:
  - Owned suites (`validate.py output`), on both engines: cell 0.6790, shape 0.7333, detection 0.8889. Structure, FP strict and latency results are identical per document. `check_owned_gates.py`: PASS.
  - Discipline: one difference, unscored. `40_real_arxiv_tensorflow` gives 4 tables across all pages instead of 5, consistently on both engines. The dropped "table" was the Figure 9 diagram on page 11, a false positive, removed by FNT-1 and FNT-30. Its gold pages are unaffected.
  - Accuracy `regression` suite, 33 docs: identical per document on both engines. Against the July board (`7a6a09d`): overall 98.47 to 98.66, detection F1 0.969 to 0.990, shape 0.938 to 0.979, cell F1 0.975 to 0.972. Both of the July-to-now drops predate `511bfef`, so TA-1 isn't the cause: doc 24 is a scorer change (MET-22), and doc 60 is an engine regression (LOSS-24).
  - Accuracy `all` suite, 225 docs: identical on both engines apart from doc 40 above.
  - The only other engine edits since `511bfef` are CHK-14's clippy rewrites in `classify.rs`, `prefer.rs` and `policy/mod.rs`, which are logically equivalent, NaN cases included.

## 7. TA-2: Honest scorer, gates and new baseline

**Goal:** scores mean what they say, and gates demonstrably fail when they should.

**No engine changes except FNT-1 and FNT-30, both done.**

### Scorer

- [x] **FNT-1** [S] Make font fallback deterministic in `vm/text.rs`. [M1] Done 2026-12-10: an unresolved name now uses plain Latin, rather than borrowing another font. Smallest-key fallback was tried first and rejected: it was stable, but made R010's footer always garbled. CJK garbage across the corpus fell from 1,927 to 13 characters; the 13 are R005 bullets (`U+F0A7`), which MuPDF also reports. R003 reads `Page 1 of 186`.
- [x] **FNT-30** [M] Resolve compressed objects through the xref, and disable `lopdf`'s `rayon` feature. `core/object_streams.rs`, `Cargo.toml`. Found during FNT-1: `lopdf` 0.34 merges all object streams in a racy order and can keep a superseded revision, so doc 41 and R007 flipped between 51 and 52 pages. Done 2026-12-10: 0 of 247 corpus PDFs vary over 6 runs (full JSON output, timing excluded), and page counts match MuPDF on 232 of 232.
- [x] **MET-1** [S] Count wrong text as both FP and FN. Fix the unreachable branch in `metriclib/tables.py:122-129`. [B1] Done when: gold `[[a,b],[c,d]]` and pred `[[a,X],[Y,Z]]` gives precision 0.25, F1 0.25. Done 2026-12-11: the unreachable branch is gone; every gold cell is a TP or FN and every predicted cell a TP or FP. The example gives 0.25, 0.25, 0.25 (`test_scoring.py`).
- [x] **MET-2** [S] Count predicted content outside the gold grid, and unmatched predicted tables, as false positives. `tables.py:100-105,239-241`. [B2] Done when: a correct 2x2 plus junk rows scores below 1.0, and R003's extra column is no longer free. Done 2026-12-11: predicted cells outside the gold grid (`pred_outside_gold_grid`) and all cells of unmatched predicted tables (`unmatched_pred_tables`) count as FP. A correct 2x2 plus junk scores 0.667.
- [x] **MET-3** [S] Use optimal table assignment, in pure Python with no new dependency. Replace `_best_table_assignment`. [M2] Done when: census at `511bfef` gets the higher of the two pairings, regardless of near-ties, and doc 33's main grid is paired with its own gold table rather than the attendance block. Done 2026-12-11: Hungarian assignment in pure Python, maximizing total TP. That is exact, because 2*TP + FP + FN is fixed for a doc. Shape only breaks ties, and a gold with no TP stays unmatched. Checked against brute force on 300 random matrices. Census 0.004 to 0.360; doc 33 0.0 to 0.904. IoU detection uses the same assignment (most pairs, then highest IoU).
- [x] **MET-4** [S] Normalize typographic dashes, following DEC-7. Done when: `-`, `–`, `—`, `−` match. Done 2026-12-11: `normalize_cell` maps U+2010 to U+2015, U+2212 and the small and full-width hyphens to `-`.
- [x] **MET-5** [S] Make soft numeric matching respect units, so `100%` no longer matches `$100`, and `1,5` no longer matches `15`. `tables.py:91`, `text.py:33`. [B10] Also accept a space as a thousands separator: the page prints `98 452` in doc 31, and the scorer currently treats it as different from `98452`. Done when: tests cover these cases, and thousands separators still match. Done 2026-12-11: `normalize_numeric_soft` returns currency, signed value and percent, or nothing for a non-number. Comma or space thousands separators match; `1,5` isn't a number, so it doesn't match `15`; `(1,234)` matches `-1234`. Doc 35 gains 9 `5.9%` vs `5.9 %` matches and loses `58.1%` vs `58.1`.
- [x] **MET-6** [S] Score zero predictions on a page with gold as IoU 0, not as skipped. `run_real_structure.py:267-279`. [B8] Done when: a doc with no predictions lowers the mean. Done 2026-12-11: IoU detection is scored whenever every gold table has a bbox, including no predictions (IoU 0) and zero-table golds (any prediction is an FP). Mean IoU F1 over all 18 docs 0.933 to 0.833: R008 and R009's false positives now count.
- [x] **MET-7** [S] Apply `page_scope` and `gold_pages` in the structure scorer, and stop dropping zero-cell tables before counting. `run_real_structure.py:172-176,233-240`. [Rev] Done 2026-12-11: `scored_pages` reads `page_scope` and `gold_pages` from the gold, then the manifest, then the gold tables' pages; `page_scope: all` scores every page. A predicted table without cells is kept for counting. Tests in `test_scoring.py`.
- [x] **MET-8** [S] Skip degenerate golds (tables without cells) explicitly, rather than scoring them 0. `tables.py:231-264`. [Rev] Done 2026-12-11: golds with no non-empty cell are listed in `degenerate_gold_tables` and skipped; original gold indices are kept.
- [x] **MET-9** [S] Rename per-doc means from `micro_*` to `mean_*`, and add true pooled micro F1. `run_real_structure.py:297-310`, `run_accuracy_benchmark.py:733`. [B11] Done when: both appear in results, and gates name which one they use. Done 2026-12-11: results carry `mean_*` (per-doc means) and pooled `micro_*`. On the current run: mean cell 0.651, micro cell 0.600. Gate lines say "mean ... over core docs"; the g2 freeze's `micro_*` values are per-doc means, noted in `check_owned_gates.py`.
- [x] **MET-10** [M] Report per-category failure counts from the missed-cell classifier used in the assessment: glued, wrong column, row shift, absent. Done when: `structure_error_taxonomy.py` emits them per doc. Done 2026-12-11: `classify_missed_cells` in `metriclib/tables.py` (from the assessment's spike) labels each missed gold cell: whitespace only, glued, wrong column, glued into another column, split across columns, row shift, elsewhere, or absent. Results carry it per table and per doc, and `structure_error_taxonomy.py` emits it per doc and in total. Current real track: 2,630 missed cells, 52% absent (R010 964, census 346), 11% wrong column, 10% glued, 10% glued into another column, 7% row shift.
- [x] **MET-11** [M] Add a row-tolerant metric alongside the strict one, aligning rows by content before scoring, so one row offset doesn't score near zero. [M12] Done when: reported separately; strict stays the gate metric. Done 2026-12-11: `cell.row_tolerant` aligns rows by content (dynamic programming, gaps allowed) before comparing cells. One inserted row: strict 0.235, row-tolerant 0.941. Mean over the real track: strict 0.651, row-tolerant 0.686. Strict stays the gate metric.
- [ ] **MET-12** [L] Implement real tree-edit TEDS in owned tooling, and keep the difflib proxy only for ICDAR comparability. [M12] Done when: validated against published examples and reported per doc. May be deferred past TA-2 if it delays the baseline.
  Deferred: past TA-2, as this item allows, 2026-12-11. It is L-sized and would delay the baseline; MET-11's row-tolerant metric and MET-17's recall-aware TEDS proxy cover the near-term need. Schedule with TA-9.
  Re-checked 2026-12-12 at TA-2 close: not implemented. The only TEDS in owned tooling is `simple_teds` in `run_icdar_competitive.py`, a difflib ratio over the flattened cells times a shape penalty, with no tree, spans or edit distance. Stays deferred to TA-9, whose exit re-runs ICDAR. **Tracked as MET-12 in TA-9's checklist.**
- [x] **MET-13** [S] Write the SET-4 environment record into every result file. `validate.py` already saves `env.json` beside its results, and `run_fp_strict.py` has `--out`. [M8, B6] Done 2026-12-11: structure, discipline, FP strict, accuracy and latency results write `environment`, which now also has `engine_tree_hash`.
- [x] **MET-14** [S] `validate.py stable` now does this: N runs per doc, comparing full JSON output minus timing, across all corpus PDFs. Remaining: run it on a small set in CI. Done 2026-12-11: `validate.py stable --sample N` checks every Nth corpus PDF; PR CI runs 25 PDFs twice, and the nightly job the full corpus 8 times.
- [x] **MET-15** [S] Stop `--limit` runs from writing to default results. `run_real_structure.py:53,321`. [Rev] Done 2026-12-11: `--limit` without `--out` exits 2 in the structure, discipline and FP strict runners.
- [x] **MET-16** [S] Fix accuracy runner denominators, so crashes don't improve a library's mean, and unrun peers don't get free F1. `run_accuracy_benchmark.py:122,661-676`. [B11] Done 2026-12-11: a crash scores 0 on every score its gold defines, so crashes can't raise a mean; peers that skip a heavy scan are marked `skipped`, left out of means and counted in `n_skipped`, instead of getting free detection F1. pdfparser regression suite: overall 98.43 to 95.44, because `12_encrypted_password` fails. The peer board scores errors as 0 too.
- [x] **MET-17** [M] Report ICDAR TEDS, row, and col with recall considered, not on matched pairs only. Report only. `run_icdar_competitive.py:70-84`. [Rev] Done 2026-12-11: TEDS, row and col are over every gold table, a missed table scoring 0; the old matched-only values are kept as `*_matched`. Applies to the local scorer, which is the default; Camelot's own scorer, used with an external checkout, is unchanged. Tested; not run on ICDAR data here.
- [x] **MET-18** [M] Add **default-output evaluation:** run without `--no-stitch --page-tables`, and report per doc: page tables, default output tables, tables dropped by the scrub, tables merged by stitching, and whether output is in reading order. [B3] Done when: R003's 174 to 0 is visible as a failure. Done 2026-12-11: `run_output_report.py` runs default and page-table modes per doc and reports page tables, default output tables, merged by stitching (from `stitched_pages=N`), dropped by the scrub, and reading order. **R003 is reported as `lost_all`: 174 page tables, 0 output.** Over 25 docs: 468 page tables, 68 output, 17 merged, 383 dropped; 8 docs fail.
- [x] **MET-19** [M] Report **all-page output** for each doc, not only gold pages: table count, count per page, and outliers. [M7] Done when: unscored output is at least visible. Done 2026-12-11: the same report gives all-page table counts per page, with outlier pages (over 3 and at least 3x the doc's median).
- [x] **MET-20** [M] Per-document change report: `compare_structure_results.py` prints cell, shape, and count changes against the freeze, sorted by impact. [M10] Done when: used in PR descriptions for engine changes. Done 2026-12-11: `compare_structure_results.py --before A --after B [--markdown]` reads results or a freeze and prints cell, shape, detection and table-count changes sorted by impact, as a table for PR descriptions.
- [x] **MET-21** [S] Mark peer scores on docs where gold came from that peer (`validate_structure_gold.not_independent`) as not independent, and give peer means with and without them. [M3] Done 2026-12-11: each peer-board doc lists the libraries whose gold it is not independent for, and each library gets `mean_cell_f1_independent` and `n_not_independent` beside its mean. The board also records `environment` and `scorer_version`, and refuses `--limit`, which used to overwrite it. Re-run with peers in BASE-4.
- [x] **MET-22** [S] Decide on, and document, the scorer change hidden in `9eb2354` ("chore: split metrics into metriclib"). It removed `_cell_match`'s containment rule, under which a gold cell inside a predicted cell, or the reverse, counted as a match when both were at least 4 characters. With the engine output unchanged, cell F1 fell from 1.0 to 0.929 on `24_invoice_line_items` and from 0.950 to 0.805 on `21_table_overflow_cells`. Found 2026-12-11. Done when: the rule is either restored on purpose, or its removal is recorded, with a test either way, and the July `accuracy_results.json` is no longer compared with as if it used the same scorer. Done 2026-12-11: **decided to keep containment matching removed.** It gave a merged cell credit for every cell it contained, which hides the merge errors this cycle targets. Documented in `_cell_match`, with a test and a mutation that restores the rule. Results now carry `scorer_version` (2 from TA-2), and the July boards have none, so they can't be read as comparable.

### Gates

- [x] **CHK-1** [S] Fail when any core doc is missing or failed. `check_owned_gates.py` (`_core_structure_stats`), `run_real_structure.py:369-384`. [B4] Done when: a results file with 2 of 15 docs exits non-zero. Done 2026-12-11: the gate lists missing and failed core docs and fails on any. Tested.
- [x] **CHK-2** [S] Fail on discipline when `n_scored` is below `n_docs`. Make `--strict` fail on failed docs. `run_detect_discipline.py:213-242`, `check_owned_gates.py`. [B5] Done when: `--binary /usr/bin/false --strict` exits non-zero. Done 2026-12-11: the gate fails when `n_scored` < `n_docs`, and `--strict` fails on unscored docs. `--binary /usr/bin/false --strict` exits 1, in `test_check_owned_gates.py`.
- [x] **CHK-3** [S] Check provenance: preset is `auto`, and the file's commit matches `HEAD` when run live. Reject stale results for detector PRs. `check_owned_gates.py`. [B6] Done 2026-12-11: each results file must have an environment record, preset `auto`, the current scorer version (structure), and an `engine_tree_hash` equal to the checkout's. The hash covers engine sources on disk, so results produced before an engine change fail in CI as well as locally; CONTRIBUTING says to regenerate them. Refined 2026-12-11: the hash leaves out `tests/`, `benches/` and `examples/` folders, which can't change output, so a test-only change doesn't make results stale.
- [x] **CHK-4** [S] Replace `pred_gt_ratio`'s cancellation risk by gating over- and under-count rates separately. `run_detect_discipline.py:225`. [Rev] Done 2026-12-11: `under_doc_rate` has its own floor (0.12, `owned_gates_v0.json`, until BASE-2). `pred_gt_ratio` is reported only.
- [x] **CHK-5** [S] Rename `fp_zero_rate` calculation so it measures count equal to zero, not a tolerance pass. `run_fp_strict.py:81,92`, guard `json.loads` at `:74`. [Rev] Done 2026-12-11: `fp_zero_rate` is docs with exactly zero tables over all docs; `pass_rate` keeps the tolerance meaning. JSON errors are recorded per doc.
- [x] **CHK-6** [S] Extend `assert_no_icdar.py` to match `*-str.xml`, `*-reg.xml`, and scan `benchmark/results`. Decide whether committed ICDAR analysis files stay. [B9] Done 2026-12-11: the guard also refuses `*-str.xml` and `*-reg.xml` gold under any name, and scans `benchmark/results`. **Decided:** the committed ICDAR analysis files stay; they hold metrics and document names only, with no PDF or gold content. Tested both ways.
- [x] **CHK-7** [M] Add a per-doc floor: a doc may not fall by more than 0.05 from the freeze without a named exception in the PR. [M10] Done when: the check fails on a synthetic per-doc drop. Done 2026-12-11: a doc whose cell F1 falls more than 0.05 below the freeze fails the gate unless `freezes/per_doc_exceptions.json` names it with a reason. Tested: a 0.1 drop on one doc fails, an exception allows it, a drop within 0.05 passes; a gate mutation that disables it is caught.
- [x] **CHK-8** [M] **Negative tests for scoring and gates,** covering `_align_and_cell_f1`, `table_accuracy`, `score_doc`, IoU contention, and each gate's failure path. Also correct `test_iou_greedy_one_to_one`, whose boxes don't actually contend. [B7] Done when: mutating the scorer or forcing a gate True makes a test fail.
  Scorer half done 2026-12-11: `test_scoring.py` (30 cases; 19 fail on the old scorer) and `test_scorer_mutations.py` (18 deliberate scorer bugs, each caught; the first run found 4 test gaps, now covered). `test_iou_greedy_one_to_one` now contends: one pred overlaps both golds above the threshold. Both files run in `validate.py pr` and CI. Gate half done 2026-12-11: `test_gate_failure_paths` breaks one thing at a time in a passing copy of the results (31 cases), and `test_mutations.py` (renamed from `test_scorer_mutations.py`) adds 14 gate mutations, each forcing one condition to pass. It runs in a mirror of the repo, with a control run that must pass first. All 32 mutations are caught.
- [x] **CHK-9** [S] Make missing inputs fail in `check_owned_gates.py`, rather than skipping a check. Most vacuous checks (G1.6 to G1.8, G1.7, G3.6, G4.5, G0.x, and the G5.x substring checks) go away with VLD-2 and VLD-3. [Rev] Done when: a missing or empty input fails. Done 2026-12-11: missing, empty or non-JSON inputs fail, and a floor with no live value fails rather than being skipped. Tested for each input.
- [x] **CHK-10** [M] Add a required nightly job on `main` running the owned suites live on the release binary, publishing results as artifacts. Include determinism and the crash corpus when TA-3 lands. [M9] Done when: a run is green on `main`, and a deliberate regression on a branch fails. Built 2026-12-11: `.github/workflows/nightly.yml` runs on a schedule (03:17 UTC), on demand, and on PRs that change it. It runs the live owned suites and gates, `stable --runs 8` on the full corpus, and the default-output report, and publishes `target/validate` as an artifact. A deliberately broken engine fails the live gates locally (cell 0.219, detection 0.444, doc 42 one table). **Open until it is green on `main`** after merging; the crash corpus joins when TA-3 commits its PDFs.
  Done 2026-12-12, both halves shown on GitHub:
  - **Green on `main`:** run [48932260236](https://github.com/gauticse2015/pdfparser/actions/runs/48932260236) on `a933667` (after [PR #63](https://github.com/gauticse2015/pdfparser/pull/63)). Every step passed: live owned suites and gates (mean cell 0.6505, shape 0.6889, detection 0.8611, the `g4_baseline` values), `stable --runs 8` over all 247 corpus PDFs, the default-output report, and the artifact.
  - **A deliberate regression on a branch fails:** a throwaway branch dropped the last table on every page in `extract.rs`. Run [48935554677](https://github.com/gauticse2015/pdfparser/actions/runs/48935554677) failed at the live gates, with 8 checks failing: mean cell 0.094 (floor 0.6205), detection count 0.315 (0.8411), IoU 0.278 (0.8033), discipline exact count 0.4 (0.88) and under-count 0.6 (0.04), the CHK-7 per-doc floor on 14 docs, and nested doc 42 (1 table, cell 0.647). FP strict, over-count, provenance and coverage passed, as they should when only tables are removed. The branch was then deleted.
  - Remaining by design: the crash corpus joins in TA-3 (SEC-21). `main` has no branch protection, so "required" means the job runs on a schedule and a failed run notifies the owner, rather than blocking merges. **Making CI a merge requirement is tracked as CHK-15 in TA-4.**
- [x] **CHK-11** [S] Make PR CI use a small live smoke set for engine paths, not only committed JSON. [M9] Done when: a PR breaking table output fails CI without human action. Done 2026-12-11: the `live-suites` CI job builds the PR's engine and runs `validate.py output` (live suites and gates) and a determinism sample, so a PR that breaks table output fails CI with no one re-running anything. Shown with a deliberately broken engine.
- [x] **CHK-12** [S] Fix `test_structure_track.py`'s 5 missing-directory failures, or remove those checks, and add it to CI. [M13] Done 2026-12-11: the 5 failures were the geom_unit practice suite, whose gold never existed in git and couldn't be pdfparser output anyway, and local working folders (`drafts/`, `peer/`, `quarantine/`) that git can't track empty. The suite's manifest and those checks are removed; the rest pass (42 of 42), and the file runs in `validate.py pr` and CI.
- [x] **CHK-13** [S] Strengthen weak Rust assertions, such as `>=2` tables where gold is exactly 2, and `phase14_multitable.rs:42`. Raster tests should state why they accept fewer rows. [B12] Done when: reviewed test by test. Done 2026-12-11, test by test: census and doc 36 assert exactly 2 tables, and doc 36 its gold shapes (3x10, 5x9); the stitched ledger asserts 46x5 from its generator; span tests assert exact spans (2, 2, 3); the Form grid 3x3; the mixed document 1 image; raster tests assert each fixture's exact shape, which detection now recovers, so none accepts fewer rows. Census shapes are still wrong and aren't asserted; the comment says so. 286 tests pass.
- [x] **CHK-14** [S] Fix the 3 `clippy::needless_bool` errors from stable 1.100: `orchestrator/classify.rs`, `orchestrator/prefer.rs`, `policy/mod.rs`. Done 2026-12-10: clippy clean, and output unchanged except for the known nondeterminism.

### Re-baseline

- [x] **BASE-1** [S] Run all suites on a recorded commit and machine, and write a new freeze: `freezes/g4_baseline.json`. Done when: includes per-doc values and the environment record. Done 2026-12-11: `write_freeze.py` runs every owned suite plus the synthetic `regression` suite and the default-output report on one binary, refuses uncommitted engine sources, and writes `freezes/g4_baseline.json`: commit `964d722`, scorer 2, per-doc values (cell, row-tolerant cell, shape, detection, IoU, missed-cell causes), suite summaries and the environment record. Mean cell 0.651, micro 0.600, shape 0.689, detection 0.861, IoU 0.833.
- [x] **BASE-2** [S] Write `owned_gates_v1.json`, with floors from BASE-1. Retire `g2.json` as the floor, but keep it for history. [M8] Done 2026-12-11: `owned_gates_v1.json` takes floors from the freeze (means minus 0.03/0.02/0.03; discipline and FP strict at the baseline itself), with all 18 docs as core. `check_owned_gates.py` reads it and `g4_baseline.json`; `g2.json` and `owned_gates_v0.json` stay in `freezes/` for history only.
- [x] **BASE-3** [S] Update `STATUS.md`, README, and `accuracy-scoreboard*.md` to the new baseline, explain why the numbers changed, and remove the 0.770 figure and similar stale claims. [M13] Done when: every published number can be traced to a result file. Done 2026-12-11: `STATUS.md` rewritten from the freeze, with a table of why each number changed; README's real-track, peer and owned-suite tables come from result files, and the 0.770, 0.738 and 0.637 claims are withdrawn. `accuracy-scoreboard.md` and `accuracy-scoreboard-hard.md` are regenerated with scorer 2. The compete-hard board wasn't re-run and is labelled as old-scorer.
- [x] **BASE-4** [S] Re-run the peer board and ICDAR report (both report only) on the new scorer, and record them with versions. Done 2026-12-11 for the peer board: camelot 2.2.0 lattice and stream and pdfplumber, scorer 2, environment recorded. pdfparser 0.651, Camelot lattice 0.553 (0.251 on its 3 independent docs), pdfplumber 0.537 (0.312), Camelot stream 0.221. **ICDAR not re-run**: it needs an external Camelot/ICDAR checkout this machine doesn't have; `STATUS.md` says so. Re-run it at TA-9, as its exit criteria require. Missing libraries (img2table) now count as not run, not as crashes.
- [x] **BASE-5** [S] Replace the old plan's G3 and G4 thresholds with the quality targets in TA-9, since scoring has changed. Done 2026-12-11: `STATUS.md` replaces GATE-3 and GATE-4 with the TA-9 quality targets, measured on scorer 2: mean cell 0.651 (target 0.80), shape 0.689 (0.85), 3 docs under 0.30 (target at most 1). The baseline matches the plan's estimate, so the targets stand.
- [x] **VLD-9** [S] Retire the `GATE-0` to `GATE-5` and `G0.x` to `G5.x` labels in `STATUS.md`, using the mapping in section 13. The board becomes: owned floors, quality targets, robustness, and determinism. Done when: `STATUS.md` has no `GATE-n` row, and links here for how each row is checked. Done 2026-12-11: `STATUS.md` has no `GATE-n` row. The board is owned floors, quality targets, robustness, determinism and default output, each with how it is checked.
- [x] **VLD-10** [S] Stop gating on committed `*_latest.json` once CHK-10 and CHK-11 run live. Remove them from git, and publish results as CI artifacts. Done when: no gate reads a committed results file. Done 2026-12-11: the committed `*_latest.json` results are removed from git and ignored; CI's committed-results gate job is gone, and the live-suites job (every PR) and nightly job run the gates on fresh results and publish them as artifacts. Gate tests use fixtures in `scripts/testdata/gates/`, marked with the checkout's engine hash. The peer board and freezes stay committed as reports.
- [x] **VLD-11** [S] Rename Rust test files by subject: `phase14_multitable` to `multitable`, `phase15_census` to `census`, `phase_o_objects` to `objects`, `phase_t_text` to `text`, `phase_u_tables` to `lattice_tables`, `phase_v_tables` to `table_strategies`. Done when: `cargo test` is unchanged and commands are updated. Can land any time. Done 2026-12-11: renamed to `multitable`, `census`, `objects`, `text`, `lattice_tables`, `table_strategies`; the command blocks in `design-zero-regression-hardening.md` use the new names. `cargo test`: 286 before and after.
- [x] **VLD-12** [S] When `validate.py` fails with "files in the repo changed while validating", print the paths that changed. Found 2026-12-11: `stable` failed this way with no file named, because an unrelated edit landed during the run. Done when: the failure message lists each changed path. Done 2026-12-11: the working-tree guard fingerprints each changed path with a content hash, and the failure lists every path that changed. Tested with an edit to a modified file and a new untracked file.

### Exit criteria

**Validate:** `validate.py exit ta-2`. Automated: `pr` (scorer and gate negative tests, mutation check), `output`, `stable`, the `regression` suite, and the freeze (clean sources, current scorer, floors derived from it). Manual: review of why numbers changed, written up in `STATUS.md`.

- [x] `test_check_owned_gates.py` and new scoring tests cover failure paths, and mutation of the scorer causes failures. Met 2026-12-11: `test_scoring.py`, `test_gate_failure_paths`, and `test_mutations.py` (32 of 32 caught).
- [x] A results file with missing docs, failed docs, or wrong preset fails the gate. Met 2026-12-11; also stale engine sources, an old scorer, and unscored docs.
- [x] 0 non-deterministic docs over 8 runs. Met 2026-12-11: the nightly workflow's `stable --runs 8` over all 247 corpus PDFs passed on GitHub (run 48752158479).
- [x] All suites run from a clean checkout, including `regression`. Met 2026-12-11: CI's live-suites job runs the owned suites, a determinism sample and the `regression` suite from a fresh checkout on every PR; `exit ta-2` checks the `regression` suite too.
- [x] Nightly live job green on `main`. Met 2026-12-12: run 48932260236 on `a933667`, after PR #63 merged the TA-2 work. The stacked PRs #58 to #62 had merged into each other's branches, not `main`; PR #63 merged `ta-2-ci` into `main`. A deliberate regression fails it (run 48935554677; see CHK-10).
- [x] New freeze and floors committed; `STATUS.md` updated. Met 2026-12-11: `g4_baseline.json`, `owned_gates_v1.json`; mean cell 0.651, above the TA-1 value of 0.612, because MET-3's pairing gains (doc 33, census) outweigh MET-1 and MET-2's losses.
- [x] R003's default output loss is reported as a failure by MET-18. Met 2026-12-11: `lost_all: 174 page tables, 0 in default output`.
- [x] **Manual:** a person reviews why the numbers changed (`STATUS.md`, "Why the numbers changed"). Signed off 2026-12-12 by gauticse2015.

**TA-2 is complete.** `validate.py exit ta-2` passed on 2026-12-12 on `b8b202a` (`main` after PR #64): `pr` (32 of 32 mutations caught), `output` (0 per-document changes), `stable` (247 PDFs, 3 runs), the `regression` suite and the freeze checks, with the manual review signed off above.

## 8. TA-3: Crash and resource hardening

**Goal:** no PDF can crash the process, hang it, or use unbounded memory. This can run in parallel from TA-0, as long as table output on normal documents stays identical. Do this soon after publishing, since the docs describe the inputs.

**Rules for this phase:**

- Every PR must be dump-identical on the suites, because these fixes only affect malformed input.
- Commit each crash PDF in the same PR as its fix, and update its `baseline` in `MANIFEST.json`. Until then it stays local (see the disclosure decision in TA-0).
- Run `python3 benchmark/scripts/run_robustness_corpus.py --check` in every PR.

### Crashes

- [x] **SEC-1** [S] Parse ToUnicode hex on bytes, not string slices. `fonts/tounicode.rs:112`. [S4] Done when: `tounicode_panic.pdf` exits cleanly. Done 2026-12-12: hex digits are checked one character at a time, so a non-ASCII byte skips the token instead of slicing inside a character. `tounicode_panic.pdf` panic -> ok, committed. The unit test fails on the old code.
- [x] **SEC-2** [S] Add a visited set and depth limit to `append_content_object`. `core/lib.rs:255-293`. [S1] Done when: `contents_cycle.pdf` exits cleanly. Done 2026-12-12: the walk keeps the path of references being expanded and skips one already on it (a repeat side by side still draws twice), with a depth limit of 32. `contents_cycle.pdf` abort -> ok.
- [x] **SEC-3** [S] Add a visited set to Form and resource walks. `core/objects.rs:167-172`, `raster_images.rs:109-116`. [S3] Done when: `form_res_cycle_*.pdf` and `raster_cycle.pdf` exit cleanly. Done 2026-12-12: the image walk (`objects.rs`) and the raster XObject map (`raster_images.rs`) track forms on the current path and stop after 4,096 expansions, so a DAG can't grow exponentially. `form_res_cycle_objects.pdf`, `form_res_cycle_textonly.pdf`, `raster_cycle.pdf` abort -> ok.
- [x] **SEC-4** [S] Validate predictor `Columns`, `Colors`, and `BitsPerComponent` with checked arithmetic against a limit. `core/filters.rs:127-136`. [S2] Done when: `predictor_neg.pdf` and `predictor_huge.pdf` exit cleanly. Done 2026-12-12: `predictor_row` requires positive parameters, multiplies with overflow checks, and limits a row to the data length; in each rejected case the data is returned unchanged, as the old code did for zero parameters. `predictor_neg.pdf`, `predictor_huge.pdf` abort -> ok; `predictor_big.pdf` stays ok. The unit test fails on the old code ('attempt to multiply with overflow').
- [x] **SEC-5** [S] Add a visited set to the outline `/Next` walk, and to AcroForm Kids. `core/objects.rs:300,374,416-434`. [S7] Done when: `outline_cycle.pdf` and `acro_dag.pdf` finish within limit. Done 2026-12-12: both walks keep a set of objects reached by reference and stop at a repeat; in a valid file each item has one parent, so valid output can't change. `outline_cycle.pdf` and `acro_dag.pdf` hang -> ok.
- [x] **SEC-6** [S] Use checked `width*height`, validate buffer length, and bounds-check morph inputs. `raster_images.rs:138-139,162-165`, `raster/morph.rs:718`. [S10] Done when: `raster_overflow.pdf` exits cleanly. Done 2026-12-12: image `/Width` and `/Height` go through `try_from`, and every buffer test goes through `buffer_fits` (checked products) in the image decode, `threshold_ink`, the ink and mask entry points and the RGB conversions. `raster_overflow.pdf` panic -> ok.
- [x] **SEC-7** [S] Filter non-finite coordinates at the VM boundary, and use `total_cmp` in table sorts. `vm/path.rs:237`, `geom.rs:10,35`, network sorts. [Rev] Done when: NaN inputs through the public API and `nan_sort*.pdf` cannot panic. Done 2026-12-12: the VM drops runs, rules and image placements with a non-finite coordinate, with one `NonFiniteGeometry(count)` warning, and the table entry point (`detect_tables_page_with_raster`, behind every public detect call) leaves non-finite input out. Without it, the public API panicked on 60+ generated cases ('comparison function does not correctly implement a total order'). **Not** `total_cmp`: it orders -0.0 before 0.0, which `partial_cmp` treats as equal, so it could reorder valid output; with finite input the existing comparators are already total. `nan_sort*.pdf` committed.
- [x] **SEC-8** [S] Add a visited set and page budget to the page tree walk. `core/page_tree.rs:189-195`. [S6] Done when: `pagetree_dag.pdf` finishes within limit. Done 2026-12-12: a visited set (the first occurrence keeps its pages) and `hard_max::MAX_PAGES` (1,000,000). `pagetree_dag.pdf` hang -> ok, 1 page in 0.5 s.
- [x] **SEC-9** [M] Guard against deep nesting in the parser. The defect is in `lopdf`, so add a pre-scan depth limit before `load_mem`, or isolate parsing on a thread with a large stack and a limit. `core/lib.rs:49`. [S5] Done when: `nested_arrays.pdf` and `nested_dicts.pdf` return an error. Done 2026-12-12: `nesting.rs` scans the bytes before `load_mem` and refuses any object nested deeper than 128 (`LimitExceeded NestingDepth`), skipping strings, comments and stream data, and decoding `/ObjStm` streams under a governor to scan them too. Measured: `lopdf` 0.34 overflows a 2 MiB stack at about 250 nested dictionaries in debug, 1,000 in release. `nested_arrays.pdf`, `nested_dicts.pdf` abort -> refused. No corpus file is refused; cost on the largest corpus file 182 -> 192 ms.
- [x] **SEC-10** [M] Decide on and add a panic boundary at public entry points (`catch_unwind` returning `Error::Internal`). Done when: a forced panic in a test returns an error. This is a backstop, not a substitute for the fixes above. Done 2026-12-12. Decided: yes, as a backstop. Every fallible method on `Document` and `Page` runs inside `guard()`, which returns `Error::Internal("panic: ...")`; the CLI uses only these, so a stray panic exits 2, not 101. Release keeps `panic = unwind`.

### Memory and CPU

- [x] **SEC-11** [S] Share fonts rather than deep-cloning per show operator, using `Arc<LoadedFont>`. `vm/text.rs:10`. [S12] Done when: the 50k-`Tj` file finishes within limit. Done 2026-12-12: `resolve_font` returns a reference (the Helvetica fallback is built once in a static), which is simpler than `Arc` and keeps the public types. `font_clone_dos_50kTj_51kmap.pdf`: still running at 20 s on `main`, now 1.8 s.
- [x] **SEC-12** [M] Enforce limits during decompression with a bounded read. `core/filters.rs:88,93`. [S8] Done when: a 700 MB bomb stays under the budget, measured. Done 2026-12-12: each filter step has an `OutputCap` (the smaller of the stream-ratio allowance and the document's remaining budget); Flate reads through `take(cap + 1)` and checks before the predictor, run-length checks before each run, LZW writes into a capped writer. Error kinds are unchanged. `bomb700M.pdf` still refused; peak RSS 717 -> 172 MB.
- [x] **SEC-13** [S] Stop the ToUnicode fallback bypassing the governor. `font_load.rs:269,281-287`. Also fix `looks_like_cmap`, whose comparisons can never match (`font_load.rs:277,295-296`). [S9] Done when: `bomb_tounicode_ungoverned.pdf` stays under budget. Done 2026-12-12: the fallback reads at most what the budget and ratio allow and charges what it keeps; `looks_like_cmap` compared 8-byte windows with the 9-byte `begincmap` (and 9 with `beginbfcha`), so only `/CIDInit` matched, and now finds all four markers. `bomb_tounicode_ungoverned.pdf` peak RSS 1,354 -> 170 MB. Both unit tests fail on the old code.
- [x] **SEC-14** [M] Tokenize lazily, or apply an op budget during lexing. Count operators, not tokens. `content/lexer.rs:31-135`, `vm/mod.rs:318,325`. [S11] Done when: 100 MB of `[` stays under budget. Done 2026-12-12: `Lexer` iterator (`tokenize` collects it, so the API is unchanged); only operators count against the budgets; the operand stack is capped at 65,536 with an `OperandStackLimit` warning; a page's single content stream is moved, not copied, and the separator goes between streams. `token_amp100M.pdf` peak RSS 5.6 GB -> 295 MB.
- [x] **SEC-15** [S] Enforce `RenderSafety.max_pages_rendered` across a document, with a shared renderer. `render.rs:31`, `extract.rs:285-286`. [S13] Done when: a test confirms the cap. Done 2026-12-12: `PdfDocument::reserve_page_render` counts renders per document across all calls; `try_full_page_render` stops at the cap. Test: exactly the cap, also from 8 threads.
- [x] **SEC-16** [S] Use unique temp directories for renders, and delete by exact name, not prefix. `external_cli.rs:78-110`. [S13] Done when: concurrent renders of two documents can't collide, and page `_1` can't delete `_10`. Done 2026-12-12: each render gets its own directory from `create_dir`, removed whole afterwards, success or not; the tool is looked up once per process. Test: rendering page index 1 left another render's `..._10.png` alone (the old code deleted it).

### Valid files wrongly refused

- [x] **SEC-17** [M] Don't reject whole documents for a high but legitimate compression ratio; use an absolute output budget. `limits.rs:56`, `filters.rs:20`. [Rev] Done when: `legit_ratio.pdf` extracts, and bombs still stop. Done 2026-12-12: the ratio test applies only above 16 MiB of output (`hard_max::RATIO_CHECK_FLOOR_BYTES`); the document budget always applies. Accepting that page exposed super-linear detection (200,000 runs: 33 s), so table detection skips a page over 50,000 runs or rules (`MAX_TABLE_DETECT_ITEMS`; the busiest corpus page has 1,439) with a `LimitSoft` warning. `legit_ratio.pdf` refused -> ok in 0.7 s; `font_clone_dos.pdf` refused -> ok.
- [x] **SEC-18** [M] Make document extraction fail per page, not per document, and set `partial: true`. `extract.rs:370,398`. [Rev] Done when: a document with one bad page returns the others with a warning. Done 2026-12-12: `extract_document` returns a failing page empty, with a `PageSkipped` warning naming the error, and sets `partial`. Test: page 2 of 3 undecodable gives pages 1 and 3 (the old code returned an error). The CLI's text path still stops at a bad page: SEC-28.
- [x] **SEC-19** [S] Charge shared fonts once, so long documents don't silently lose ToUnicode. `extract.rs:47`, `font_load.rs:266`. [P9] Done when: 300 pages sharing a CMap stay correct on all pages, and running out of budget gives a warning. Done 2026-12-12: the document governor caches shared streams by id (`CachedStream`): a CMap is decoded and charged once per document, and a refusal is cached too; a font whose CMap was refused gives a `LimitSoft` warning on each page. Test: 300 pages sharing a CMap under a budget for ten decodes all keep their text (the old code lost pages 10-299, silently).
- [x] **SEC-20** [S] Review `MAX_FORM_EXPANSIONS_PER_PAGE=32`, which drops content on valid pages (40 forms expand only 32). `vm/mod.rs:21,720`. [Rev] Done when: a higher limit, or a budget-based limit, plus a warning on truncation. Done 2026-12-12: the cap is 4,096 (each expansion is also charged to the operator and expansion budgets), and truncation maps to `LimitSoft`. `forms_33plus.pdf` gives all 40 words (32 before).

### Ongoing protection

- [x] **SEC-21** [M] Add `robustness` tests running every corpus file with a time and memory limit, building on `run_robustness_corpus.py`. Done when: in CI on all committed files, with a per-file expected result. Done 2026-12-12: `run_robustness_corpus.py` measures each file's time and peak RSS (`wait4`) and `--check` fails on a changed outcome, any crash or hang, or a file over its limit (5 s / 400 MB default, 8 s / 400 MB stress, in `MANIFEST.json`). `validate.py robustness` runs both groups in CI on every PR and nightly; `crates/pdfparser-cli/tests/robustness.rs` checks every committed file in `cargo test`. The corpus is committed; `token_amp100M.pdf` is rebuilt by `generators/token_amp100M.py` and checked by SHA-256.
- [x] **SEC-22** [M] Add `cargo fuzz` targets for the lexer, CMap parser, filters, and full extract. Done when: runnable with documented commands and a time-boxed nightly run; findings become corpus files. Done 2026-12-12: four targets in `fuzz/` (`lexer`, `cmap`, `filters`, `extract`), run with `fuzz/run.sh TARGET SECONDS` (`fuzz/README.md`); the nightly workflow fuzzes each for 10 minutes; `fuzz/Cargo.lock` follows the workspace lock so fuzzing uses the shipped dependencies. Findings became corpus files, seeds and tests: SEC-26, SEC-27, SEC-29. A quick deterministic stand-in runs in every `cargo test`: `crates/pdfparser-cli/tests/mutation_smoke.rs` mutates every corpus file and seed (348 mutants, 1.9 s) and finds a hang, two aborts and a panic in the `main` binary.
- [x] **SEC-23** [S] Update `SECURITY.md` and inventory items A2.13 and A2.23 to describe actual guarantees. Done 2026-12-12: `SECURITY.md` lists the guarantees, how each holds and what checks it, and what isn't guaranteed; inventory A2.13 and A2.23 describe the TA-3 fixes with measured peaks.
- [x] **SEC-24** [M] Evaluate upgrading `lopdf` from 0.34 to the latest release (0.48 on 2026-12-10). It may fix the object-stream merge and parser nesting issues (SEC-9). If it does, remove `object_streams.rs`. Done when: a decision is recorded, and any upgrade is dump-identical or its differences are explained. Done 2026-12-12. **Decided (owner, 2026-12-12): stay on `lopdf` 0.34 for now.** Evidence, from a worktree build: 0.48 needed four mechanical API changes; it was byte-identical on all 247 corpus PDFs in default and suite modes, **also with `object_streams.rs` disabled**; the robustness corpus was unchanged; and its parser has a native nesting limit. The blocker is that 0.48 requires Rust 1.88 and edition 2024, and the workspace MSRV is 1.75. Revisit with an MSRV decision; the upgrade could then remove `object_streams.rs`. **Tracked as DEAD-14 in TA-8.**
- [x] **SEC-25** [S] Make the CLI exit quietly when stdout closes. `pdfparser-cli/src/main.rs`. [found during SEC-17] `println!` panicked on a closed pipe (`pdfparser extract ... | head`: exit 101). Done 2026-12-12: stdout goes through `out!`/`outln!`, which exit 0 on a broken pipe and report other write errors. Test fails on the old code.
- [x] **SEC-26** [S] Bound dash expansion. `vm/path.rs`. [found by the SEC-22 `lexer` target] A dashed stroke under a huge CTM produced a segment per dash (2 GB), and an `f32` loop could stop advancing: `fuzz_dash_huge.pdf` ran forever on `main`. Done 2026-12-12: at most 20,000 dash steps per segment, then the line is solid. A 2e6 pt line gave 1,000,000 segments on the old code, now 1; the corpus file takes 0.01 s.
- [x] **SEC-27** [S] Make text-line building linear. `network/mod.rs`. [found by the SEC-22 `extract` target] Each run added to a line re-summed the line, O(n^2): 48,000 runs took 2.5 s per table call. Done 2026-12-12: a running sum, added in the same order, so the mean is the same `f32`. 2.5 s -> 48 ms; `tests/scale.rs` took 28.5 s on the old code, 0.06 s now. `fuzz_long_line.pdf` committed.
- [x] **SEC-29** [S] Refuse absurd predictor parameters on streams `lopdf` decodes while loading. `core/nesting.rs`. [found by the SEC-22 `extract` target] `startxref` pointed at a stream with `/Columns` 2^40; `lopdf`'s PNG decoder allocated 1 TB for one row inside `load_mem`, which aborts on Linux. Done 2026-12-12: the pre-scan checks `/XRef` and `/ObjStm` streams and any object at a `startxref` or `/Prev` offset, and refuses `/Columns` above 2^20, `/Colors` above 256 or more than 16 bits per component. Ordinary content streams are left to our own decoder (SEC-4). `fuzz_xref_predictor.pdf` -> refused; 247 corpus PDFs byte-identical.
- [ ] **SEC-28** [S] Let the CLI return the readable pages of a document with a bad page, as `extract()` now does (SEC-18). `pdfparser-cli/src/main.rs`, `document_tables`. Done when: the CLI prints the other pages, says which failed, and its exit code is documented.
  Deferred: to TA-4, 2026-12-12. It changes CLI output and exit codes for partial documents, which belongs with TA-4's review of silent drops and default output, not with crash hardening. **Tracked as SEC-28 in TA-4's checklist.**

### Exit criteria

**Validate:** `validate.py exit ta-3`. Automated: `robustness` with no abort, panic, or hang; `identical`; memory limits on stress files. Manual: fuzz results.

- [x] All crash PDFs committed with their fixes, and the `.gitignore` exception removed. Met 2026-12-12: 61 files committed (`corpus_committed` check); only `token_amp100M.pdf` (100 MB) is ignored, rebuilt by its generator and checked by SHA-256.
- [x] Robustness corpus: 0 aborts, 0 panics, 0 hangs, with each file under 5 s (the larger CPU and memory stress files excepted, with their own stated limits). Met 2026-12-12: 58 default and 3 stress files, slowest 0.6 s locally and 1.0 s on CI (was 8 aborts, 2 panics, 4 hangs).
- [x] Peak memory on bomb and amplification files stays within `ResourceLimits`, measured in CI. Met 2026-12-12: CI on ubuntu measures every file's peak RSS against 400 MB (128 MB input + 256 MB expansion, plus headroom): largest 165 MB default, 290 MB stress (`token_amp100M.pdf`). Before: 717 MB, 1.35 GB and 5.6 GB on the three bombs.
- [x] ~~At least 4 hours of fuzzing per target, with 0 new crashes.~~ **Amended by the owner, 2026-12-12:** replaced by a deterministic mutation test in every `cargo test` and CI run, plus the nightly fuzz job, so the phase doesn't wait hours on a local run. Met:
  - `crates/pdfparser-cli/tests/mutation_smoke.rs`: 348 mutants of every corpus file and fuzz seed through the CLI; deterministic (two runs, identical outcomes), 1.5 s, passes on all three CI platforms. Against the `main` binary it finds a hang, two aborts and a panic, so it catches regressions.
  - The nightly workflow fuzzes each target for 10 minutes (passed on the PR run).
  - The local runs, stopped at 70 to 84 min CPU per target (`extract` 27 min after its restart), found SEC-26, SEC-27 and SEC-29, all fixed and kept as corpus files, seeds and tests; no other crash.
- [x] Suite dumps identical to before the phase, or each difference is explained. SEC-17 to SEC-20 may legitimately add content. Met 2026-12-12: `identical` PASS, and the full output of all 247 corpus PDFs (default and suite modes) is byte-identical to `main`; `output` shows 0 per-document changes; `stable` gives identical output over 3 runs for all 247.
- [x] Fast latency within freeze budget. Met 2026-12-12: `latency_freeze` PASS in `output`.

**Exit:** `validate.py exit ta-3` passed on 2026-12-12 (`pr`, `robustness`, `identical`, `output`, `corpus_committed`), and every criterion above is met.

**TA-3 is complete (2026-12-12).** Merged as stacked PRs #67 to #73; only #67 reached `main` directly (the others merged into their stack bases, as in TA-2), and [PR #74](https://github.com/gauticse2015/pdfparser/pull/74) landed the rest. The tree on `main` is byte-identical to the one validated above.

**Delivered as seven stacked PRs, one concern each** (crash fixes; memory and CPU; valid files refused or cut; CLI stdout; fuzz findings; CI, fuzzing and security docs; plan and status), so each can be reviewed and reverted on its own.

## 9. TA-4 to TA-10

### TA-4: Stop silent data loss

**Goal:** the extractor never silently deletes real content. If it removes something, it says so.

**Carried in from earlier phases** (so they can't be skipped):

- [ ] **CHK-15** [S] Make CI a merge requirement on `main`, and delete head branches on merge. [found at TA-2 and TA-3 close] Branch protection on `main` requires these checks: Test (ubuntu, macOS, Windows), Lockfile rustc 1.88, Python metric / policy tests, Assert no ICDAR, CLI smoke, Live owned suites. Turn on "Automatically delete head branches". Without it, stacked PRs #58-#62 and #68-#73 merged into their stack bases instead of `main` and needed catch-up PRs (#63, #74); without required checks, a red PR can still be merged. Needs a repository admin. Done when: `gh api repos/{owner}/{repo}/branches/main/protection` lists the required checks, and `delete_branch_on_merge` is true.

**Requires:** TA-2 baseline, since these changes must be measured. Land in the order shown.

#### Quick fixes

- [ ] **LOSS-1** [S] Fix `hex_density`: a cell counts as hex only with a `0x` prefix, or letters a-f. `form.rs:61,202`. [D1] Done when: R003's default output returns tables; a test with numeric tables passes.
- [ ] **LOSS-2** [S] Remove the hard cap, and restore document order after scoring. `form.rs:35,43-49`. [D2] Done when: 50 valid tables stay 50, in page order; `max_logical_tables` works.
- [ ] **LOSS-3** [S] On a false gutter, keep the original table. `split.rs:14-31`. [D5] Done when: the 8x8 sparse-column table stays 8x8.
- [ ] **LOSS-4** [S] Require overlap in the small-lattice demotion. `prefer.rs:120-132`. [D6] Done when: a 3x2 lattice survives beside an unrelated 5x5.
- [ ] **LOSS-5** [S] Limit caption stripping to rows that are actually captions: word-boundary match, single filled cell, and a note when removing. `network/build.rs:416-435`. [D7] Done when: `Stable fund` and `GDP (US$ billion)` headers survive.
- [ ] **LOSS-6** [S] Make `header_sim` require non-empty matches, and use exact token comparison rather than substrings. `stitch.rs:153-160,318`. Also honor `stitch_min_header_sim`. [Rev] Done when: a continuation's first data row is never dropped for `5` vs `50`.
- [ ] **LOSS-7** [S] Sort logical tables in reading order. `stitch.rs:124-132`. [Rev] Done when: upper tables precede lower ones regardless of x0.
- [ ] **LOSS-8** [S] Warn when `max_tables_per_page` truncates, and truncate by quality rather than by position. `engine_v2.rs:77-78`. [D14] Done when: a warning appears on truncation.
- [ ] **LOSS-9** [S] Fix `--pages` for tables spanning pages, and don't union bboxes across pages. `main.rs:317`, `stitch.rs:180-184`. [Rev] Done when: `--pages 4` returns a table spanning pages 3 and 4, with per-page bboxes.
- [ ] **LOSS-10** [M] Stop removing totals rows, following DEC-8. `cells.rs:480,584-649,658-684,791-807`. Tighten `starts_with("tax")` and `is_line_item_id` if any of this logic remains. Also clamp rowspans at `:632`. [D8] Done when: the `Total||150` row is kept, invoice fixtures are updated with a reason, and no comment cites gold as a reason.

#### Structural fixes

- [ ] **LOSS-11** [M] Make K26 either really join rows or leave tables separate; never emit one source and drop the rest. `router/mod.rs:186-206`, `engine_v2.rs:100-136`. Update `emit_from_accepted_picks_one_source_after_merge`, which enshrines the bug. [D3] Done when: a 6x4 above an 8x6 returns both tables; a same-column split returns one table with all rows.
- [ ] **LOSS-12** [M] Require header evidence or matching column structure before stitching. `stitch.rs:233-272`. [D4] Done when: two tables with different headers on adjacent pages stay separate, and genuine continuations still join. Add both as multi-page fixtures.
- [ ] **LOSS-13** [M] Keep wrapped and section rows in network tables, merging wrapped lines into the row above. `network/mod.rs:78,111`, `build.rs:119-121`. [D10] Done when: the 9-row test returns all rows, with wrapped text joined.
- [ ] **LOSS-14** [M] Redistribute tokens only into active cells, and warn if tokens can't be placed. `cells.rs:35,47-53`, `emit.rs:143-153`. [D11] Done when: no token is lost under a colspan.
- [ ] **LOSS-15** [M] Keep overflow and straddling text in `assign_runs_exclusive`, restrict `x_hits` to a single row band, and implement the documented tie-break. `geom.rs:162-172,220-266`. [Rev] Done when: tests cover rule-straddling runs and long overflowing labels.
- [ ] **LOSS-16** [M] Make `assign_text` exclusive in hybrid, and don't drop text in thin rows and columns. `geom.rs:100-122,343-351`. [Rev] Done when: no text duplicates or disappears in the hybrid tests.
- [ ] **LOSS-17** [M] Only switch to raster thresholds when raster lines were actually found. `raster/mod.rs:62`, `ruled/mod.rs:78-79`, `tuning.rs:144-147`. [D12] Done when: a blank image no longer changes the table.
- [ ] **LOSS-18** [M] Bound exterior column expansion to the table's own area, and exclude other tables' text. `densify.rs:260-269`. [D13] Done when: side-by-side tables keep their own text.
- [ ] **LOSS-19** [M] Give exterior stub columns virtual rules, and fix the guard for one-stub frames. `ruled/mod.rs:304-306,485-500`. [Rev] Done when: stub labels stay on their own rows.
- [ ] **LOSS-20** [M] Replace keyword vetoes with evidence that combines signals, so one word can't remove a table. Remove private phrase lists in favor of `lexicon.rs`. `classify.rs:179-184,234-240,273,291-310`, `form.rs:325-344`. [D9] Done when: tables containing `Internal Revenue`, `Schedule D`, or `Amount withdrawn` survive; `fp_strict` holds.
- [ ] **LOSS-21** [M] Re-vet tables re-added after the form filter, and only re-run the network pass when the filter removed something. `page.rs:199-301`. [Rev] Done when: a hard-dropped table can't return, and prose pages avoid the second network run.
- [ ] **LOSS-22** [M] Remove `prune_subordinate_stream_fragments`, or restrict it to overlap evidence. Fix the note it writes to the wrong tables, and unreachable code. `engine_v2.rs:168-172,361-420`. [Rev] Done when: a page with three real borderless tables keeps them all; any FP increases are explained.
- [ ] **LOSS-23** [M] Add `TableWarning` output for every deliberate removal: what, why, where. Done when: the CLI's JSON reports removed tables, rows, and columns, and MET-18 shows them.
- [ ] **LOSS-24** [M] Recover the table lost on `60_mixed_lattice_stream_page`. Since `b2b0c9a` (2026-07-19, "densify, TableTuning settings"), the default output gives 1 table instead of 2: detection F1 1.0 to 0.667 and cell F1 1.0 to 0.625 in the `regression` accuracy suite. No gate caught it, because the owned gates don't run that suite. Found by bisecting on 2026-12-11. Done when: doc 60 gives 2 tables again with no other doc regressing, and a test fails if the stream table is lost.
- [ ] **SEC-28** [S] (moved from TA-3, 2026-12-12) Let the CLI return the readable pages of a document with a bad page, as `extract()` does since SEC-18. `pdfparser-cli/src/main.rs`, `document_tables`. Today the CLI's per-page text path and `doc.tables()` stop at the first bad page, so one undecodable page loses the whole document's output. Done when: the CLI prints the other pages, names the failed ones (in JSON, a per-page error and `partial: true`), its exit code for a partial document is documented, and `run_robustness_corpus.py` baselines are updated for any file whose outcome changes.

#### Exit criteria

**Validate:** `validate.py exit ta-4`. Automated: `output`, default-output evaluation (MET-18), data-loss tests. Manual: R003 sample count, and review of any new false positives.

- [ ] R003 default output has at least as many tables as a human count from sampled pages (record the sample), and R005 and R010 show no scrub loss.
- [ ] MET-18 shows every drop from page to default output is explained by a stitch or a recorded removal.
- [ ] A new `data_loss` regression test exists for each of LOSS-1 to LOSS-20.
- [ ] Discipline and FP strict at or above TA-2 floors. Any FP increase is reviewed and has a TA-9 item.
- [ ] Core cell F1 at or above baseline; a per-doc drop above 0.05 needs a written reason.
- [ ] Fast latency within budget.
- [ ] The CLI returns the readable pages of a partial document (SEC-28), with a test.

### TA-5: Font and text foundation

**Goal:** correct characters and correct geometry. Later phases rely on both. FNT-1 and FNT-30 landed early, in TA-2's list.

Each fix changes text, so each gets its own PR with a text and table comparison.

#### Quick fixes

- [ ] **FNT-2** [S] Map WinAnsi 0x80-0x9F. `encodings.rs:107-112`. [P2] Done when: R002 shows `Treasury—Internal` and `spouse’s`, and U+FFFD counts across the corpus fall.
- [ ] **FNT-3** [S] Resolve indirect `/Widths`, `/W`, and `/DescendantFonts`, and direct dicts in the array. `font_load.rs:57,92-93,100,315-327`. [P4] Done when: `widths_indirect.pdf`, `cid_W_indirect.pdf`, `cid_Desc_indirect.pdf`, and `cid_direct.pdf` give the correct spans.
- [ ] **FNT-4** [S] Correct `bfrange` handling: all forms in a section, multi-unit destinations, and surrogates. `tounicode.rs:196-232`. [P5, A2.19] Done when: `bfrange_*.pdf` is correct, and R010's `the Advance` and `source agency` appear.
- [ ] **FNT-5** [S] Treat a width of 0 as a real width, and use MissingWidth (default 0). `fonts/lib.rs:97,144-148`. [P8]
- [ ] **FNT-6** [S] Scale Tc and Tw by Th. `vm/text.rs:85-87,160-163`. Merge the two copied glyph loops first (DEAD-5). [P10]
- [ ] **FNT-7** [S] Apply Tw only for single-byte code 32. `fonts/lib.rs:201-207`. [Rev] Done when: `tw_cid.pdf` advances correctly.
- [ ] **FNT-8** [S] Don't treat a BOM in a show string as text. `text.rs:24-36`. [Rev] Done when: `febom.pdf` is correct.
- [ ] **FNT-9** [S] Decode `#xx` names, and treat NUL as whitespace. `lexer.rs:36,83-91`. [Rev]
- [ ] **FNT-10** [S] Fix `quoteright` mapping, and decode UTF-16 and PDFDocEncoding Info strings. `encodings.rs`, `core/lib.rs:219-224`, `objects.rs:481`. [Rev]
- [ ] **FNT-11** [S] Fix bytes-per-pixel in predictors, for 16-bit data. `filters.rs:146`. [Rev]
- [ ] **FNT-12** [S] Warn on font load failure, with the same glyphs for now. [P2.7e, A2.22]
- [ ] **FNT-13** [S] Warn on missing Type0 ToUnicode. Consider a no-guess option. [P2.7a, A2.16]

#### Structural fixes

- [ ] **FNT-14** [M] **Scope fonts to Form XObjects,** and never decode with a font of another class. `extract.rs:46-47`, `form_resolve.rs:91-98`, `vm/text.rs:18`. Also covers hardening P2.4b. [P1, A2.9] FNT-1 removed the garbage, but only by falling back to plain Latin, so widths and non-Latin form fonts are still wrong. Done when: forms decode with their own fonts, and a form using a Type0 font gives correct text.
- [ ] **FNT-15** [M] Resolve indirect `/Kids`, `/MediaBox`, `/Filter`, and direct font dicts in resources. `page_tree.rs:143-145,189`, `filters.rs:30-40`, `core/lib.rs:203,211,313`. [P11] Done when: `kids_indirect.pdf`, `mediabox_indirect.pdf`, `filter_indirect.pdf`, and `font_inline.pdf` are correct.
- [ ] **FNT-16** [M] Exact XObject lookup, scoped correctly. `form_resolve.rs:31,36-40`, `raster_images.rs:26-29`. [P12] Done when: `softmatch.pdf` resolves only exact names.
- [ ] **FNT-17** [M] **Parse inline images:** skip `BI`/`ID`/`EI` data safely. `lexer.rs:78-82`, `vm/mod.rs`. [P6, A2.8] Done when: `inline_paren.pdf` keeps later text, and `inline_ops.pdf` emits no fake text.
- [ ] **FNT-18** [M] Move the current point on curves. `vm/mod.rs:651-655`, `vm/path.rs`. [P7] Done when: rounded-border tests have correct rules, with no invented segments.
- [ ] **FNT-19** [M] Add Standard-14 metrics. `fonts/lib.rs:97`. [P8] Done when: `std14_nowidths.pdf` has correct widths.
- [ ] **FNT-20** [M] Honor built-in encodings for symbolic fonts, and default nonsymbolic to StandardEncoding. `encodings.rs:41`. Include the `StandardEncoding` high-byte table. [P2.7c, A2.18] Done when: `symbol.pdf` is correct.
- [ ] **FNT-21** [M] Use a full Adobe Glyph List. `encodings.rs:118-240`. [Rev] Done when: `/ff`, `/ffi`, `/udieresis`, `/less` decode.
- [ ] **FNT-22** [M] Apply `FontMatrix` for Type3 widths. Charprocs stay out of scope. [Rev, A2.21] Done when: `type3.pdf` has correct geometry.
- [ ] **FNT-23** [M] Support vertical writing (WMode, W2, DW2) for geometry. [Rev] Done when: `cid_V.pdf` advances along y, or a warning is emitted and text is excluded from tables.
- [ ] **FNT-24** [M] Per-filter DecodeParms and LZW EarlyChange. [P2.5a, A2.15]
- [ ] **FNT-25** [M] Respect optional content (`/OC`), so hidden layers don't appear. [Rev]
- [ ] **FNT-26** [M] Use real page dimensions in `detect_tables_document`. Align `min_area_frac` with the real page, and use rotated page heights for stitch bands. `extract.rs:201-206,321-326`, `policy`. [A1.15, A1.16, P2.6] Done when: A4, legal, and rotated pages behave like Letter.
- [ ] **FNT-27** [M] Apply Rotate to `TextRun.transform`, and to raster placements. `extract.rs:106-120`, `raster_images.rs:203-207`. [P2.8a, A2.25]
- [ ] **FNT-28** [M] Clip text to the form `/BBox` and clip path, default off then evaluated. Also flip P2.3 and P2.4a defaults if comparison supports it. [P2.4c, P2.3b, A2.7]
- [ ] **FNT-29** [L] Support CMap encoding streams. [A2.20] May be deferred unless the corpus needs it.

#### Exit criteria

**Validate:** `validate.py exit ta-5`. Automated: `output`, `stable`, U+FFFD count, font test files. Manual: a reason for each file still containing U+FFFD.

- [ ] U+FFFD count across the corpus falls, and every remaining file with U+FFFD has a recorded reason. Baseline: 31 of 233 PDFs.
- [ ] 0 non-deterministic docs, with no arbitrary font fallback in the code path.
- [ ] Each `*.pdf` for a font bug gives the expected text and bbox in a committed test.
- [ ] Text token scores on `regression` at or above baseline.
- [ ] Core cell F1 at or above baseline; drops above 0.05 explained.
- [ ] New freeze recorded before TA-6.

### TA-6: `TJ` run segmentation

**Goal:** fix the biggest accuracy defect at its source.

**Requires:** TA-5, because correct widths decide gap accuracy.

**Known from the spike:** a split at 1000 thousandths of an em raises cell scores on several docs, but liabilities and R018 regress, because some downstream logic expects glued runs.

- [ ] **TJ-1** [S] Add `tj_split` to `InterpretOptions`, default off. Refactor `show_text_array` to return multiple runs. `vm/text.rs`, `vm/mod.rs:637-650`. Done when: default-off output is dump-identical.
- [ ] **TJ-2** [S] Unit tests on small content streams: large gaps split; small kerning doesn't; each run has the correct bbox, transform, and text. [Q1]
- [ ] **TJ-3** [M] Add a rule for the split based on font metrics: a gap relative to the font's space width and font size, not a fixed number. Evaluate it on owned suites only. Sweep results: 500 to 1500 gave core cell 0.750 to 0.757; at 2000 and up it fell back to about 0.71. Done when: the rule is documented and holds across font sizes.
- [ ] **TJ-4** [M] Treat word-sized gaps, where a kerning gap stands in for a space, by inserting a space in the run. Also covers `Tj`-per-string output. Done when: text token scores don't fall, and words don't glue together.
- [ ] **TJ-5** [M] Re-measure doc 37 first. The spike's 37x12 to 32x11 "regression" now matches the corrected gold's 32x11 shape (DEC-3), so this may have been a gold convention problem rather than an engine one. Done when: cell F1 is at or above the pre-phase value, and the reason is written down.
- [ ] **TJ-6** [M] Fix the R018 regression: `3.` and `1969` merge into `3.1969`, shifting the row. Done when: cell F1 is within 0.03 of baseline.
- [ ] **TJ-7** [M] Check fuel (`35`), and any other doc that falls under the final rule. Done when: each is at or above baseline, or has a named exception.
- [ ] **TJ-8** [M] Check text extraction: reading order, word joins, and paragraph text on `regression`, `02_multi_column`, and rotated pages. Done when: `text_token_f1` and CER are not worse.
- [ ] **TJ-9** [M] Check rotated and non-horizontal text, and non-identity text matrices. Done when: `11_rotated_page` and `34` tests pass.
- [ ] **TJ-10** [S] Keep the wide-run whitespace fallback working for rows with no gaps. Done when: tests cover a whole row written with literal spaces.
- [ ] **TJ-11** [M] Run default-on across everything, and write a per-document report including all-page output (MET-19). Done when: every change over 0.05 in either direction is explained.
- [ ] **TJ-12** [S] Flip the default on for Auto and Fast. Keep the option for rollback. Done when: all exit criteria are met, with a CHANGELOG entry that describes the change in output.

#### Exit criteria

**Validate:** `validate.py exit ta-6`. Automated: `output`, per-document floors, named doc targets, `stable`. Manual: review of each change above 0.05.

- [ ] Schools (`34`) at or above 0.90, and spanning (`44`) at or above 0.90, under the TA-2 scorer. The spike gave 0.955 and 0.977.
- [ ] Background checks (`31`) at or above 0.85. The spike gave 0.897.
- [ ] No doc falls more than 0.03 from the pre-phase freeze, without a written exception.
- [ ] Mean cell F1 rises by at least 0.05 from the pre-phase freeze. The spike gained 0.058, before regressions were fixed.
- [ ] Discipline, FP strict, nested 42, and stream fixtures `07` and `59` hold.
- [ ] Text token scores not worse.
- [ ] Fast latency within budget.
- [ ] ICDAR re-run, reported only. It isn't a criterion.

### TA-7: Held-out and multi-page data

**Goal:** measure generalization. Today's gates have also been used to shape the engine, so they can't show it.

Labelling can start after TA-1 and run in parallel.

- [ ] **HLD-1** [M] Define held-out rules: engine authors don't look at the PDFs or per-doc scores when writing fixes, and only aggregate scores are reported. Done when: rules are in `GOLD_POLICY.md`.
- [ ] **HLD-2** [L] Select 30 or more licensed PDFs, new to this repo, with variety: financial, government, scientific, invoices, non-English, A4, and rotated. Record licenses in `SOURCES.md`. Done when: reviewed against the coverage matrix.
- [ ] **HLD-3** [M] Add zero-table docs to reach at least 12 unique FP strict docs, including prose, multi-column, and forms. [M6] Done when: FP strict has 12 unique PDFs.
- [ ] **HLD-4** [L] Label 30 or more tables on held-out docs under `GOLD_POLICY.md`, each checked by a second pass. Done when: validator clean.
- [ ] **HLD-5** [L] Add multi-page gold: all pages of at least 5 documents with tables on many pages, including R003 samples. [M7] Done when: precision and recall are measured across full documents.
- [ ] **HLD-6** [M] Add stitching gold: true continuations, and unrelated adjacent tables. [D4] Done when: default-output evaluation can score stitching.
- [ ] **HLD-7** [M] Add fixtures for known failure classes: rotated, A4, side-by-side, nested, rounded borders, and totals rows. Done when: each class has at least 2 real examples.
- [ ] **HLD-8** [S] Run a held-out baseline and add to the freeze. Report as aggregate only. Done when: nightly reports it.

#### Exit criteria

**Validate:** `validate.py exit ta-7`. Automated: suite sizes, validators on held-out gold, baseline present. Manual: second-pass label review.

- [ ] At least 30 held-out PDFs with reviewed gold, separate from the tuning set.
- [ ] Multi-page precision and recall reported on at least 5 documents.
- [ ] At least 12 unique FP strict documents.
- [ ] Held-out baseline recorded, showing the gap between tuning and held-out scores.

### TA-8: Remove workarounds, fitted rules, and dead code

**Goal:** make the engine smaller and more general. **Each removal is judged on tuning and held-out sets together.** Removing a rule may lower a tuning doc's score. That's acceptable if held-out doesn't fall and the reason is written down.

**Dead code can land any time** if dump-identical, including before this phase.

#### Dead code and redundancy

- [ ] **DEAD-1** [S] Remove dead types and functions: `TableMethod::DenseNumeric`, `SuperscriptRecovered`, `Structure`; `RegionKind::Residual`; `VmWarning::ClipAabbOnly`, `IgnoredOperator` (or emit them); `ToUnicodeParseError`; `interpret_text`; `tables_available`; `stamp_vector_rules_into_gray`; `detect_line_segments`; `TableDetector::name()`; `legacy` alias. Check `FormLayout`, which is used only in a test. Done when: dump-identical.
- [ ] **DEAD-2** [S] Remove unreachable branches: `page.rs:137-140`, `page.rs:272-273`, `prefer.rs:152-162`, `engine_v2.rs:159-161,393-402`, `stream.rs:373-384`, `densify.rs:301-305,599,620,973,1019`, `hybrid.rs:190-195,248-251,351,425`, `glued.rs:139-141,333-337`, `ruled/mod.rs:80`, `form.rs:252-258`, `vm/mod.rs:461-463`, `cells.rs:770-773`. Done when: dump-identical.
- [ ] **DEAD-3** [S] Remove unused knobs: `min_structure_score_emit`, `allow_text_densify`, `advanced.lattice_overdense_h_factor`, `x_clip`. Done when: `docs/options-deprecation-map.md` is updated.
- [ ] **DEAD-4** [S] Fix `TableTuning` doc drift for 5 defaults. Decide on the sentinel `densify_y_sparse_h_force_mult=99`. Done when: docs match code, with a test that prevents drift.
- [ ] **DEAD-5** [S] Merge the copied glyph loops. `vm/text.rs:77-110,156-185`. Do this before FNT-6.
- [ ] **DEAD-6** [S] Remove the K29 no-op or make it work. `joints.rs:42-61`. [Rev]
- [ ] **DEAD-7** [S] Remove or wire `page_evidence_owned_if_dump`; its docs claim `--dump-evidence` uses it. [Rev]
- [ ] **DEAD-8** [S] Decide on the three scripts VLD-5 doesn't cover: wire `check_compete_suite.py` into `validate.py pr` or delete it, keep `generate_compete_hard_corpus.py` only if its corpus needs regenerating, and keep `prepare_vision_gold_pages.py` only if `GOLD_POLICY.md` uses it. [Rev]
- [ ] **DEAD-9** [S] Merge `Full` into `Auto`, and make `EngineV2` an alias. [Rev] Done when: deprecation noted.
- [ ] **DEAD-10** [M] Deduplicate helpers: median font size (5 copies), y-banding (3), coverage (2), `CellStats` (with one numeric definition), and XObject walkers (3). `simple_teds`, core means, and `normalize_cell` in Python. Done when: dump-identical, or differences explained where definitions were inconsistent.
- [ ] **DEAD-11** [M] Generate `TableTuning` keys from one definition, replacing 32 hand-copied keys. Done when: adding a key touches one place.
- [ ] **DEAD-12** [M] Delete the classic stream path after confirming no callers, following the existing decision (A3.19), once H-Flip or a replacement exists.
- [ ] **DEAD-13** [M] Fix stale fields: `Table.fill_rate` after span merges; `is_header` vs `header_rows`; `edge_score` counting invented lines; `synthetic_h_ys` overwritten. `ruled/mod.rs:347,461,485-536,568,734`, `emit.rs:135`. [V5] Done when: these reflect final output.
- [ ] **DEAD-14** [M] (from SEC-24, 2026-12-12) Upgrade `lopdf` from 0.34 to 0.48 or later, and remove `core/object_streams.rs`. Blocked on an owner decision to raise the MSRV from 1.75 to 1.88 (0.48 uses edition 2024). SEC-24's evaluation: four mechanical API changes (`as_name_str` removed, `Object::Real` is `f64`); byte-identical output on all 247 corpus PDFs, also with `object_streams.rs` disabled; robustness corpus unchanged; native nesting limit in the parser. Keep the SEC-9/SEC-29 pre-scan unless the new parser covers both nesting and load-time predictors. Done when: MSRV decided; if raised, the upgrade is dump-identical, `stable` passes, and `object_streams.rs` is gone.

#### Remove `TJ` workarounds

Remove one family per PR, using the `TJ` flag results. Keep a piece of logic only if a real document needs it, and record which.

- [ ] **WRK-1** [M] Remove `geom.rs` wide-run token split, or reduce it to what TJ-10 requires. `geom.rs:132-137,181-219`.
- [ ] **WRK-2** [M] Remove `cells.rs` redistribution paths A2, B, B2, and threshold splitting. `cells.rs:13-157,160-245,249-308`. [V1] Done when: `Route 66` and `12 Jan 2024` stay whole.
- [ ] **WRK-3** [M] Remove glued-number tokenizing. `cells.rs:347-462`. [V3] Done when: `1,000,000-2,000,000` and `1. 200` aren't rewritten.
- [ ] **WRK-4** [M] Remove `multi_number_left_fracs` monospace estimates. `densify.rs:495-551,640-724`.
- [ ] **WRK-5** [L] Remove `network/glued.rs` where possible: `looks_glued_*`, `glued_field_count`, `synthesize_cols_from_glued_tokens`, `fill_row_glued_tabular`, `fill_row_whitespace_by_x`, `tokenize_numeric_tail*`, `parse_fin_number*`, `split_glued_header_label`, `expand_glued_headers_in_row`, placeholder helpers. [V2, V4] Done when: `McDonald` and `Acme48.11-3.2640.45` aren't altered. First confirm which glued pages come from `TJ`; those built from `Tj` or `Td` may need other handling.
- [ ] **WRK-6** [M] Remove `network/build.rs:66-76,169-188,258-357,410-412` and `token_multi` in `network/mod.rs:322-339`. Done when: prose gates at `build.rs:437-564` are re-evaluated, since they depended on these.

#### Remove corpus-fitted rules

Each is a separate PR. Replace with general geometry, or remove and accept the result on the combined scores.

- [ ] **FIT-1** [S] Remove literal header compounds. `glued.rs:500-508`.
- [ ] **FIT-2** [M] Remove `is_chrome_lattice_fp` phrase lists, and align the code with its documented contract. `classify.rs:247-310`.
- [ ] **FIT-3** [M] Remove `looks_like_notice_metadata` numbering and `fips`/`withdrawn` rules. `classify.rs:234-240`.
- [ ] **FIT-4** [M] Remove NIPA rules: the absolute 200pt exclusion, and section rows forced into column 1. `build.rs:280-281,320-323`, `glued.rs:77-110`.
- [ ] **FIT-5** [M] Replace em-cut constants (1.02, 1.05, 1.08, 1.1) and `col_xs.len() > 11` with one rule, measured from page line spacing. `densify.rs:548,896-1048`. [A3.12]
- [ ] **FIT-6** [M] Compute `numeric_frac` from the table's own area, not the whole page. `ruled/mod.rs:361-379`.
- [ ] **FIT-7** [M] Replace shape gates, including cols>=14, rows>=10, "56x7", and "47x3". `page.rs:199-301`, `classify.rs:52-58,111-116`.
- [ ] **FIT-8** [M] Replace fixed `STRONG_LATTICE_2COL_MIN_WIDTH=140` with page-relative width. `constants.rs`. [A1.10, K35]
- [ ] **FIT-9** [M] Remove `network/mod.rs:181-183` long-trailer deletion that cites a specific document. [Rev]
- [ ] **FIT-10** [M] Make `collapse_sparse_interior_columns` apply only after densify, so genuine blank ruled columns stay. `densify.rs:1098,1142`. [A3.13]
- [ ] **FIT-11** [S] Add a CI check rejecting document names in engine comments and identifiers, such as `RBI`, `NIPA`, `census`, or `gold`. Done when: existing references are removed or reworded, with an allow-list for general terms.

#### Exit criteria

**Validate:** `validate.py exit ta-8`. Automated: `output` on tuning and held-out sets, the document-name check (FIT-11), line counts. Manual: reasons for accepted score drops.

- [ ] `pdfparser-tables` non-test code shrinks measurably. Report lines removed; a useful target is at least 2,000.
- [ ] No document names in engine code, enforced by FIT-11.
- [ ] Held-out mean cell F1 not worse than the TA-7 baseline, and the gap to the tuning set is no wider.
- [ ] FP strict and discipline at or above floors on both sets.
- [ ] `V1` to `V4` examples produce correct output, as committed tests.

### TA-9: Accuracy improvements

**Goal:** measurable accuracy gains on real documents, in order of expected impact. Investigate before implementing; several causes aren't yet confirmed.

**Proposed targets**, to confirm at BASE-5, measured with the TA-2 scorer:

| Metric | Baseline (expected) | Target |
|---|--:|--:|
| Mean cell F1, tuning set | ~0.65 | at least 0.80 |
| Shape exact, tuning set | 0.733 | at least 0.85 |
| Held-out cell F1 | TA-7 | at least 0.70, with a gap to tuning of no more than 0.10 |
| Docs with cell F1 under 0.30 | 3 (32, 34, R010), with 44 at 0.30 | at most 1 |
| ICDAR TEDS (report only) | 0.464 | no target; expect a large rise |

**Carried in from TA-2:**

- [ ] **MET-12** [L] (moved from TA-2, deferred there 2026-12-11) Implement real tree-edit TEDS in owned tooling, and keep the difflib proxy only for ICDAR comparability. Today the only TEDS is `simple_teds` in `run_icdar_competitive.py`: a difflib ratio over flattened cells times a shape penalty, with no tree, spans or edit distance. Done when: validated against published examples and reported per doc, before TA-9's ICDAR re-run.

#### Structure and columns

- [ ] **ACC-1** [L] **Recover columns on sparse-rule lattices** (R010: 21 vertical segments, but 4 column edges). Use the segments that exist, plus text alignment once runs are split. [Q2, A3.2] Done when: R010's shape is within 1 row and column, with cell F1 at or above 0.70.
- [ ] **ACC-2** [L] **Recover columns where rules exist only in part of a table** (census: 34x2 vs 34x10). Examine what the page's 168 short vertical segments are first. [Q3, A3.1] Done when: census T0 has 10 columns and cell F1 at or above 0.70; add the 10-col assertion to `phase15_census.rs`.
- [ ] **ACC-3** [M] **Strip dot leaders,** and stop them displacing values. Detect repeated `.`/`. .` runs by geometry and content. [Q4] Done when: `Violent crime` has `456,965` in its column.
- [ ] **ACC-4** [M] **Fix wrong-column cells** in doc 30 (70 cells) and doc 31 (253 cells). Find the cause first; doc 30's dates are positioned character by character. Done when: both docs are at or above 0.95.
- [ ] **ACC-5** [M] **Keep titles out of tables,** and keep banner rows in them. Doc 31 has the page title in row 0, and loses `Pre-Pawn`. Done when: row 0 of doc 31 is the banner.
- [ ] **ACC-6** [M] **Header rows on borderless tables.** Fix extra rows and columns on liabilities (37x12 vs 36x11) and GDP (30x10 vs 30x9). [Q6] Done when: shape exact on both.
- [ ] **ACC-7** [M] **Remove empty trailing columns,** which are a likely cause in R003's extra column. Check that real blank columns survive. Done when: R003 is 30x9.
- [ ] **ACC-8** [M] **Word-level column inference for borderless tables,** based on x-gap projections from split runs, rather than token heuristics. Done when: compared with the current network builder on all sets.
- [ ] **ACC-9** [M] **Right-aligned numeric columns.** Cluster by right edge for numbers, so one wide value doesn't split a column. `hybrid.rs:264-271` currently discards rules for text peaks. Done when: hybrid uses real rules first.
- [ ] **ACC-10** [L] **Two partial tables on one page, and multiple hybrid frames.** `hybrid.rs:87-107` emits at most one frame. [A1.6, P5.4] Done when: synthetic doc 60 (`1 of 2` tables) finds both, and `07` and `59` hold.

#### Rows and cells

- [ ] **ACC-11** [M] **Multi-line cells.** Join wrapped lines into one cell by geometry, without a row per line. Done when: wrapped-header and wrapped-label tests pass in all table types.
- [ ] **ACC-12** [M] **Spurious spaces inside tokens,** such as `1 ,693`, `11,062 . 6`, and `ho urs`. Likely improved by TA-6, so re-measure first. [Q8] Done when: missed-cell category A falls under 1%.
- [ ] **ACC-13** [M] **Superscripts.** Detect them by font size and rise, and separate them from values. Done when: `24.91²` gives `24.91` in doc 37.
- [ ] **ACC-14** [M] **Exclude nested table text from the outer cell,** following DEC-5. Done when: doc 42's outer cell matches gold.
- [ ] **ACC-15** [M] **Span detection.** Handle row and column spans from rules and from text position, following DEC-2. Done when: doc 43 and doc 44 keep their scores, and spanned text lands in the first covered cell.
- [ ] **ACC-16** [L] **Densify inside the frame only,** as the default if A/B results support it. [A1.4, A3.12, P5.2] Done when: flipped or rejected with results recorded; `07` and `59` hold.

#### Detection

- [ ] **ACC-17** [M] **Reject prose as a table.** R008's author block becomes a 4x5 stream table; R009 merges the OMB box and title. Use line-length and sentence evidence, not keywords. [Q5] Done when: R008 has 0 tables, R009 follows DEC-1, and recall holds.
- [ ] **ACC-18** [M] **Honest confidence scores.** Stop fabricating `joint_count`, `edge_score=0`, and capped `whitespace_est`, and stop the `0.72` floor. `hybrid.rs:393-394,415-419`. [A3.14, A3.15, A3.16, P4.1] Done when: scores reflect evidence.
- [ ] **ACC-19** [M] **K26 gap by page line spacing,** and fix `method_rank`. [A3.17, A3.18, P4.2]
- [ ] **ACC-20** [M] **Nested keep rules.** Keep nested tables only with independent structure. Hold doc 42 at 2. [A3.11, P4.3]
- [ ] **ACC-21** [L] **Multi-page precision.** Use MET-19 and HLD-5 to measure, then fix what they reveal. R005 has 98 page tables, Beige Book 42, and FIPS 58. Done when: multi-page precision reaches a target set from baseline.

#### Sensing and wider support

- [ ] **ACC-22** [L] **JPEG-painted grids** using the existing morphology path, with HQ only and Fast never rendering. [A3.21, P5.5]
- [ ] **ACC-23** [L] **JPX, CCITT, and JBIG2 decode,** opt-in. [A2.2b, P2.5b] Lower priority.
- [ ] **ACC-24** [M] **Reading order beyond two columns.** [A2.24]
- [ ] **ACC-25** [M] Wire `extract_document` to tables, default off. [A2.27, P2.8b]
- [ ] **ACC-26** [M] **Per-cell confidence** in output, once scores are honest, so callers can flag uncertain cells.
- [ ] **ACC-27** [M] **Peer gap review.** Camelot lattice beats pdfparser on 10 docs in the old board. After TA-6, re-run and study each remaining loss, for a general technique rather than a threshold. Done when: findings become new items here.
- [ ] **ACC-28** [M] **Keep page footers out of table cells.** R003's footer now decodes correctly, but lands in the last rows as `Page 0.05` and `75 of 0.34`. Done when: footers and page numbers stay outside tables on R003's sampled pages.

#### Exit criteria

**Validate:** `validate.py exit ta-9`. Automated: `output`, quality targets. Manual: any revised target, and the external ICDAR report.

- [ ] Targets above are met, or a written decision revises them with a reason.
- [ ] Held-out improves along with tuning; if tuning rises alone, treat it as overfitting and review.
- [ ] Quality targets evaluated and recorded in `STATUS.md`, replacing the old GATE-3 and GATE-4 (VLD-9).
- [ ] Fast latency within budget; Auto latency recorded.
- [ ] ICDAR re-run and published as report only, with peers present.
- [ ] README maturity labels updated from evidence.

### TA-10: Architecture (optional)

**Goal:** a simpler page pipeline, if it still looks worthwhile once TA-4 to TA-9 have removed the worst problems. The hardening plan's own phases 3 and 4 (items `P3.x`, `P4.x`) hold the detail.

Revisit whether this is needed before starting. TA-8 may have reduced the need.

- [ ] **ARCH-1** [S] Assert Auto never calls `StreamDetector`. [P3.1]
- [ ] **ARCH-2** [M] `LineProbe` and `PagePlan`, with no dispatch change. [P3.2, A1.2]
- [ ] **ARCH-3** [M] `shadow_exclusive_first`, returning current output and logging differences. [P3.3]
- [ ] **ARCH-4** [L] Invocation skip when dumps are identical. [P3.4, A1.1, A1.5]
- [ ] **ARCH-5** [M] Fix ownership inconsistency between hybrid and stream. `engine_v2.rs:138-140`, `policy/mod.rs:137`. [Rev]
- [ ] **ARCH-6** [M] Stitch skip telemetry. [P4.5, A3.20]
- [ ] **ARCH-7** [L] H-Flip: set `exclusive_first_live` on Auto, only with shadow differences at zero on core ids. Rollback through `--legacy-router`. [A1.1]
- [ ] **ARCH-8** [L] Split remaining large files without behaviour change: `raster/morph.rs`, `vm/mod.rs`, `densify.rs`, `ruled/mod.rs`. [A1.13]
- [ ] **ARCH-9** [M] Split `run_accuracy_benchmark.py`. [Rev]

#### Exit criteria

**Validate:** `validate.py exit ta-10`. Automated: shadow difference report, `output`, latency. Manual: rollback test.

- [ ] Shadow difference is zero on core ids, or differences are accepted in writing.
- [ ] Auto latency improves or holds.
- [ ] All TA-9 metrics hold.
- [ ] Rollback tested.

## 10. Mapping from earlier plans

Items already merged (P0.1 to P0.6, P1.1 to P1.8, P2.1a, P2.1b, P2.2a, P2.2b, P2.2c, P2.3, P2.4a, P2.7b) aren't repeated.

| Earlier item | Now |
|---|---|
| P2.3b stroke width flip | FNT-28 |
| P2.4b form fonts | FNT-14 |
| P2.4c text clip | FNT-28 |
| P2.5a DecodeParms, LZW | FNT-24 |
| P2.5b JPX, CCITT, JBIG2 | ACC-23 |
| P2.6 page sizes | FNT-26 |
| P2.7a Type0 warning | FNT-13 |
| P2.7c StandardEncoding | FNT-20 |
| P2.7d bfrange array | FNT-4 |
| P2.7e font failure warning | FNT-12 |
| P2.8a rotate transform | FNT-27 |
| P2.8b `extract_document` tables | ACC-25 |
| P3.1 to P3.4 | ARCH-1 to ARCH-4 |
| P4.1 joints, whitespace | ACC-18 |
| P4.2 K26 median, `method_rank` | ACC-19 |
| P4.3 nested completeness | ACC-20 |
| P4.4 lexicon tuning | LOSS-20, FIT-2, FIT-3 |
| P4.5 stitch telemetry | ARCH-6 |
| H-Flip | ARCH-7 |
| P5.1a census | ACC-2 |
| P5.1b schools | TA-6 |
| P5.1c NIPA | ACC-1 |
| P5.2 densify flip | ACC-16 |
| P5.3 R008, R009, R016 | GLD-4 to GLD-6, then ACC-17. R016 is removed as a duplicate, and its census failure is ACC-2 |
| P5.4 two partial tables | ACC-10 |
| P5.5 JPEG grids | ACC-22 |

### Corrections needed in the hardening inventory

Handled by DOC-3. Stale: A2.6, A2.12, A2.14. Wrong: A1.6, since `find_outer_frames` pushes at most one frame. Understated: A1.3, A1.5, A1.10, A2.3, A2.8, A2.9, A2.13, A2.18, A2.19, A2.21, A2.23, A3.1, A3.2, A3.12, A3.20, A5.7.

### Documentation

These can land alongside the relevant phase.

- [ ] **DOC-1** [S] Correct README accuracy and maturity claims at each new freeze. TA-2 removes unreproducible figures.
- [x] **DOC-2** [S] Mark phase result JSONs as historical. Done with the moves in VLD-6 and banners in VLD-7.
- [ ] **DOC-3** [S] Update the hardening inventory, as listed above.
- [x] **DOC-4** [S] Add this plan to `docs/README.md`, and point other plans here for ordering.
- [ ] **DOC-5** [S] Update `CONTRIBUTING.md` with the PR rules in section 1.
- [ ] **DOC-6** [S] Note in `CHANGELOG.md` that P2.2c changed table text on some documents, despite the stated intent. [M11]

## 11. Out of scope, and risks

### Out of scope this cycle

| Item | Reason |
|---|---|
| OCR and scanned PDFs | Separate product (A5.1) |
| Encrypted PDFs | Later crypto track (A5.2) |
| Tagged-PDF structure tables | Reserved (A5.3) |
| Type3 charproc execution | Geometry only, in FNT-22 (A2.21) |
| Publishing to crates.io, API stability | Process, not accuracy (A5.4) |
| ML-based table models | Keeps the library pure Rust |
| Ranking first on ICDAR as a goal | Report only |

### Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Stricter scoring looks like regression | Confusion, pressure to undo | BASE-3 explains the change; TA-2 exit expects a lower number |
| TA-1-2 takes attention from visible gains | Slow start | They're small and quick-win items run in parallel; TA-3 needs no baseline |
| LOSS fixes re-open false positives | Lower precision | FP strict stays a gate; a higher FP rate needs a named TA-9 item |
| `TJ` split affects all text | Wide regressions | Opt-in, then comparisons, then flip; TA-5 first; flag kept for rollback |
| Removing fitted rules lowers tuning scores | Looks like regression | Judge on held-out; record the reason |
| Held-out set gets contaminated | Loses value | HLD-1 rules; aggregate-only reports |
| Labelling takes a long time | TA-7 delays TA-8 | Start early and in parallel; DEAD items don't wait |
| Local-only crash PDFs are lost, for example by `git clean -fdx` | Must recreate repros | Keep a private backup until each is committed with its fix |
| Docs describe crash inputs before they're fixed | Public disclosure | PDFs stay local; start TA-3 soon after publishing |
| Targets are estimates | May be wrong | BASE-5 and TA-9 reconfirm them; changes need a written reason |
| Plan drift | Stops being trusted | Tick in the PR that does the work; review at each phase exit |

## 12. Phase completion log

Update when a phase exits. `STATUS.md` remains the gate board.

| TA phase | Completed | Commit | Freeze | Cell F1 | Shape | Notes |
|---|---|---|---|--:|--:|---|
| 0 | 2026-12-11 | `028265e`, [PR #56](https://github.com/gauticse2015/pdfparser/pull/56) | `baseline_dump_auto` at `028265e` | 0.706 (published goldens) | 0.667 | Decisions and setup. `exit ta-0` PASS; CI 8 of 8; baseline re-recorded from a clean commit |
| 1 | 2026-12-11 | `028265e`, then the GLD-16 PR | `baseline_dump_auto` at `028265e` | 0.612 | 0.667 | `exit ta-1` PASS, nothing manual. GLD-16 signed off; doc 33 has 3 tables (0.679 and 0.733 before) |
| 2 | 2026-12-12 | `a933667`, [PR #63](https://github.com/gauticse2015/pdfparser/pull/63) (stacked PRs #58-#62); freeze at `964d722` | `g4_baseline` | 0.651 | 0.689 | Scorer 2. `exit ta-2` PASS; nightly green on `main` and fails on a deliberate regression (CHK-10); manual review signed off by gauticse2015. MET-12 deferred to TA-9 |
| 3 | 2026-12-12 | PRs #67-#73, landed on `main` by [PR #74](https://github.com/gauticse2015/pdfparser/pull/74) | `baseline_dump_auto` unchanged (dump-identical) | 0.651 | 0.689 | No crash, hang or unbounded allocation in 61 corpus files; memory within limits in CI; 247 PDFs byte-identical; SEC-1 to SEC-29 (SEC-28 deferred to TA-4) |
| 4 | | | | | | |
| 5 | | | | | | |
| 6 | | | | | | |
| 7 | | | | | | |
| 8 | | | | | | |
| 9 | | | | | | |
| 10 | | | | | | |

## 13. Older commands and labels

### What overlaps

The repo has four unrelated sets of phase numbers. This table is why plain "Phase 3" is no longer used in this plan.

| Source | Numbering | "Phase 3" means | Status |
|---|---|---|---|
| **This plan** | TA-0 to TA-10 | TA-3: crash hardening | **Current** |
| `implementation-plan-v3-gated.md`, `--phase N`, `GATE-n`, `Gn.x` | Phase 0 to 5 | Grid topology and shape | Historical |
| `design-zero-regression-hardening.md` | Phase 0 to 5, `Pn.x` items | Exclusive-first shadow | Open items mapped in section 10 |
| `phase-structure-gates.md`, `results/phaseN_*.json` | Phase 1 to 4 | Column geometry | Historical |

Rust test files such as `phase15_census` and `phase_v_tables` use yet another numbering, from early development.

### Why the old commands went

As measured at `511bfef`, before VLD-2 and VLD-3 retired them:

| Command | Result | Problem | Used by |
|---|---|---|---|
| `check_phase_gates.py --phase 0` | Exit 0 | Mostly checks that files exist. **Will fail at GLD-8:** requires 12 false-positive docs, and only 7 are unique | CI, and a test asserting CI keeps it |
| `--phase 1`, `--phase 2` | Exit 0 | Read committed July results and old ICDAR JSON; ICDAR isn't meant to be a gate | Nothing automated |
| `--phase 3`, `--phase 4`, `--phase 5` | **Exit 1** | Fail by design until those old gates turn green. Their thresholds are replaced by TA-9 targets | Nothing automated |
| `--with-icdar` | No effect | Already a deprecated no-op | Nothing |
| `--owned-only` | Exit 0 | Useful, but reads committed July results | CI |

**Already-done work doesn't need these commands:** P0.x, P1.x, and the merged P2.x items were validated when they landed, and git history keeps that record. Their ongoing protection is the owned floors and tests, which stay.

### Commands

| Command or script | Decision | Replacement | Item |
|---|---|---|---|
| `check_phase_gates.py --phase 1` to `5` | **Remove** | `validate.py exit ta-N` | VLD-2 |
| `check_phase_gates.py --with-icdar` | **Remove** | None | VLD-2 |
| `check_phase_gates.py --phase 0` | **Remove** | Validators, `test_latency_freeze.py` | VLD-3 |
| `check_phase_gates.py --owned-only` | **Rename** | `check_owned_gates.py`, called by `validate.py output` | VLD-4 |
| `assess_phase_progress.py` | **Remove** | `validate.py output`. It compares with ICDAR floors from a July file | VLD-5 |
| `run_real_fp_smoke.py`, `manifests/real_fp_smoke_v0.json` | **Remove** | `run_fp_strict.py`, which is stricter | VLD-5 |
| `run_real_detect_smoke.py`, `manifests/real_detect_smoke_v0.json` | **Remove after moving helpers** | `run_detect_discipline.py`, `benchlib.py` | VLD-5 |
| `check_g1_golds_reviewed.py` | **Remove** | `validate_structure_gold.py`. It only compares a status string | VLD-5 |
| `run_table_extractor_bakeoff.py` | **Remove** | `run_accuracy_benchmark.py`. It's a thin wrapper | VLD-5 |
| `run_hq_vs_auto.py` | **Remove** | Only served G5.2. Bring back if ACC-22 needs an A/B | VLD-5 |
| `check_compete_suite.py`, `generate_compete_hard_corpus.py`, `prepare_vision_gold_pages.py` | **Decide** | No current callers. The last renders pages for gold review, which TA-7 labelling may need | DEAD-8 |
| `run_detect_discipline.py`, `run_fp_strict.py`, `run_real_structure.py`, `run_latency_probe.py` | **Keep** | Called by `validate.py output` | VLD-1 |
| `dump_product_tables.py`, `compare_table_dumps.py` | **Keep** | Called by `validate.py identical` | VLD-1 |
| `run_robustness_corpus.py` | **Keep** | Called by `validate.py robustness` | VLD-1 |
| `assert_no_icdar.py`, `validate_structure_gold.py`, `test_*.py` | **Keep** | Called by `validate.py pr` | VLD-1 |
| `check_latency_freeze.py`, `run_latency_probe.py` in the nightly job | **Keep** | No change | None |
| `run_accuracy_benchmark.py`, `structure_error_taxonomy.py` | **Keep** | Reporting | None |
| `run_icdar_competitive.py`, `run_reality_check_peers.py`, `run_benchmark.py` | **Keep, report only** | Never part of validation | None |
| `generate_*_corpus.py`, `build_gold_standards.py`, `fetch_compete_real.py`, `build_structure_gold_peers.py`, `export_structure_draft.py` | **Keep** | Corpus and draft tools, not validation | None |

### Files

| Files | Decision | Item |
|---|---|---|
| `freezes/phase1_detect_precision.json`, `phase2_detect_recall.json`, `phase3_topology.json`, `phase4_cells.json`, `g3_industry.json`, `baseline_pre_v3.json` | Archive; none is a live floor, and two are revoked | VLD-6 |
| `results/phase1_structure_framework.json`, `phase2_row_geometry.json`, `phase3_col_geometry.json`, `phase4_teds_content.json`, `phase_ab_baseline.json`, `hq_vs_auto_latest.json`, `real_structure_auto_ab.json`, `real_structure_hq_ab.json`, `real_fp_smoke_latest.json`, `real_detect_smoke_latest.json` | Archive | VLD-6 |
| `freezes/g2.json`, `owned_gates_v0.json` | Keep until the TA-2 baseline replaces them, then archive | BASE-2 |
| `freezes/latency_fast_v0.json`, `baseline_dump_auto.*` | Keep | None |
| Committed `results/*_latest.json` | Remove once CI runs live | VLD-10 |

### Labels

| Old label | Replaced by |
|---|---|
| GATE-0 measurement foundation | Validators and `validate.py pr` |
| GATE-1 over-detect, GATE-2 completeness | Owned floors |
| GATE-3 shape, GATE-4 cells | TA-9 quality targets |
| GATE-5 industry polish | Dropped; its parts are in TA-3, TA-9, and README labels |
| `Pn.x` | Stay as references in section 10 only |

### Deprecation order

1. **TA-1, done:** VLD-1 to VLD-8. `check_phase_gates.py` stays only as a shim that exits 2 and prints the new command.
2. **TA-2:** VLD-9 and VLD-10, with the new baseline.
3. **End of this cycle:** delete the shim. Old docs stay, under their banners.
