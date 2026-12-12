//! PDF table extraction: lattice (ruled) + hybrid (partial) + network (borderless).
//!
//! # Production path ([`TablePreset::Auto`] / [`TablePreset::Full`])
//!
//! 1. Lattice on vector rules (incl. thin-fill painted rules) + optional raster lines
//! 2. Hybrid only outside strong lattice
//! 3. Network borderless (with classic stream fallback/supplement)
//! 4. **Engine V2 exclusive AutoRouter** (K26 merge + ownership partition + nested keep)
//!
//! Rollback to soup NMS: `TableOptions.legacy_router = true`.
//! See `docs/design-table-engine-v2.md`.
#![deny(missing_docs)]

pub mod builders;
mod constants;
mod detectors;
mod form;
mod geom;
mod hybrid;
mod lattice;
mod lexicon;
mod network;
mod options;
mod raster;
mod split;
mod stack_merge;
mod stats;
mod stitch;
mod stream;
mod tuning;
mod types;

pub mod evidence;
pub mod orchestrator;
pub mod policy;
pub mod providers;
pub mod router;

/// Historical name for [`orchestrator`] (pre-G1 module path). Prefer `orchestrator`.
pub mod legacy {
    pub use crate::orchestrator::*;
}

pub use constants::{LETTER_PAGE_AREA, LETTER_PAGE_HEIGHT, LETTER_PAGE_WIDTH};
pub use detectors::{
    ExclusiveAutoRouter, HybridDetector, LatticeDetector, NetworkDetector, StreamDetector,
    TableDetector, TableRouter,
};
pub use form::scrub_document_table_fps;
pub use lattice::detect_lattice_tables;
pub use network::detect_network_tables;
pub use options::{
    DensifyMode, TableAdvancedOptions, TableModeSet, TableOptions, TablePreset,
    PRODUCT_TABLE_OPTION_FIELDS,
};
pub use providers::{
    ExternalCliPageRenderer, NullPageRenderer, PageRenderer, ProviderError, RenderSafety,
};
pub use raster::{
    buffer_fits, config_for_raster_page, gray_from_rgb, gray_from_rgba, merge_rules,
    rules_from_raster, RasterConfig, RasterPage, RasterRule,
};
pub use stats::CellStats;
pub use stitch::{materialize_stitched, stitch_document};
/// Classic whitespace stream detector.
///
/// Production Auto/Full uses [`detect_network_tables`] when `modes.stream` is set.
/// This export remains for experiments (`allow_classic_stream` / LatticeStream).
#[deprecated(
    since = "0.1.0",
    note = "use detect_network_tables / NetworkDetector; classic stream is experimental"
)]
#[doc(alias = "experimental_stream")]
pub use stream::detect_stream_tables;
pub use tuning::{TableProfile, TableTuning, TABLE_TUNING_KEYS};
pub use types::{EnginePath, PipelineId, Table, TableCell, TableMethod};

pub use evidence::{
    page_evidence_from_inputs, page_evidence_owned_if_dump, EvidenceDiagnostics, LineEvidence,
    LineSourceKind, MethodMix, OrientedSeg, PageEvidence, PageEvidenceOwned, ProposalOrigin,
    RegionKind, RegionProposal,
};
pub use orchestrator::{
    detect_tables_document, detect_tables_document_with_raster, detect_tables_page,
    detect_tables_page_with_raster, exceeds_detection_cap, MAX_TABLE_DETECT_ITEMS,
};
pub use policy::{
    intersection_area, is_hard_owner, is_nested_table_pair, overlaps_owned, ownership_blocks,
    pad_rect, rect_area, rect_iou, ProposalPolicy,
};
pub use router::{
    cmp_emit_order, emit_order_key, kind_priority, kinds_mergeable, merge_then_partition,
    partition, passes_gate, route_proposals, sort_rects_by_emit_order, sort_tables_by_emit_order,
    structure_prior, vertical_merge, x_iou, y_gap, DEFAULT_X_IOU_MIN, Y_GAP_MEDIAN_MULT,
};

/// Whether the native table engine is linked into this build.
///
/// Always `true` for this workspace member; retained as a capability probe so
/// embedders can feature-gate call sites without a compile-time `cfg` fork.
pub fn tables_available() -> bool {
    true
}

