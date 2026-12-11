#!/usr/bin/env python3
"""Tests for table scoring: cell matching, alignment, table pairing and IoU (CHK-8).

Each test states the behaviour it pins down, so a scorer change that breaks it fails here.
No PDF or binary required. Exit 0 on success, 1 on failure.
"""
from __future__ import annotations

import itertools
import random
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import metrics as M  # noqa: E402
from metriclib import tables as T  # noqa: E402
from metriclib.text import normalize_cell, normalize_numeric_soft  # noqa: E402
import run_real_structure as R  # noqa: E402


def approx(a: float, b: float, eps: float = 1e-9) -> bool:
    return abs(a - b) <= eps


def gold(*tables: list[list[str]]) -> dict:
    return {"expected_tables": [{"cells": t} for t in tables], "expected_table_count": len(tables)}


def cell(pred: list, g: dict) -> dict:
    return M.table_accuracy(pred, g)["cell"]


# ---- MET-1: wrong text is both FP and FN --------------------------------------------

def test_wrong_text_is_fp_and_fn() -> None:
    c = cell([[["a", "X"], ["Y", "Z"]]], gold([["a", "b"], ["c", "d"]]))
    assert (c["tp"], c["fp"], c["fn"]) == (1, 3, 3), c
    assert approx(c["precision"], 0.25) and approx(c["recall"], 0.25) and approx(c["f1"], 0.25)


def test_missing_cell_is_fn_only() -> None:
    acc = M.table_accuracy([[["a", ""], ["c", "d"]]], gold([["a", "b"], ["c", "d"]]))
    c, t = acc["cell"], acc["per_table"][0]
    assert (c["tp"], c["fp"], c["fn"]) == (3, 0, 1), c
    # Per-table rates use the same counts: precision 3/3, recall 3/4.
    assert approx(t["cell_precision"], 1.0) and approx(t["cell_recall"], 0.75), t
    assert approx(t["cell_f1"], 2 * 0.75 / 1.75)


def test_extra_cell_inside_grid_is_fp_only() -> None:
    c = cell([[["a", "b"], ["c", "x"]]], gold([["a", "b"], ["c", ""]]))
    assert (c["tp"], c["fp"], c["fn"]) == (3, 1, 0), c


def test_perfect_table_scores_one() -> None:
    c = cell([[["a", "b"], ["c", "d"]]], gold([["a", "b"], ["c", "d"]]))
    assert approx(c["f1"], 1.0) and c["fp"] == 0 and c["fn"] == 0


# ---- MET-2: content outside the gold grid, and unmatched tables, are FP -------------

def test_junk_rows_and_columns_are_fp() -> None:
    pred = [[["a", "b", "junk"], ["c", "d", ""], ["j", "k", "l"]]]
    c = cell(pred, gold([["a", "b"], ["c", "d"]]))
    assert (c["tp"], c["fp"], c["fn"]) == (4, 4, 0), c
    assert c["f1"] < 1.0


def test_extra_column_is_not_free() -> None:
    pred = [[["a", "b", "1"], ["c", "d", "2"]]]
    acc = M.table_accuracy(pred, gold([["a", "b"], ["c", "d"]]))
    assert acc["cell"]["fp"] == 2, acc["cell"]
    assert acc["per_table"][0]["pred_outside_gold_grid"] == 2


def test_unmatched_pred_table_is_fp() -> None:
    pred = [[["a", "b"], ["c", "d"]], [["x", "y"], ["z", ""]]]
    acc = M.table_accuracy(pred, gold([["a", "b"], ["c", "d"]]))
    assert acc["cell"]["fp"] == 3 and acc["cell"]["unmatched_pred_fp"] == 3, acc["cell"]
    assert acc["unmatched_pred_tables"] == [{"pred_index": 1, "pred_shape": [2, 2], "fp": 3}]


def test_doc_f1_denominator_is_fixed() -> None:
    # 2*TP + FP + FN equals gold plus predicted non-empty cells, whatever the pairing.
    g = gold([["a", "b"], ["c", "d"]], [["1", "2"]])
    pred = [[["1", "2"], ["x", ""]], [["a", "q"], ["c", "d"]], [["zz"]]]
    c = cell(pred, g)
    assert 2 * c["tp"] + c["fp"] + c["fn"] == 6 + 8, c


# ---- MET-3: optimal pairing ---------------------------------------------------------

