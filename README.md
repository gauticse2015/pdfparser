# pdfparser

[![CI](https://github.com/gauticse2015/pdfparser/actions/workflows/ci.yml/badge.svg)](https://github.com/gauticse2015/pdfparser/actions/workflows/ci.yml)
[![License: MIT OR Apache-2.0](https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-blue.svg)](LICENSE-MIT)
[![Rust](https://img.shields.io/badge/rust-1.75%2B-orange.svg)](https://www.rust-lang.org/)

**Native, library-first PDF parser in Rust** for born-digital (vector/text) PDFs.

Extracts **text**, **tables**, and common **document objects** with security budgets (stream limits; encrypted PDFs hard-error until crypto ships). Tables are **opt-in**.

> Not a full-page OCR engine. Scan-to-image OCR is out of scope. **Embedded image-painted grids** are recovered via morphology on Image XObjects; optional **external** full-page render (pdftoppm/mutool/gs) is fail-soft for line sensing only.

---

## Architecture (current)

Product default: **`TablePreset::Auto` = Engine V2 finalize** (soup then `finalize_engine_v2`; detectors still all run). Exclusive-first page flavor is **not** shipped. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

```text
PDF page
  → content VM (text runs + vector rules; Form XObjects; thin-fill rect rules)
  → embedded Image XObject raster morph (optional full-page render: HQ or K25 opportunistic)
  → lattice / hybrid / network proposals (all run)
  → Engine V2 finalize (`finalize_engine_v2`)
        · K26 vertical merge (header/body)
        · partition + ownership
        · nested multi-table keep (outer form + inner rate grid)
        · stream-under-ruled + weak 2-col prose cleanup
  → form scrub
  → optional multipage stitch
```

| Preset | Role |
|--------|------|
| **`Auto` / `Full`** | Production default — Engine V2 router |
| **`EngineV2`** | Same router + shadow diagnostics |
| **`HighQuality`** | Engine V2 + explicit full-page render request |
| **`Fast`** | Engine V2, **never** full-page render (latency path) |
| **`LatticeOnly`** | Ruled grids only |
| Rollback | `TableOptions.legacy_router = true` → soup NMS path |

Public `TableOptions` product surface is **≤12 top-level fields**; detector knobs nest under `advanced` (`impl Deref` is **gone** — use `opts.advanced`). Classic whitespace stream is **off** on product Auto (network path only).

Baseline freeze: [`g4_baseline.json`](benchmark/real_track/freezes/g4_baseline.json) (2026-12-11, scorer 2: mean cell F1 **0.651** Auto over 18 real docs). `g2.json` is kept for history only; `freezes/archive/g3_industry.json` is **INVALID**.  
Gate PASS/FAIL: [`docs/STATUS.md`](docs/STATUS.md) only.  
Current plan: [`docs/implementation-plan-table-accuracy-cycle.md`](docs/implementation-plan-table-accuracy-cycle.md) · design: [`docs/design-table-engine-v2.md`](docs/design-table-engine-v2.md) · hardening: [`docs/design-zero-regression-hardening.md`](docs/design-zero-regression-hardening.md).

**Document-type tuning (experimental):** geometry densify / lattice thresholds live in `TableTuning` (defaults + per-call override). CLI: `--table-setting key=value`. See [`docs/options-deprecation-map.md`](docs/options-deprecation-map.md).

---

## Status at a glance (customer view) — 2026-07-19

**Gate PASS/FAIL lives only in [`docs/STATUS.md`](docs/STATUS.md).** Do not read CHANGELOG / AUTONOMOUS_PROGRESS / freeze README as a second board.

| Question | Honest answer |
|----------|----------------|
| Can I use this in production for **text**? | **Yes** |
| Can I use this for **table detection** on born-digital PDFs? | **Yes** — strong precision / low over-detect on real-track |
| Can I use this for **cell-accurate structure** on hard / statistical PDFs? | **Best-effort** — good on clean ruled grids; weak on dense glued streams |
| Are you #1 on ICDAR-2013? | **No** — **#2 on detection F1** on the multi-peer board (0.825 vs Camelot auto 0.864); lag on TEDS/structure. Latest head-to-head dump is **peers=1** (solo ≠ rank #1) |
| Is ICDAR used in CI? | **No** — external honesty check only |

### Maturity labels

| Capability | Maturity | Customer expectation |
|------------|----------|----------------------|
| Text extract | **Production** | Reading order, encodings, rotate |
| Ruled lattice detection | **Production** | Find tables with vector rules |
| Nested multi-table keep | **Production** | Outer + inner kept when nested |
| Borderless / network **detection** | **Production** | Finds most multi-col streams |
| Borderless / network **cells** | **Beta** | Glued numeric pages still weak |
| Hybrid partial borders | **Production (detection)** | Incomplete frames |
| Raster lines (embedded images) | **Production (best-effort)** | Image-painted grids |
| Full-page render line sensing | **Optional** | HQ / opportunistic; fail-soft |
| Cell content / spans / TEDS | **Beta** | Shape-right pages good; wrong-shape hurts hard |
| `TableTuning` settings dict | **Beta** | Defaults + document-type overrides |
| Multipage stitch | **Production optional** | Off for eval (`--no-stitch`) |
| Full-page OCR / scans | **Not in product** | Out of scope |

**Do not claim:** that the cell or shape quality targets are met, production-grade default output on every document (TA-4), or ICDAR #1. Detection is strong under owned metrics. See [`docs/STATUS.md`](docs/STATUS.md).

---

## Capabilities

| Area | Status | Notes |
|------|--------|--------|
| **Text** | Production | Reading-order sort, `/Rotate`, WinAnsi / MacRoman / Differences / ToUnicode (incl. region CMaps), space insertion |
| **Ruled tables (lattice)** | Production | Vector H/V + thin-fill rules, multi-region CC, spans, text densify X/Y, empty-column cleanup |
| **Raster line sensing** | Production | Morphology on **embedded** Image XObjects; optional external full-page gray (HQ / Auto opportunistic) |
| **Partial borders (hybrid)** | Production | Incomplete frames + text columns/rows |
| **Borderless (network)** | Production (detect) / Beta (cells) | Textline network, gap split, glued label+numeric recovery, list/prose FP reject |
| **Classic whitespace stream** | Experimental | Off on product Auto; opt-in `allow_classic_stream` / LatticeStream |
| **Nested multi-table** | Production | Outer + inner lattices both kept when nested |
| **Multi-page stitch** | Production optional | Header/column continuity; eval uses `--no-stitch` |
| **Form discriminator** | Beta | Reduces chrome/form FPs; threshold-heavy |
| **Document tuning** | Beta | `TableTuning` / `--table-setting` for densify & lattice geometry |
| **Objects** | Production | Images, URI links, AcroForm fields, outline |
| **Security** | Production | Stream expansion budgets; encrypted PDFs hard-error |
| **Full-page OCR** | Not in product | No text from full-page scans |

### Limitations (read before integrating)

- **Scan/OCR PDFs** without vector text: not a product path.
- **Structure quality** on wild multi-table / decorative-rule pages: often wrong row/col counts even when a table is detected.
- **Dense statistical / glued streams** (census, BEA-style GDP blocks): detection may succeed; **cell F1 can be near zero** on the hardest pages.
- **Encoding-broken pages** (missing ToUnicode): improved, residual mojibake risk.
- **Locale-specific post-process** (invoice footer keywords): English-oriented.
- **ICDAR never in CI** and never used as a tuning target (`assert_no_icdar.py`).

---

## Performance & rankings (refreshed 2026-07-19)

**Do not mix tracks.** Owned synthetic ≠ real G1 gold ≠ external ICDAR.

### 1) Real-structure track (primary product bar)

Human-reviewed gold on 18 real documents · stitch off · product **Auto = Engine V2** · scorer version 2.
Source: [`g4_baseline.json`](benchmark/real_track/freezes/g4_baseline.json) (2026-12-11, commit `964d722`). Gate status: [`docs/STATUS.md`](docs/STATUS.md).

| Metric | Value |
|--------|------:|
| **mean cell F1** (per-doc mean) | **0.651** |
| pooled micro cell F1 | 0.600 |
| shape exact rate | 0.689 |
| det count F1 | 0.861 |
| det IoU F1 | 0.833 |
| detect discipline exact count (25 docs) | 0.88 |
| over- / under-count doc rate | 0.08 / 0.04 |
| fp_strict zero rate (7 docs) | 1.00 |

Scorer 2 counts wrong text and extra content as errors and pairs tables optimally, so these numbers aren't comparable with the July board. That board's 0.770 core and 0.656 full can't be reproduced and are withdrawn; [`docs/STATUS.md`](docs/STATUS.md) explains each change.

**Interpretation for customers**

- **Detection is the strength**: exact table counts, low FP, nested keep.
- **Cell content and shape are the gap**: 3 docs score under 0.30 (glued `TJ` runs, wrapped headers, a wide statistical grid).
- **Default output can drop tables** on some documents (R003 loses all of them); TA-4 fixes this. Scored suites use `--no-stitch --page-tables`.

#### Peer ranking on shared real gold

Same 18 docs, same scorer ([`REALITY_CHECK_PEERS.md`](benchmark/real_track/results/REALITY_CHECK_PEERS.md), 2026-12-12). Several goldens were drafted with Camelot or pdfplumber before human review, so their scores there aren't independent; the "independent docs" column leaves those docs out.

| Rank | Library | mean cell F1 | cell F1, independent docs | mean det F1 | wins (best cell) |
|-----:|---------|-------------:|--------------------------:|------------:|-----------------:|
| 1 | Camelot hybrid (vector) | **0.683** | 0.504 (3 docs) | 0.859 | 0 |
| 2 | **pdfparser Auto** | 0.651 | **0.651 (18 docs)** | 0.861 | 4 |
| 3 | PyMuPDF | 0.558 | 0.558 (18 docs) | 0.878 | 1 |
| 4 | Camelot lattice | 0.553 | 0.251 (3 docs) | 0.787 | 5 |
| 5 | pdfplumber | 0.537 | 0.312 (8 docs) | 0.760 | 2 |
| 6 | Camelot auto | 0.508 | 0.251 (3 docs) | 0.843 | 0 |
| 7 | img2table | 0.492 | 0.492 (18 docs) | 0.806 | 0 |
| 8 | tabula lattice | 0.432 | 0.432 (18 docs) | 0.760 | 0 |
| 9 | tabula stream | 0.237 | 0.237 (18 docs) | **0.898** | 0 |
| 10 | Camelot stream | 0.221 | 0.004 (3 docs) | 0.796 | 3 |

pdfparser is **#2 on mean cell F1** and **#1 on documents independent of every peer's draft gold**.

> Equal-weight mean on a **fixed reviewed set**: useful for integration decisions, **not** a market-wide claim. Camelot still wins more individual docs.

### 2) Owned multi-lib regression (synthetic / designed)

| Suite | pdfparser cell F1 | det F1 | shape | overall | Source |
|-------|------------------:|-------:|------:|--------:|--------|
| Main (basic+stress+hard, 33 docs) | **0.962** | **0.960** | **0.979** | **95.4** | `accuracy_results.json` (scorer 2, 2026-12-12) |
| Hard 50–62 (13 docs) | **0.971** | **0.974** | **0.962** | **97.4** | `accuracy_results_hard.json` (scorer 2, 2026-12-12) |
| Compete hard (81 docs) | **0.749** | **0.950** | **0.709** | **81.5** | `accuracy_results_regression_compete_hard.json` (scorer 2, 2026-12-12) |

Full peer rankings for every suite, the real-track board and ICDAR-2013: [`docs/benchmark-report-2026-12-12.md`](docs/benchmark-report-2026-12-12.md). Scorer 2 scores a crash as 0: pdfparser's main-suite overall includes `12_encrypted_password`, which it can't open yet.

On these **owned** suites pdfparser is typically **#1** among open-source peers we measure — progress on fixtures we control, **not** wild-PDF SOTA.

### 3) External ICDAR-2013 (67 PDFs) — competitive honesty check

Camelot-shipped PDFs + `*-str.xml`, Camelot-compatible F1 / TEDS / row / col.  
**Not in repo · not CI · not for tuning.**  
Source: `benchmark/results/camelot_icdar_headtohead.json` · report: [`docs/icdar-competitive-report.md`](docs/icdar-competitive-report.md).  
The **latest** head-to-head JSON dump is pdfparser-only (**peers=1**) — that solo board is **not** rank #1. Use the multi-peer table below.

**pdfparser product Auto (2026-07-19, post kill-list + densify; no gold pads):**

| Metric | Value | Internal floor (honest) | Target (G3/G4) |
|--------|------:|------------------------:|---------------:|
| Detection **F1** | **0.825** | ≥0.815 | ≥0.65 (met) |
| **TEDS** (difflib proxy) | **0.475** | ≥0.472 | ≥0.50 (miss) |
| **row** exact | **0.489** | ≥0.484 | ≥0.50 (miss) |
| **col** exact | **0.547** | ≥0.542 | ≥0.55 (miss) |
| Runtime (this machine) | ~26 s / 67 docs | — | Fast preset skips render |

**Multi-peer ranking (same harness, 2026-07-19)** — sorted by detection F1:

| Rank | Tool | F1 | TEDS | row | col | time (s) |
|-----:|------|---:|-----:|----:|----:|---------:|
| **1** | camelot auto | **0.864** | **0.786** | 0.564 | 0.792 | 72.4 |
| **2** | **pdfparser** | **0.825** | 0.475 | 0.489 | 0.547 | 25.4 |
| 3 | pymupdf | 0.776 | 0.674 | 0.578 | 0.642 | 10.9 |
| 4 | camelot lattice (vector) | 0.766 | **0.784** | **0.748** | **0.806** | 3.8 |
| 5 | pdfplumber | 0.662 | 0.650 | 0.571 | 0.533 | 8.7 |

**How to read this for customers**

| If you care about… | Leader | pdfparser |
|--------------------|--------|-----------|
| Finding tables (F1) | Camelot auto | **#2** — close to #1 |
| Structure / content (TEDS) | Camelot auto / lattice | **#5-ish** — main gap |
| Exact row/col counts | Camelot lattice | Behind peers |
| Latency (this board) | Camelot lattice | Mid; use `Fast` preset to skip render probes |
| Pure-Rust / embeddable | — | **Yes** (no Camelot native dep) |

Trajectory: mid-cycle F1 ~**0.50** → **0.825** after Engine V2 + densify + kill-list honesty (no gold pads). Structure (TEDS) remains the product bottleneck.

ICDAR matching is **page order**, not IoU. TEDS here is a **difflib proxy**, not tree-edit TEDS. Full analysis: [`docs/icdar-competitive-report.md`](docs/icdar-competitive-report.md).

---

## Roadmap (what we are not claiming yet)

Prioritized. **Never** retune thresholds on ICDAR filenames. Every detector change A/B’s real_structure + discipline before ship.

### Now → near term

1. **Shape / topology (G3)** — close ICDAR row/col and core shape zeros **without** gold pads.
2. **Cell content (G4)** — TEDS ≥0.50 when shape is right; census / glued multi-col assignment.
3. **Finish control-plane cleanup** — typed flags only (no `notes` string gates).
4. **Expand `TableTuning`** — form/network knobs + named document profiles (`statistical`, `prose_grid`, `invoice`).
5. **Module split** — `ruled` / `network` / `page` god-files for safer review.

### Explicit non-goals (near term)

- Full-page OCR product path
- Ranking #1 on ICDAR as a release gate
- Threshold magic keyed on ICDAR doc names
- Replacing Engine V2 Auto with legacy NMS as the default
- Gold padding / invisible Unicode cells to inflate metrics

### Acceptance bar for shipping detector changes

1. real_structure core cell / det no-regress vs freeze `g2.json` (or intentional freeze bump with review).
2. Nested multi-table (doc **42**) stays outer + inner.
3. Detect discipline exact stays high; fp_strict stays clean.
4. ICDAR re-run is **optional external** evidence — never CI gate.

---

## Quick start

```bash
cargo build --release -p pdfparser-cli

# Text
./target/release/pdfparser extract path/to/file.pdf

# Optional text IR JSON (pdfparser-export; does not change table JSON)
./target/release/pdfparser extract --format json --use-export-ir path/to/file.pdf

# Tables (product Auto = Engine V2)
./target/release/pdfparser extract --tables --format json path/to/file.pdf

# Eval-friendly (per-page fragments, no multipage stitch)
./target/release/pdfparser extract --tables --no-stitch --page-tables --format json path.pdf

# Diagnostics
./target/release/pdfparser extract --tables --dump-evidence --format json path.pdf 2>evidence.json

# High-quality (request full-page render for lines)
./target/release/pdfparser extract --tables-hq --format json path.pdf

# Document-type densify/lattice tuning (optional)
./target/release/pdfparser extract --tables \
  --table-setting densify_y_skip_numeric_frac=0.10 \
  --format json path.pdf
```

Library:

```rust
use pdfparser::{Document, TableOptions, TablePreset, TextOptions};

let doc = Document::open("file.pdf")?;
let text = doc.page(0)?.text(&TextOptions::default())?;
let mut opts = TableOptions::from_preset(TablePreset::Auto);
// Optional: tune densify for statistical yearbooks / prose grids
opts.apply_tuning_overrides([
    ("densify_y_skip_numeric_frac", 0.10),
])?;
let (pages, logical) = doc.tables(&TextOptions::default(), &opts)?;
```

---

## Reproducing benchmarks

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r benchmark/requirements.txt
cargo build --release -p pdfparser-cli

# Real structure + peers
python3 benchmark/scripts/run_real_structure.py --preset auto --compare
python3 benchmark/scripts/run_reality_check_peers.py

# Owned multi-lib
python3 benchmark/scripts/run_accuracy_benchmark.py --suite regression
python3 benchmark/scripts/run_accuracy_benchmark.py --suite regression_hard

# ICDAR (external data only)
python3 benchmark/scripts/run_icdar_competitive.py \
  --data-dir /path/to/icdar2013-dataset
```

---

## Project layout

| Path | Role |
|------|------|
| `crates/` | Rust workspace (core, content, tables, CLI) |
| `docs/` | STATUS SSOT, architecture stub, designs, ICDAR report |
| `benchmark/corpus/` | Owned PDFs (synthetic + real) |
| `benchmark/real_track/gold/` | Reviewed T3 structure golds |
| `benchmark/real_track/freezes/` | Steady freeze `g2.json` |
| `benchmark/real_track/results/` | Latest structure / peer / smoke JSON |
| `benchmark/results/` | Owned multi-lib scoreboards + ICDAR JSON |

---

## License

MIT OR Apache-2.0. See `LICENSE-MIT` and `LICENSE-APACHE`.