/// Detect tables with optional shadow diagnostics (method mix / rule counts).
///
/// Runs the product page orchestrator (Engine V2 exclusive router when
/// `use_engine_v2 && !legacy_router`). Pass real media-box width/height so
/// area gates use the correct page area.
///
/// Builds borrowed [`PageEvidence`] for telemetry only — no run/pixel clone.
/// Product Auto/Fast detect ([`detect_tables_page_with_raster`]) does **not**
/// construct evidence. Clone into [`PageEvidenceOwned`] only via
/// [`page_evidence_owned_if_dump`] when `shadow_diagnostics && dump`.
pub fn detect_tables_page_with_diagnostics(
    page_index: u32,
    runs: &[pdfparser_ir::TextRun],
    rules: &[pdfparser_content::RuleSegment],
    opts: &TableOptions,
    raster_pages: &[RasterPage],
    page_width: f32,
    page_height: f32,
) -> (Vec<Table>, EvidenceDiagnostics) {
    let mut evidence = page_evidence_from_inputs(
        page_index,
        page_width,
        page_height,
        runs,
        rules,
        raster_pages,
    );
    let page_size = if page_width > 1.0 && page_height > 1.0 {
        Some((page_width, page_height))
    } else {
        None
    };
    let tables =
        detect_tables_page_with_raster(page_index, runs, rules, opts, raster_pages, page_size);
    evidence.diagnostics.method_mix = MethodMix::from_tables(&tables);
    evidence.diagnostics.strong_lattice_fired = tables.iter().any(|t| {
        t.method == TableMethod::Lattice
            && t.cols >= 2
            && t.rows >= 2
            && t.confidence >= opts.advanced.strong_lattice_min_conf
            && !t.weak_edges
    });
    evidence.diagnostics.engine_path = if opts.use_engine_v2 && !opts.legacy_router {
        crate::EnginePath::EngineV2
    } else {
        crate::EnginePath::Legacy
    };
    if opts.shadow_diagnostics {
        evidence.diagnostics.notes.push("shadow_diagnostics".into());
    }
    (tables, evidence.diagnostics)
}

#[cfg(test)]
mod tests {
    use super::*;
    use pdfparser_content::RuleSegment;
    use pdfparser_ir::{Matrix3x2, Rect, TextRun};

    fn tr(text: &str, x0: f32, y0: f32, x1: f32, y1: f32) -> TextRun {
        TextRun {
            text: text.into(),
            bbox: Rect { x0, y0, x1, y1 },
            transform: Matrix3x2::identity(),
            font_name: None,
            font_size: 10.0,
            mapping_confidence: 1.0,
            metrics_confidence: 1.0,
            mcid: None,
            invisible: false,
            from_actual_text: false,
        }
    }

    fn rule(x0: f32, y0: f32, x1: f32, y1: f32) -> RuleSegment {
        RuleSegment { x0, y0, x1, y1 }
    }

    fn lattice_grid(
        x0: f32,
        y0: f32,
        rows: u32,
        cols: u32,
        cell_w: f32,
        cell_h: f32,
    ) -> (Vec<TextRun>, Vec<RuleSegment>) {
        let mut runs = Vec::new();
        let mut rules = Vec::new();
        let x1 = x0 + cols as f32 * cell_w;
        let y1 = y0 + rows as f32 * cell_h;
        for r in 0..=rows {
            let y = y0 + r as f32 * cell_h;
            rules.push(rule(x0, y, x1, y));
        }
        for c in 0..=cols {
            let x = x0 + c as f32 * cell_w;
            rules.push(rule(x, y0, x, y1));
        }
        for r in 0..rows {
            for c in 0..cols {
                let cx0 = x0 + c as f32 * cell_w + 4.0;
                let top_y0 = y1 - (r as f32 + 1.0) * cell_h + 4.0;
                let top_y1 = top_y0 + 10.0;
                runs.push(tr(&format!("r{r}c{c}"), cx0, top_y0, cx0 + 20.0, top_y1));
            }
        }
        (runs, rules)
    }

    #[test]
    fn tables_available_true() {
        assert!(tables_available());
    }

    #[test]
    fn detect_off_returns_empty() {
        let (runs, rules) = lattice_grid(50.0, 200.0, 4, 3, 60.0, 20.0);
        assert!(detect_tables_page(0, &runs, &rules, &TableOptions::default()).is_empty());
    }