def test_small_gold_first_does_not_steal_the_only_pred() -> None:
    # Doc 33's case: two small golds come first; the engine finds only the main grid.
    small_a = [["", "x"], ["p", "1"]]
    small_b = [["", "y"], ["q", "2"]]
    main = [["name", "vote"], ["ann", "yes"], ["bob", "no"]]
    acc = M.table_accuracy([main], gold(small_a, small_b, main))
    pairs = {t["gold_index"]: t["pred_index"] for t in acc["per_table"]}
    assert pairs == {0: -1, 1: -1, 2: 0}, pairs
    assert acc["cell"]["tp"] == 6


def test_pairing_beats_greedy_order() -> None:
    # Greedy in gold order gives gold 0 its best table, P0, and leaves gold 1 with P1 (tp 0).
    # The best total pairs gold 0 with P1 and gold 1 with P0.
    g0 = [["a", "b", "c", "d"]]
    g1 = [["a", "b", "c", "d", "e", "f"]]
    p0 = [["a", "b", "c", "d", "e", "f"]]
    p1 = [["a", "b", "c", "x"]]
    acc = M.table_accuracy([p0, p1], gold(g0, g1))
    pairs = {t["gold_index"]: t["pred_index"] for t in acc["per_table"]}
    assert pairs == {0: 1, 1: 0}, pairs
    assert acc["cell"]["tp"] == 3 + 6


def test_pairing_is_order_independent() -> None:
    g0 = [["a", "b"], ["c", "d"]]
    g1 = [["1", "2", "3"]]
    p_a, p_b = [["1", "2", "3"]], [["a", "b"], ["c", "x"]]
    one = cell([p_a, p_b], gold(g0, g1))
    two = cell([p_b, p_a], gold(g0, g1))
    assert (one["tp"], one["fp"], one["fn"]) == (two["tp"], two["fp"], two["fn"])


def test_shape_breaks_ties_only() -> None:
    g = [["a", "b"], ["c", "d"]]
    same_tp_wrong_shape = [["a", "b", ""], ["c", "d", ""], ["", "", ""]]
    exact = [["a", "b"], ["c", "d"]]
    acc = M.table_accuracy([same_tp_wrong_shape, exact], gold(g))
    assert acc["per_table"][0]["pred_index"] == 1


def test_more_text_beats_exact_shape() -> None:
    g = [["a", "b"], ["c", "d"]]
    exact_shape_one_tp = [["a", "x"], ["y", "z"]]
    wrong_shape_two_tp = [["a", "b", ""], ["", "", ""], ["", "", ""]]
    acc = M.table_accuracy([exact_shape_one_tp, wrong_shape_two_tp], gold(g))
    assert acc["per_table"][0]["pred_index"] == 1 and acc["per_table"][0]["tp"] == 2, acc["per_table"]


def test_no_pair_without_a_true_positive() -> None:
    acc = M.table_accuracy([[["x", "y"], ["z", "w"]]], gold([["a", "b"], ["c", "d"]]))
    assert acc["per_table"][0]["pred_index"] == -1
    assert acc["structure"]["shape_exact_rate"] == 0.0


def test_assignment_matches_brute_force() -> None:
    rng = random.Random(7)
    for _ in range(300):
        n, m = rng.randint(1, 4), rng.randint(1, 5)
        w = [[float(rng.randint(0, 9)) for _ in range(m)] for _ in range(n)]
        got = T._max_weight_assignment(w)
        assert len(got) == n and len({c for c in got if c >= 0}) == len([c for c in got if c >= 0])
        total = sum(w[r][c] for r, c in enumerate(got) if c >= 0)
        best = 0.0
        cols = list(range(m)) + [-1] * n
        for perm in itertools.permutations(cols, n):
            used = [c for c in perm if c >= 0]
            if len(used) != len(set(used)):
                continue
            best = max(best, sum(w[r][c] for r, c in enumerate(perm) if c >= 0))
        assert approx(total, best), (w, got, total, best)


# ---- MET-4 and MET-5: normalization --------------------------------------------------

def test_dashes_match() -> None:
    forms = ["2020-2021", "2020–2021", "2020—2021", "2020−2021"]
    assert len({normalize_cell(f) for f in forms}) == 1
    c = cell([[["−", "a–b"]]], gold([["-", "a-b"]]))
    assert c["tp"] == 2


