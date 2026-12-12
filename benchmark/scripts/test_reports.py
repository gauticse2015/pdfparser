#!/usr/bin/env python3
"""Tests for the TA-2 reports: missed-cell causes, row-tolerant cells, change report,
default-output report helpers, accuracy means and the ICDAR report.

No PDF or binary required. Exit 0 on success, 1 on failure.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
sys.argv = sys.argv[:1]  # run_accuracy_benchmark parses argv on import of some helpers

import compare_structure_results as C  # noqa: E402
import metrics as M  # noqa: E402
import run_output_report as O  # noqa: E402
from metriclib import tables as T  # noqa: E402


def approx(a: float, b: float, eps: float = 1e-9) -> bool:
    return abs(a - b) <= eps


# ---- MET-10: why cells were missed ------------------------------------------------------

def test_missed_cell_categories() -> None:
    gold = [["a b", "x", "c", "q"], ["1", "2", "3", "4"], ["zz", "y", "k", "m"]]
    pred = [["ab", "xc", "", "q"], ["", "1", "3", "4"], ["", "y", "k", "m"]]
    c = T.classify_missed_cells(gold, pred)
    assert c["whitespace_only"] == 1, c  # "a b" vs "ab"
    assert c["glued"] == 1, c  # "x" inside "xc"
    assert c["glued_other_column"] == 1, c  # "c" inside "xc", another column
    assert c["wrong_column"] == 1, c  # "1" in the right row, wrong column
    assert c["absent"] == 2, c  # "2" and "zz" are nowhere


def test_row_shift_and_no_pair() -> None:
    gold = [["h"], ["a"], ["b"]]
    pred = [["h"], ["x"], ["a"], ["b"]]
    assert T.classify_missed_cells(gold, pred)["row_shift"] == 2
    assert T.classify_missed_cells(gold, None)["absent"] == 3


def test_missed_cells_reported_per_doc() -> None:
    acc = M.table_accuracy([[["a", "q"]]], {"expected_tables": [{"cells": [["a", "b"]]}, {"cells": [["z"]]}]})
    assert acc["cell"]["missed_cells"]["absent"] == 2, acc["cell"]["missed_cells"]


# ---- MET-11: row-tolerant cells -----------------------------------------------------------

def test_one_inserted_row_costs_one_row() -> None:
    g = {"expected_tables": [{"cells": [["h1", "h2"], ["a", "1"], ["b", "2"], ["c", "3"]]}]}
    p = [[["h1", "h2"], ["note", ""], ["a", "1"], ["b", "2"], ["c", "3"]]]
    cell = M.table_accuracy(p, g)["cell"]
    assert cell["f1"] < 0.3, cell["f1"]
    tol = cell["row_tolerant"]
    assert (tol["tp"], tol["fp"], tol["fn"]) == (8, 1, 0), tol


def test_row_tolerant_equals_strict_when_aligned() -> None:
    g = {"expected_tables": [{"cells": [["a", "b"], ["c", "d"]]}]}
    cell = M.table_accuracy([[["a", "x"], ["c", "d"]]], g)["cell"]
    assert (cell["tp"], cell["fp"], cell["fn"]) == tuple(cell["row_tolerant"][k] for k in ("tp", "fp", "fn"))


def test_row_tolerant_counts_unmatched_tables() -> None:
    g = {"expected_tables": [{"cells": [["a"]]}]}
    cell = M.table_accuracy([[["a"]], [["x", "y"]]], g)["cell"]
    assert cell["row_tolerant"]["fp"] == 2


# ---- MET-20: change report -------------------------------------------------------------

def _structure(docs: dict) -> dict:
    return {"runs": [{"documents": [
        {"id": i, "status": "ok", "metrics": {"cell": {"f1": c}, "structure": {"shape_exact_rate": s},
                                              "detection_count": {"f1": 1.0}, "n_pred": n}}
        for i, (c, s, n) in docs.items()]}]}


def test_change_report_sorted_by_impact() -> None:
    with tempfile.TemporaryDirectory() as td:
        before, after = Path(td) / "b.json", Path(td) / "a.json"
        before.write_text(json.dumps(_structure({"x": (0.9, 1.0, 1), "y": (0.5, 1.0, 1), "z": (0.7, 1.0, 1)})))
        after.write_text(json.dumps(_structure({"x": (0.85, 1.0, 1), "y": (0.9, 1.0, 1), "z": (0.7, 1.0, 1)})))
        rows = C.changes(C.doc_values(before), C.doc_values(after))
    assert [r["id"] for r in rows] == ["y", "x"], rows
    assert approx(rows[0]["d_cell"], 0.4)


def test_change_report_reads_freeze_and_flags_missing() -> None:
    with tempfile.TemporaryDirectory() as td:
        freeze, after = Path(td) / "f.json", Path(td) / "a.json"
        freeze.write_text(json.dumps({"documents_auto": [{"id": "x", "cell_f1": 0.5, "shape_exact_rate": 1.0, "det_f1": 1.0, "n_pred": 1}]}))
        after.write_text(json.dumps(_structure({"x": (0.5, 1.0, 1), "w": (0.1, 0.0, 1)})))
        rows = C.changes(C.doc_values(freeze), C.doc_values(after))
    assert [r["id"] for r in rows] == ["w"] and rows[0]["note"] == "only in after", rows


# ---- MET-18 and MET-19 helpers -----------------------------------------------------------

def test_output_report_helpers() -> None:
    assert O.stitched_pages({"notes": ["lattice", "stitched_pages=14"]}) == 14
    assert O.stitched_pages({"notes": []}) == 1
    top = {"page": 0, "bbox": {"x0": 0, "y1": 700}}
    low = {"page": 0, "bbox": {"x0": 0, "y1": 100}}
    nxt = {"page": 1, "bbox": {"x0": 0, "y1": 800}}
    keys = [O.reading_order_key(t) for t in (top, low, nxt)]
    assert keys == sorted(keys)
    assert [O.reading_order_key(t) for t in (low, top)] != sorted(O.reading_order_key(t) for t in (low, top))
    assert O.outlier_pages({0: 1, 1: 1, 2: 9}) == [2]
    assert O.outlier_pages({0: 2, 1: 3}) == []


# ---- MET-16: accuracy means ----------------------------------------------------------

def test_accuracy_crash_scores_zero_and_skip_is_excluded() -> None:
    import run_accuracy_benchmark as A

    applicable = {"overall_score": 50.0, "table_cell_f1": 0.5, "links_f1": None}
    crashed = A.crash_row({"library": "a", "success": False}, applicable)
    assert crashed["overall_score"] == 0.0 and crashed["table_cell_f1"] == 0.0 and crashed["links_f1"] is None
    rows = [
        {"library": "a", "success": True, "overall_score": 100.0},
        crashed,
        {"library": "b", "success": True, "overall_score": 100.0},
        {"library": "b", "success": True, "skipped": True, "overall_score": None},
    ]
    s = A.aggregate(rows)
    assert s["a"]["overall_score_mean"] == 50.0 and s["a"]["n_failed"] == 1
    assert s["b"]["overall_score_mean"] == 100.0 and s["b"]["n_skipped"] == 1


# ---- MET-17: ICDAR report ------------------------------------------------------------

def test_icdar_scores_consider_recall() -> None:
    import run_icdar_competitive as I

    score = I.load_score_fn(None)
    t = [["a", "b"], ["1", "2"]]
    r = score({"d": {1: [t]}}, {"d": {1: [t, [["x"]]]}})
    assert approx(r["teds"], 0.5) and approx(r["teds_matched"], 1.0)
    assert approx(r["row"], 0.5) and approx(r["col"], 0.5) and r["n_gold_tables"] == 2


# ---- Peer adapters: empty cells -----------------------------------------------------------

class _FakeFrame:
    """Just enough of a pandas DataFrame for the adapters: .values.tolist()."""

    def __init__(self, rows):
        self._rows = rows

    @property
    def values(self):
        return self

    def tolist(self):
        return self._rows


def test_peer_adapters_read_empty_cells_as_blank() -> None:
    # pandas writes an empty cell as float NaN; it was scored as the text "nan".
    import run_benchmark as B
    import run_icdar_competitive as I

    nan = float("nan")
    grid = B._df_to_grid(_FakeFrame([["a", nan], [None, 2]]))
    assert grid == [["a", ""], ["", "2"]], grid
    assert I._grid([["a", nan], [None, "b"]]) == [["a", ""], ["", "b"]]


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
        except AssertionError as e:
            failed += 1
            print(f"FAIL  {t.__name__}: {e}", file=sys.stderr)
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"ERR   {t.__name__}: {type(e).__name__}: {e}", file=sys.stderr)
    if failed:
        print(f"test_reports: {failed}/{len(tests)} failed", file=sys.stderr)
        return 1
    print(f"test_reports: OK ({len(tests)} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