    #[test]
    fn detect_lattice_page() {
        let (runs, rules) = lattice_grid(50.0, 200.0, 5, 4, 70.0, 22.0);
        let opts = TableOptions::from_preset(TablePreset::Full);
        let tabs = detect_tables_page(0, &runs, &rules, &opts);
        assert!(!tabs.is_empty());
        assert!(matches!(
            tabs[0].method,
            TableMethod::Lattice | TableMethod::Hybrid
        ));
        assert!(tabs[0].rows >= 3 && tabs[0].cols >= 3);
    }

    #[test]
    fn auto_finds_ruled_grid() {
        let (runs, rules) = lattice_grid(50.0, 200.0, 5, 4, 70.0, 22.0);
        let opts = TableOptions::from_preset(TablePreset::Auto);
        let tabs = detect_tables_page(0, &runs, &rules, &opts);
        assert!(!tabs.is_empty());
        assert!(tabs.iter().any(|t| t.method == TableMethod::Lattice));
    }

    /// Engine V2 path: same lattice_grid fixture as [`auto_finds_ruled_grid`].
    #[test]
    fn engine_v2_finds_lattice_grid() {
        let (runs, rules) = lattice_grid(50.0, 200.0, 5, 4, 70.0, 22.0);
        let opts = TableOptions::from_preset(TablePreset::EngineV2);
        assert!(opts.use_engine_v2);
        assert!(!opts.legacy_router);
        let tabs = detect_tables_page(0, &runs, &rules, &opts);
        assert!(!tabs.is_empty(), "EngineV2 should find lattice grid");
        assert!(
            tabs.iter().any(|t| t.method == TableMethod::Lattice),
            "expected Lattice method, got {:?}",
            tabs.iter().map(|t| t.method).collect::<Vec<_>>()
        );
        assert!(opts.use_engine_v2 && !opts.legacy_router);
    }

    /// Auto/Full post-flip use Engine V2 router (same path as EngineV2 preset).
    #[test]
    fn auto_full_use_engine_v2_router() {
        let (runs, rules) = lattice_grid(50.0, 200.0, 5, 4, 70.0, 22.0);
        for preset in [TablePreset::Auto, TablePreset::Full] {
            let opts = TableOptions::from_preset(preset);
            assert!(opts.use_engine_v2, "{preset:?}");
            assert!(!opts.legacy_router, "{preset:?}");
            let tabs = detect_tables_page(0, &runs, &rules, &opts);
            assert!(!tabs.is_empty(), "{preset:?} should find grid");
            assert!(
                tabs.iter().any(|t| t.method == TableMethod::Lattice),
                "{preset:?} expected Lattice"
            );
            assert!(opts.use_engine_v2 && !opts.legacy_router, "{preset:?}");
        }
    }

    #[test]
    fn engine_v2_diagnostics_engine_path() {
        let (runs, rules) = lattice_grid(50.0, 200.0, 5, 4, 70.0, 22.0);
        let opts = TableOptions::from_preset(TablePreset::EngineV2);
        let (tabs, diag) =
            detect_tables_page_with_diagnostics(0, &runs, &rules, &opts, &[], 612.0, 792.0);
        assert!(!tabs.is_empty());
        assert_eq!(diag.engine_path, EnginePath::EngineV2);
    }

    #[test]
    fn presets() {
        assert!(!TableOptions::from_preset(TablePreset::Off).detect_tables);
        assert!(
            TableOptions::from_preset(TablePreset::LatticeOnly)
                .modes
                .lattice
        );
        assert!(TableOptions::from_preset(TablePreset::Full).modes.hybrid);
        assert!(
            TableOptions::from_preset(TablePreset::Auto)
                .advanced
                .exclusive_under_strong_lattice
        );
        assert_eq!(
            TableOptions::from_preset(TablePreset::Auto).modes.lattice,
            TableOptions::from_preset(TablePreset::Full).modes.lattice
        );
        // EngineV2 / Auto share exclusive router; EngineV2 enables shadow diagnostics.
        let v2 = TableOptions::from_preset(TablePreset::EngineV2);
        assert!(v2.detect_tables);
        assert!(v2.use_engine_v2);
        assert!(!v2.legacy_router);
        assert!(v2.shadow_diagnostics);
        assert!(v2.allow_auto_render);
        assert!(!v2.enable_full_page_render);
        let auto = TableOptions::from_preset(TablePreset::Auto);
        assert!(auto.use_engine_v2);
        assert!(!auto.legacy_router);
        // HighQuality = EngineV2 + full-page render request.
        let hq = TableOptions::from_preset(TablePreset::HighQuality);
        assert!(hq.use_engine_v2);
        assert!(hq.shadow_diagnostics);
        assert!(hq.allow_auto_render);
        assert!(hq.enable_full_page_render);
        assert!(TableOptions::default().allow_auto_render);
        // Fast: no render, no classic stream (G5.4 / G5.6).
        let fast = TableOptions::from_preset(TablePreset::Fast);
        assert!(fast.use_engine_v2);
        assert!(!fast.enable_full_page_render);
        assert!(!fast.allow_auto_render);
        assert!(!fast.allow_classic_stream);
        assert!(!TableOptions::from_preset(TablePreset::Auto).allow_classic_stream);
        assert!(TableOptions::product_field_count() <= 12);
        assert_eq!(PRODUCT_TABLE_OPTION_FIELDS.len(), 12);
    }