def test_units_are_respected() -> None:
    assert not T._cell_match(normalize_cell("100%"), normalize_cell("$100"))
    assert not T._cell_match(normalize_cell("100%"), normalize_cell("100"))
    assert not T._cell_match(normalize_cell("$100"), normalize_cell("100"))


def test_decimal_comma_is_not_a_thousands_separator() -> None:
    assert not T._cell_match(normalize_cell("1,5"), normalize_cell("15"))
    assert normalize_numeric_soft("1,5") == ""


def test_thousands_separators_match() -> None:
    for a, b in [("98 452", "98452"), ("98,452", "98452"), ("1,234,567", "1234567"), ("$1,234.50", "$1234.50")]:
        assert T._cell_match(normalize_cell(a), normalize_cell(b)), (a, b)


def test_accounting_negative_matches_minus() -> None:
    assert T._cell_match(normalize_cell("(1,234)"), normalize_cell("-1234"))
    assert not T._cell_match(normalize_cell("(1,234)"), normalize_cell("1234"))


def test_text_is_not_numeric() -> None:
    assert normalize_numeric_soft("foo, bar") == ""
    assert not T._cell_match(normalize_cell("foo, bar"), normalize_cell("foo bar"))


# ---- MET-8 and MET-22 -----------------------------------------------------------------

def test_degenerate_gold_is_skipped() -> None:
    g = {"expected_tables": [{"cells": []}, {"cells": [["a"]]}], "expected_table_count": 2}
    acc = M.table_accuracy([[["a"]]], g)
    assert acc["degenerate_gold_tables"] == [0]
    assert acc["per_table"][0]["gold_index"] == 1 and acc["cell"]["tp"] == 1
    assert approx(acc["cell"]["f1"], 1.0)


def test_all_degenerate_gold_skips_cells() -> None:
    g = {"expected_tables": [{"cells": [["", ""]]}], "expected_table_count": 1}
    acc = M.table_accuracy([[["a"]]], g)
    assert acc["cell"]["skipped"] and acc["structure"]["skipped"]


def test_containment_does_not_match() -> None:
    assert not T._cell_match("total revenue", "total")
    assert not T._cell_match("total", "total revenue")
    c = cell([[["a b", ""]]], gold([["a", "b"]]))
    assert c["tp"] == 0


def test_scorer_version_reported() -> None:
    assert M.table_accuracy([], gold([["a"]]))["scorer_version"] == T.SCORER_VERSION >= 2


# ---- IoU detection ----------------------------------------------------------------

def box(x0: float, y0: float, x1: float, y1: float, page: int = 0) -> dict:
    return {"page": page, "bbox": {"x0": x0, "y0": y0, "x1": x1, "y1": y1}}


def test_iou_contention_finds_both_pairs() -> None:
    # P0 overlaps G0 best and G1 enough; P1 overlaps only G0. Greedy by IoU pairs P0-G0
    # and leaves P1 unmatched; the right answer is P0-G1 and P1-G0.
    g = [box(0, 0, 100, 100), box(20, 0, 120, 100)]
    p = [box(5, 0, 105, 100), box(0, 0, 70, 100)]
    m = M.table_detection_metrics_iou(p, g, iou_thresh=0.5)
    assert m["tp"] == 2 and m["fp"] == 0 and m["fn"] == 0, m


def test_iou_prefers_more_pairs_over_higher_total() -> None:
    # Below the usual threshold, one strong pair (0.82) can outweigh two weak ones
    # (0.33 + 0.45). Detection counts matches, so the two weak pairs must win.
    g = [box(0, 0, 100, 100), box(60, 0, 160, 100)]
    p = [box(10, 0, 110, 100), box(0, 0, 45, 100)]
    m = M.table_detection_metrics_iou(p, g, iou_thresh=0.3)
    assert m["tp"] == 2, m


def test_count_detection_counts_extra_tables() -> None:
    m = M.table_detection_metrics(3, 1)
    assert (m["tp"], m["fp"], m["fn"]) == (1, 2, 0) and approx(m["precision"], 1 / 3), m
    m = M.table_detection_metrics(1, 3)
    assert (m["tp"], m["fp"], m["fn"]) == (1, 0, 2) and approx(m["recall"], 1 / 3), m
    m = M.table_detection_metrics(0, 0)
    assert approx(m["f1"], 1.0)


# ---- score_doc ------------------------------------------------------------------------

