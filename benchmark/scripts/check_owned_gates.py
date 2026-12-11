#!/usr/bin/env python3
"""Owned quality gates: discipline, fp_strict, baseline floors, per-doc floors, nested doc 42.

Floors come from freezes/owned_gates_v1.json, set from the g4_baseline freeze (BASE-2).
The g2 freeze and owned_gates_v0.json are kept for history only.

The CI merge bar. Never loads ICDAR files (H8). `benchmark/scripts/validate.py output`
runs this on fresh results, as CI does. Results aren't committed (VLD-10): with no
arguments it reads the last local run of each suite under real_track/results.

  python3 benchmark/scripts/check_owned_gates.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
RT = BENCH / "real_track"
REPO = BENCH.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from env_record import engine_tree_hash  # noqa: E402
from metriclib.tables import SCORER_VERSION  # noqa: E402


def load(p: Path):
    """Parsed JSON, or None when the file is missing, unreadable or not JSON (CHK-9)."""
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def check_provenance(name: str, result: dict, *, scored: bool, results: list) -> None:
    """CHK-3: results must come from preset auto, the current engine and the current scorer.

    The engine check compares the hash of the engine sources recorded with the results
    against the checkout, so results produced before an engine change are rejected.
    """
    env = result.get("environment") or {}
    if not env:
        results.append(ok(f"{name}: environment record present", False, "rerun the suite (MET-13)"))
        return
    results.append(ok(f"{name}: preset is auto", env.get("preset") == "auto", f"preset={env.get('preset')}"))
    current = engine_tree_hash()
    recorded = env.get("engine_tree_hash")
    results.append(
        ok(
            f"{name}: produced by the current engine sources",
            recorded is not None and recorded == current,
            "match" if recorded == current else f"stale: recorded {str(recorded)[:12]}, checkout {str(current)[:12]}; rerun the suites",
        )
    )
    if scored:
        results.append(
            ok(
                f"{name}: scored with the current scorer",
                result.get("scorer_version") == SCORER_VERSION,
                f"scorer_version={result.get('scorer_version')}, current {SCORER_VERSION}",
            )
        )


def structure_docs(struct: dict) -> list:
    if not struct:
        return []
    if struct.get("runs"):
        return struct["runs"][0].get("documents") or []
    return struct.get("documents") or []


def ok(name, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail else ""))
    return bool(cond)


def _core_structure_stats(struct, freeze):
    """Per-doc means over the freeze's core docs, plus the core docs missing or failed.

    Core docs are every doc in the freeze (`documents`; the retired g2 freeze used
    `documents_auto`).
    """
    if not struct or not freeze:
        return None
    frozen = freeze.get("documents") or freeze.get("documents_auto") or []
    core_ids = [d.get("id") for d in frozen if d.get("id")]
    by_id = {d.get("id"): d for d in structure_docs(struct)}
    missing = [i for i in core_ids if i not in by_id]
    failed = [i for i in core_ids if i in by_id and by_id[i].get("status") != "ok"]
    docs = [by_id[i] for i in core_ids if i in by_id and by_id[i].get("status") == "ok"]
    cells, dets, det_ious = [], [], []
    for d in docs:
        m = d.get("metrics") or {}
        if (m.get("cell") or {}).get("f1") is not None:
            cells.append(m["cell"]["f1"])
        if (m.get("detection_count") or {}).get("f1") is not None:
            dets.append(m["detection_count"]["f1"])
        di = m.get("detection_iou") or {}
        if isinstance(di, dict) and di.get("f1") is not None:
            det_ious.append(di["f1"])

    def mean(xs):
        return sum(xs) / len(xs) if xs else None

    return {
        "n_core": len(core_ids),
        "n": len(docs),
        "missing": missing,
        "failed": failed,
        "mean_cell_f1": mean(cells),
        "mean_det_count_f1": mean(dets),
        "mean_det_iou_f1": mean(det_ious),
    }


def _freeze_doc(freeze, doc_id: str) -> dict:
    for d in (freeze or {}).get("documents") or (freeze or {}).get("documents_auto") or []:
        if d.get("id") == doc_id:
            return d
    return {}


def _floor(floors: dict, key: str) -> float | None:
    v = (floors.get("floors") or {}).get(key)
    return float(v) if v is not None else None


def per_doc_drops(struct, freeze, max_drop: float, exceptions: dict) -> list[str]:
    """CHK-7: docs whose cell F1 fell more than max_drop below the freeze, minus exceptions.

    An exception names the doc and gives a reason in per_doc_exceptions.json, committed in
    the PR that causes the drop.
    """
    live = {d.get("id"): d for d in structure_docs(struct)}
    drops = []
    for f in (freeze or {}).get("documents") or []:
        base = f.get("cell_f1")
        d = live.get(f.get("id"))
        if base is None or d is None or d.get("status") != "ok":
            continue  # missing and failed docs fail CHK-1
        cell = ((d.get("metrics") or {}).get("cell") or {}).get("f1")
        if cell is None:
            cell = 0.0
        if cell < base - max_drop and f["id"] not in exceptions:
            drops.append(f"{f['id']} {base:.3f} -> {cell:.3f}")
    return drops


def gate_owned_only(
    *,
    discipline_path: Path | None = None,
    fp_path: Path | None = None,
    structure_path: Path | None = None,
    freeze_path: Path | None = None,
    floors_path: Path | None = None,
) -> bool:
    """ICDAR-free merge bar (H8/H21). Must not load any ICDAR artifacts."""
    print("=== OWNED-ONLY (H21; ICDAR is not a gate) ===")
    floors = load(floors_path or (RT / "freezes" / "owned_gates_v1.json"))
    freeze = load(freeze_path or (RT / "freezes" / "g4_baseline.json"))
    disc = load(discipline_path or (RT / "results" / "detect_discipline_latest.json"))
    fp = load(fp_path or (RT / "results" / "real_fp_strict_latest.json"))
    struct = load(structure_path or (RT / "results" / "real_structure_latest.json"))
    results = []
    results.append(ok("owned gate floors present", floors is not None))
    if not floors:
        return False

    disc_cfg = floors.get("discipline") or {}
    exact_min = float(disc_cfg.get("exact_count_rate_min", _floor(floors, "exact_count_rate") or 0.88))
    over_max = float(disc_cfg.get("over_doc_rate_max", _floor(floors, "over_doc_rate") or 0.12))
    under_max = float(disc_cfg.get("under_doc_rate_max", over_max))
    if not disc or not (disc.get("summary") or {}).get("n_docs"):
        results.append(ok("discipline results present and non-empty", False, "run validate.py output, or pass --discipline"))
    else:
        s = disc.get("summary") or {}
        check_provenance("discipline", disc, scored=False, results=results)
        n_docs, n_scored = int(s.get("n_docs") or 0), int(s.get("n_scored") or 0)
        results.append(
            ok(
                "discipline: every doc scored",
                n_scored == n_docs,
                f"{n_scored}/{n_docs} scored" + (f"; failed {s.get('failed_ids')}" if n_scored != n_docs else ""),
            )
        )
        results.append(
            ok(
                f"discipline exact_count_rate >= {exact_min}",
                float(s.get("exact_count_rate") or 0) >= exact_min,
                f"{s.get('exact_count_rate')}",
            )
        )
        results.append(
            ok(
                f"discipline over_doc_rate <= {over_max}",
                float(s.get("over_doc_rate") if s.get("over_doc_rate") is not None else 1) <= over_max,
                f"{s.get('over_doc_rate')}",
            )
        )
        # Gated separately so over- and under-counts can't cancel (CHK-4).
        results.append(
            ok(
                f"discipline under_doc_rate <= {under_max}",
                float(s.get("under_doc_rate") if s.get("under_doc_rate") is not None else 1) <= under_max,
                f"{s.get('under_doc_rate')}",
            )
        )

    fp_cfg = floors.get("fp_strict") or {}
    zero_min = float(fp_cfg.get("zero_rate_min", _floor(floors, "fp_strict_zero_rate") or 1.0))
    n_fp_req = int(fp_cfg.get("n", 7))
    if not fp or not (fp.get("summary") or {}).get("n_docs"):
        results.append(ok("fp_strict results present and non-empty", False, "run validate.py output, or pass --fp-strict"))
    else:
        fs = fp.get("summary") or {}
        n_docs = int(fs.get("n_docs") or 0)
        check_provenance("fp_strict", fp, scored=False, results=results)
        results.append(
            ok(
                "fp_strict: every doc scored",
                int(fs.get("n_scored") or 0) == n_docs,
                f"{fs.get('n_scored')}/{n_docs} scored" + (f"; failed {fs.get('failed_ids')}" if fs.get("failed_ids") else ""),
            )
        )
        results.append(
            ok(
                f"fp_strict n_docs >= {n_fp_req}",
                n_docs >= n_fp_req,
                f"n={n_docs}",
            )
        )
        results.append(
            ok(
                f"fp_strict zero_rate >= {zero_min}",
                float(fs.get("fp_zero_rate") or 0) >= zero_min,
                f"{fs.get('fp_zero_rate')}",
            )
        )

    if not freeze:
        results.append(ok("baseline freeze present", False))
        return all(results)

    if not structure_docs(struct):
        results.append(ok("real_structure results present and non-empty", False, "run validate.py output, or pass --structure"))
    else:
        check_provenance("real_structure", struct, scored=True, results=results)
    core = _core_structure_stats(struct, freeze)
    if not core:
        results.append(ok("real_structure core stats", False, "missing structure results or freeze core ids"))
    else:
        # CHK-1: a core doc that is absent or failed would otherwise just drop out of the mean.
        results.append(
            ok(
                "real_structure: every core doc present and scored",
                not core["missing"] and not core["failed"],
                f"{core['n']}/{core['n_core']} ok"
                + (f"; missing {core['missing']}" if core["missing"] else "")
                + (f"; failed {core['failed']}" if core["failed"] else ""),
            )
        )
        cell_floor = _floor(floors, "mean_cell_f1")
        det_floor = _floor(floors, "mean_det_count_f1")
        cell = core.get("mean_cell_f1")
        det = core.get("mean_det_count_f1")
        results.append(
            ok(
                f"mean cell F1 over core docs >= floor ({cell_floor:.4f})",
                cell is not None and cell >= cell_floor,
                f"{cell} vs floor {cell_floor:.4f} (n_core={core.get('n')})",
            )
        )
        results.append(
            ok(
                f"mean det count F1 over core docs >= floor ({det_floor:.4f})",
                det is not None and det >= det_floor,
                f"{det} vs floor {det_floor:.4f}",
            )
        )
        iou_floor = _floor(floors, "mean_det_iou_f1")
        iou = core.get("mean_det_iou_f1")
        if iou_floor is not None:
            # A floor with no live value fails rather than being skipped (CHK-9).
            results.append(
                ok(
                    f"mean det IoU F1 over core docs >= floor ({iou_floor:.4f})",
                    iou is not None and iou >= iou_floor,
                    f"{iou} vs floor {iou_floor:.4f}",
                )
            )

    per_doc = floors.get("per_doc") or {}
    if per_doc and struct and freeze:
        exceptions = load(RT / "freezes" / per_doc.get("exceptions_file", "per_doc_exceptions.json")) or {}
        drops = per_doc_drops(struct, freeze, float(per_doc.get("cell_f1_max_drop", 0.05)), exceptions.get("documents") or {})
        results.append(
            ok(
                f"no doc's cell F1 fell more than {per_doc.get('cell_f1_max_drop', 0.05)} below the freeze (CHK-7)",
                not drops,
                "; ".join(drops) if drops else f"{len(exceptions.get('documents') or {})} named exceptions",
            )
        )

    nest = floors.get("nested_doc_42") or {}
    nest_id = nest.get("id") or "42_real_insurance_italian"
    nest_n = int(nest.get("n_tables", 2))
    found_42 = False
    if struct:
        for d in structure_docs(struct):
            if d.get("id") != nest_id:
                continue
            found_42 = True
            m = d.get("metrics") or {}
            dc = m.get("detection_count") or {}
            n_pred = dc.get("predicted", m.get("n_pred"))
            results.append(
                ok(
                    f"nested doc 42 still {nest_n} tables",
                    n_pred == nest_n,
                    f"pred={n_pred}",
                )
            )
            freeze_42 = nest.get("freeze_cell_f1")
            if freeze_42 is None:
                freeze_42 = _freeze_doc(freeze, nest_id).get("cell_f1")
            if freeze_42 is not None:
                band42 = float(nest.get("cell_f1_band", 0.05))
                live_cell = (m.get("cell") or {}).get("f1")
                floor42 = float(freeze_42) - band42
                results.append(
                    ok(
                        f"nested doc 42 cell F1 >= freeze_42 − {band42}",
                        live_cell is not None and live_cell >= floor42,
                        f"{live_cell} vs floor {floor42:.4f} (freeze={freeze_42})",
                    )
                )
            break
    if not found_42:
        results.append(ok("nested doc 42 present in structure latest", False, nest_id))

    print("  [INFO] ICDAR is not a gate (H8)")
    return all(results)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--discipline", type=Path, default=None, help="Override detect_discipline JSON")
    ap.add_argument("--fp-strict", type=Path, default=None, help="Override fp_strict JSON")
    ap.add_argument("--structure", type=Path, default=None, help="Override real_structure JSON")
    ap.add_argument("--freeze", type=Path, default=None, help="Override the g4_baseline freeze JSON")
    ap.add_argument("--owned-gates", type=Path, default=None, help="Override owned_gates_v1.json")
    args = ap.parse_args()
    passed = gate_owned_only(
        discipline_path=args.discipline,
        fp_path=args.fp_strict,
        structure_path=args.structure,
        freeze_path=args.freeze,
        floors_path=args.owned_gates,
    )
    print("RESULT:", "PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