    #[test]
    fn page_evidence_and_shadow_diagnostics() {
        let (runs, rules) = lattice_grid(50.0, 200.0, 5, 4, 70.0, 22.0);
        let mut opts = TableOptions::from_preset(TablePreset::Auto);
        opts.shadow_diagnostics = true;
        let (tabs, diag) =
            detect_tables_page_with_diagnostics(0, &runs, &rules, &opts, &[], 612.0, 792.0);
        assert!(!tabs.is_empty());
        assert!(diag.vector_rule_count >= 2);
        assert_eq!(diag.engine_path, EnginePath::EngineV2);
        assert!(diag.method_mix.total() >= 1);
    }

    #[test]
    fn page_evidence_borrows_inputs_no_clone() {
        let (runs, rules) = lattice_grid(50.0, 200.0, 5, 4, 70.0, 22.0);
        let rasters = [RasterPage {
            width: 10,
            height: 8,
            pixels: vec![255; 80],
            scale_x: 1.0,
            scale_y: 1.0,
            origin_x: 0.0,
            origin_y: 0.0,
            y_down_pixels: true,
        }];
        let ev = page_evidence_from_inputs(0, 612.0, 792.0, &runs, &rules, &rasters);
        assert!(std::ptr::eq(ev.runs, runs.as_slice()));
        assert!(std::ptr::eq(ev.rules, rules.as_slice()));
        assert!(std::ptr::eq(ev.raster_pages, rasters.as_slice()));
        assert_eq!(ev.diagnostics.text_run_count, runs.len() as u32);
        assert_eq!(ev.diagnostics.vector_rule_count, rules.len() as u32);
        assert_eq!(ev.diagnostics.raster_page_count, 1);
    }

    #[test]
    fn page_evidence_owned_only_when_shadow_and_dump() {
        let (runs, rules) = lattice_grid(50.0, 200.0, 5, 4, 70.0, 22.0);
        let rasters = [RasterPage {
            width: 10,
            height: 8,
            pixels: vec![255; 80],
            scale_x: 1.0,
            scale_y: 1.0,
            origin_x: 0.0,
            origin_y: 0.0,
            y_down_pixels: true,
        }];
        let ev = page_evidence_from_inputs(0, 612.0, 792.0, &runs, &rules, &rasters);
        assert!(page_evidence_owned_if_dump(&ev, false, false).is_none());
        assert!(page_evidence_owned_if_dump(&ev, true, false).is_none());
        assert!(page_evidence_owned_if_dump(&ev, false, true).is_none());
        let owned = page_evidence_owned_if_dump(&ev, true, true).expect("dump clone");
        assert_eq!(owned.runs.len(), runs.len());
        assert_eq!(owned.rules.len(), rules.len());
        assert_eq!(owned.raster_meta, vec![(10, 8)]);
        assert!(owned.lines.segs.len() >= 2);
        // Product Auto/Fast detect does not construct evidence.
        let auto = TableOptions::from_preset(TablePreset::Auto);
        let fast = TableOptions::from_preset(TablePreset::Fast);
        assert!(!auto.shadow_diagnostics);
        assert!(!fast.shadow_diagnostics);
        assert!(!detect_tables_page(0, &runs, &rules, &auto).is_empty());
        assert!(!detect_tables_page(0, &runs, &rules, &fast).is_empty());
    }