def test_score_doc_keeps_gold_pages_only() -> None:
    g = {"expected_tables": [{"page": 0, "cells": [["a"]], "bbox": {"x0": 0, "y0": 0, "x1": 10, "y1": 10}}],
         "expected_table_count": 1}
    preds = [
        {"page": 0, "cells": [["a"]], "bbox": {"x0": 0, "y0": 0, "x1": 10, "y1": 10}},
        {"page": 3, "cells": [["z"]], "bbox": {"x0": 0, "y0": 0, "x1": 10, "y1": 10}},
    ]
    s = R.score_doc(g, preds)
    assert s["n_pred"] == 1 and approx(s["cell"]["f1"], 1.0) and s["detection_iou"]["tp"] == 1


def test_score_doc_counts_wrong_text() -> None:
    g = {"expected_tables": [{"page": 0, "cells": [["a", "b"]]}], "expected_table_count": 1}
    s = R.score_doc(g, [{"page": 0, "cells": [["a", "x"]]}])
    assert (s["cell"]["tp"], s["cell"]["fp"], s["cell"]["fn"]) == (1, 1, 1)


def test_no_predictions_score_iou_zero() -> None:
    # MET-6: a page with gold and no prediction is scored 0, not skipped.
    g = {"expected_tables": [{"page": 0, "cells": [["a"]], "bbox": {"x0": 0, "y0": 0, "x1": 10, "y1": 10}}],
         "expected_table_count": 1}
    s = R.score_doc(g, [])
    assert s["detection_iou"] is not None and s["detection_iou"]["f1"] == 0.0, s["detection_iou"]
    docs = [{"metrics": s}, {"metrics": R.score_doc(g, [{"page": 0, "cells": [["a"]], "bbox": g["expected_tables"][0]["bbox"]}])}]
    assert approx(R.mean_over_docs(docs, ("metrics", "detection_iou", "f1")), 0.5)


def test_zero_table_gold_counts_false_positives() -> None:
    g = {"expected_tables": [], "expected_table_count": 0, "page_scope": "first_page"}
    s = R.score_doc(g, [{"page": 0, "cells": [["x"]], "bbox": {"x0": 0, "y0": 0, "x1": 5, "y1": 5}}])
    assert s["detection_iou"]["fp"] == 1 and s["detection_iou"]["f1"] == 0.0
    assert approx(R.score_doc(g, [])["detection_iou"]["f1"], 1.0)


def test_page_scope_is_applied() -> None:
    # MET-7: page_scope and gold_pages decide which predictions are scored.
    tab = {"cells": [["a"]]}
    preds = [{**tab, "page": 0}, {**tab, "page": 2}]
    base = {"expected_tables": [{"page": 0, "cells": [["a"]]}], "expected_table_count": 1}
    assert R.score_doc(base, preds)["n_pred"] == 1
    assert R.score_doc({**base, "page_scope": "all"}, preds)["n_pred"] == 2
    assert R.score_doc({**base, "gold_pages": [0, 2]}, preds)["n_pred"] == 2
    assert R.score_doc(base, preds, {"gold_pages": [2]})["n_pred"] == 1
    assert R.scored_pages({"expected_tables": []}) == {0}


def test_table_without_cells_still_counts() -> None:
    # MET-7: a predicted table with no cells is still a predicted table.
    g = {"expected_tables": [{"page": 0, "cells": [["a"]]}], "expected_table_count": 1}
    s = R.score_doc(g, [{"page": 0, "cells": [["a"]]}, {"page": 0, "rows": 0, "cols": 0, "cells": []}])
    assert s["detection_count"]["predicted"] == 2 and s["detection_count"]["fp"] == 1, s["detection_count"]


def test_pooled_micro_differs_from_mean() -> None:
    # MET-9: micro pools counts; mean averages per-doc F1.
    small = {"metrics": {"cell": {"tp": 1, "fp": 0, "fn": 0, "f1": 1.0}}}
    big = {"metrics": {"cell": {"tp": 0, "fp": 9, "fn": 9, "f1": 0.0}}}
    assert approx(R.mean_over_docs([small, big], ("metrics", "cell", "f1")), 0.5)
    assert approx(R.pooled_micro([small, big])["micro_cell_f1"], 2 / (2 + 18))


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
        print(f"test_scoring: {failed}/{len(tests)} failed", file=sys.stderr)
        return 1
    print(f"test_scoring: OK ({len(tests)} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