    #[test]
    fn line_evidence_from_rules() {
        let rules = [rule(0.0, 0.0, 100.0, 0.0), rule(0.0, 0.0, 0.0, 50.0)];
        let le = LineEvidence::from_rules(&rules);
        assert_eq!(le.count_h(1.5), 1);
        assert_eq!(le.count_v(1.5), 1);
    }

    /// Product Auto/Full flipped to Engine V2 router (nested multi-table parity).
    #[test]
    fn auto_preset_uses_engine_v2_router() {
        let auto = TableOptions::from_preset(TablePreset::Auto);
        assert!(auto.use_engine_v2, "Auto uses Engine V2 router post-flip");
        assert!(
            !auto.legacy_router,
            "Auto legacy_router=false post-flip (set true to rollback)"
        );
        let full = TableOptions::from_preset(TablePreset::Full);
        assert!(full.use_engine_v2);
        assert!(!full.legacy_router);
    }

    /// Phase 16: rollback switch forces legacy path even when EngineV2 flags set.
    #[test]
    fn phase16_legacy_router_rollback() {
        let (runs, rules) = lattice_grid(50.0, 200.0, 5, 4, 70.0, 22.0);
        let mut opts = TableOptions::from_preset(TablePreset::EngineV2);
        assert!(opts.use_engine_v2);
        assert!(!opts.legacy_router);
        // Rollback: force legacy orchestrator
        opts.legacy_router = true;
        let (tabs, diag) =
            detect_tables_page_with_diagnostics(0, &runs, &rules, &opts, &[], 612.0, 792.0);
        assert!(!tabs.is_empty());
        assert_eq!(
            diag.engine_path,
            EnginePath::Legacy,
            "legacy_router=true must force engine_path=legacy"
        );
    }

    #[test]
    fn non_finite_inputs_are_ignored_by_the_public_api() {
        // SEC-7: NaN or infinite coordinates passed straight to the table API must not
        // panic a sort, and must not change what the finite input finds.
        let (runs, rules) = lattice_grid(72.0, 400.0, 3, 3, 80.0, 24.0);
        let opts = TableOptions::from_preset(TablePreset::Auto);
        let clean = detect_tables_page(0, &runs, &rules, &opts);
        assert!(!clean.is_empty());

        let mut bad_runs = runs.clone();
        let mut bad_rules = rules.clone();
        for i in 0..50 {
            let v = if i % 2 == 0 { f32::NAN } else { f32::INFINITY };
            bad_runs.push(tr("bad", v, 100.0 + i as f32, v, 110.0));
            bad_runs.insert(i, tr("bad", 10.0, v, 20.0, v));
            bad_rules.push(rule(v, 300.0, 500.0, v));
        }
        let noisy = detect_tables_page(0, &bad_runs, &bad_rules, &opts);
        let shape = |t: &[Table]| t.iter().map(|t| (t.rows, t.cols)).collect::<Vec<_>>();
        assert_eq!(shape(&noisy), shape(&clean));
        let with_size = detect_tables_page_with_raster(
            0,
            &bad_runs,
            &bad_rules,
            &opts,
            &[],
            Some((f32::NAN, f32::INFINITY)),
        );
        assert_eq!(shape(&with_size), shape(&clean));
    }

    #[test]
    fn detection_stops_past_the_item_cap() {
        // SEC-17: a page past MAX_TABLE_DETECT_ITEMS gets no detection (it took 33 s at
        // 200,000 runs); up to the cap, the same grid is found as before.
        let (mut runs, rules) = lattice_grid(72.0, 400.0, 3, 3, 80.0, 24.0);
        let opts = TableOptions::from_preset(TablePreset::Auto);
        let clean = detect_tables_page(0, &runs, &rules, &opts);
        assert!(!clean.is_empty());
        let filler = MAX_TABLE_DETECT_ITEMS - runs.len();
        runs.extend((0..filler).map(|i| tr("x", 1e5 + i as f32, 10.0, 1e5 + i as f32 + 4.0, 20.0)));
        assert_eq!(runs.len(), MAX_TABLE_DETECT_ITEMS);
        assert!(!exceeds_detection_cap(runs.len(), rules.len()));
        runs.push(tr("x", 9e5, 10.0, 9e5 + 4.0, 20.0));
        assert!(exceeds_detection_cap(runs.len(), rules.len()));
        assert!(detect_tables_page(0, &runs, &rules, &opts).is_empty());
    }
}
