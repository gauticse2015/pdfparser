"""pdfparser benchmark metric primitives (split from metrics.py)."""
from __future__ import annotations

from typing import Any

from .text import normalize_cell, normalize_numeric_soft

# Bump when a change to this module can change a score, and record why in the plan.
# 2: TA-2 scorer (MET-1 wrong text is FP and FN, MET-2 content outside the gold grid and
#    unmatched tables are FP, MET-3 optimal table pairing, MET-4 dashes, MET-5 units,
#    MET-8 degenerate golds skipped, MET-22 no containment matching).
SCORER_VERSION = 2


def _pred_tables_normalized(tables: list) -> list[list[list[str]]]:
    out = []
    for t in tables or []:
        grid = []
        for row in t:
            grid.append([normalize_cell(c if c is not None else "") for c in row])
        if grid:
            out.append(grid)
    return out


def _gold_tables_normalized(gold_tables: list) -> tuple[list[int], list[list[list[str]]], list[int]]:
    """Gold grids to score, with their original indices, plus indices of degenerate golds.

    A degenerate gold has no non-empty cell. It can't be scored, so it is skipped and
    reported rather than scored 0 (MET-8).
    """
    indices, grids, degenerate = [], [], []
    for i, t in enumerate(gold_tables or []):
        cells = (t.get("cells") or []) if isinstance(t, dict) else t
        grid = [[normalize_cell(c if c is not None else "") for c in row] for row in cells]
        if any(c for row in grid for c in row):
            indices.append(i)
            grids.append(grid)
        else:
            degenerate.append(i)
    return indices, grids, degenerate


def table_detection_metrics(n_pred: int, n_exp: int, tol: int = 0) -> dict[str, Any]:
    """Count-based detection metrics.

    Treat as multi-set of identical 'table' instances:
      TP = min(pred, exp)
      FP = max(pred - exp, 0)
      FN = max(exp - pred, 0)
    """
    if n_exp is None:
        return {"skipped": True}
    tp = min(n_pred, n_exp)
    fp = max(n_pred - n_exp, 0)
    fn = max(n_exp - n_pred, 0)
    # tolerance: if |pred-exp| <= tol, treat as exact for scoring bonus
    within_tol = abs(n_pred - n_exp) <= tol
    prec = tp / (tp + fp) if (tp + fp) else (1.0 if n_exp == 0 and n_pred == 0 else 0.0)
    rec = tp / (tp + fn) if (tp + fn) else (1.0 if n_exp == 0 else 0.0)
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {
        "skipped": False,
        "expected": n_exp,
        "predicted": n_pred,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "exact": n_pred == n_exp,
        "within_tolerance": within_tol,
        "tolerance": tol,
    }


def _shape(grid: list[list[str]]) -> tuple[int, int]:
    rows = len(grid)
    cols = max((len(r) for r in grid), default=0)
    return rows, cols


def _pad_grid(grid: list[list[str]], rows: int, cols: int) -> list[list[str]]:
    out = []
    for i in range(rows):
        if i < len(grid):
            row = list(grid[i]) + [""] * (cols - len(grid[i]))
            out.append(row[:cols])
        else:
            out.append([""] * cols)
    return out


def _cell_match(g: str, p: str) -> bool:
    """Exact match after normalization, or the same number in the same unit.

    No containment matching (MET-22): `9eb2354` removed the rule that let a cell match
    any cell it contained, or was contained by. It gave a merged cell such as `a b` credit
    for both `a` and `b`, so it stays removed on purpose.
    """
    if g == p:
        return True
    soft = normalize_numeric_soft(g)
    return soft != "" and soft == normalize_numeric_soft(p)


def _nonempty(grid: list[list[str]]) -> int:
    return sum(1 for row in grid for c in row if c)


def _align_and_cell_f1(gold: list[list[str]], pred: list[list[str]]) -> dict[str, Any]:
    """Compare a predicted grid with a gold grid, cell by cell at the same position.

    Every non-empty gold cell is a TP or an FN, and every non-empty predicted cell is a TP
    or an FP. So wrong text counts as both FP and FN (MET-1), and predicted content
    outside the gold grid counts as FP (MET-2).
    """
    gr, gc = _shape(gold)
    pr, pc = _shape(pred)
    g = _pad_grid(gold, gr, gc)
    p = _pad_grid(pred, max(pr, gr), max(pc, gc))

    tp = fp = fn = 0
    outside = 0
    for i in range(len(p)):
        for j in range(len(p[i])):
            pv = p[i][j]
            gv = g[i][j] if i < gr and j < gc else ""
            inside = i < gr and j < gc
            if gv and pv:
                if _cell_match(gv, pv):
                    tp += 1
                else:
                    fp += 1
                    fn += 1
            elif gv:
                fn += 1
            elif pv:
                fp += 1
                if not inside:
                    outside += 1

    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {
        "gold_shape": [gr, gc],
        "pred_shape": [pr, pc],
        "row_exact": gr == pr,
        "col_exact": gc == pc,
        "shape_exact": gr == pr and gc == pc,
        "cell_precision": prec,
        "cell_recall": rec,
        "cell_f1": f1,
        "cells_matched": tp,
        "gold_nonzero_cells": _nonempty(g),
        "pred_outside_gold_grid": outside,
        "tp": tp,
        "fp": fp,
        "fn": fn,
    }


def _max_weight_assignment(weight: list[list[float]]) -> list[int]:
    """Rows to columns, maximizing the total weight; -1 for a row left unassigned.

    Hungarian algorithm, O(n^2 m), pure Python. Works on rectangular matrices.
    """
    n = len(weight)
    m = len(weight[0]) if n else 0
    if n == 0 or m == 0:
        return [-1] * n
    transpose = n > m
    if transpose:
        weight = [list(col) for col in zip(*weight)]
        n, m = m, n
    top = max(max(row) for row in weight)
    cost = [[top - w for w in row] for row in weight]
    inf = float("inf")
    u, v = [0.0] * (n + 1), [0.0] * (m + 1)
    match, way = [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        match[0] = i
        j0 = 0
        minv = [inf] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0, delta, j1 = match[j0], inf, 0
            for j in range(1, m + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if used[j]:
                    u[match[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if match[j0] == 0:
                break
        while j0:
            j1 = way[j0]
            match[j0] = match[j1]
            j0 = j1
    row_to_col = [-1] * n
    for j in range(1, m + 1):
        if match[j]:
            row_to_col[match[j] - 1] = j - 1
    if transpose:
        col_to_row = [-1] * m
        for r, c in enumerate(row_to_col):
            if c >= 0:
                col_to_row[c] = r
        return col_to_row
    return row_to_col


def _unmatched_gold(g: list[list[str]]) -> dict[str, Any]:
    n = _nonempty(g)
    return {
        "gold_shape": list(_shape(g)),
        "pred_shape": [0, 0],
        "row_exact": False,
        "col_exact": False,
        "shape_exact": False,
        "cell_precision": 0.0,
        "cell_recall": 0.0,
        "cell_f1": 0.0,
        "cells_matched": 0,
        "gold_nonzero_cells": n,
        "pred_outside_gold_grid": 0,
        "tp": 0,
        "fp": 0,
        "fn": n,
        "unmatched_gold": True,
    }


def _best_table_assignment(
    gold_tables: list[list[list[str]]], pred_tables: list[list[list[str]]]
) -> list[tuple[int, int, dict]]:
    """Pair gold and predicted tables one to one, maximizing the doc's cell F1 (MET-3).

    Every gold cell ends up a TP or an FN and every predicted cell a TP or an FP, so
    2*TP + FP + FN is fixed for a doc and cell F1 = 2*TP / constant. Maximizing total TP
    therefore gives the best pairing exactly. Ties prefer an exact shape. A gold with no
    TP against any table stays unmatched.
    """
    metrics = [[_align_and_cell_f1(g, p) for p in pred_tables] for g in gold_tables]
    # Shape bonuses sum to at most len(gold_tables), less than one TP, so they only break ties.
    per_tp = float(len(gold_tables) + 1)
    weight = [[m["tp"] * per_tp + (1.0 if m["shape_exact"] else 0.0) for m in row] for row in metrics]
    assignment = _max_weight_assignment(weight)
    pairs = []
    for gi, g in enumerate(gold_tables):
        pj = assignment[gi] if gi < len(assignment) else -1
        if pj >= 0 and metrics[gi][pj]["tp"] > 0:
            pairs.append((gi, pj, metrics[gi][pj]))
        else:
            pairs.append((gi, -1, _unmatched_gold(g)))
    return pairs


def table_accuracy(pred_tables: list, gold: dict) -> dict[str, Any]:
    """Full table accuracy block."""
    pred_n = len(pred_tables or [])
    gold_list = gold.get("expected_tables")  # list of {rows, cols, cells}
    exp_count = gold.get("expected_table_count")
    if exp_count is None and gold_list is not None:
        exp_count = len(gold_list)
    if exp_count is None and gold.get("expected_tables_min") is not None:
        # weak count: if pred >= min, treat expected as pred for detection soft-pass
        exp_count = gold["expected_tables_min"]
        weak = True
    else:
        weak = False

    # detection
    tol = int(gold.get("table_count_tolerance") or 0)
    det = table_detection_metrics(pred_n, exp_count, tol=tol) if exp_count is not None else {"skipped": True}
    if weak and not det.get("skipped"):
        # soft: if pred >= min, detection recall forced 1.0 for min-only gold
        if pred_n >= gold["expected_tables_min"]:
            det = {
                **det,
                "weak_min_only": True,
                "recall": 1.0,
                "precision": 1.0 if pred_n == gold["expected_tables_min"] else max(0.0, gold["expected_tables_min"] / pred_n),
                "f1": None,  # recompute
                "note": "expected_tables_min only (no exact count gold)",
            }
            p, r = det["precision"], det["recall"]
            det["f1"] = (2 * p * r / (p + r)) if (p + r) else 0.0

    # structure + cell against full grids
    structure = {"skipped": True}
    cell = {"skipped": True}
    per_table = []
    unmatched_pred: list[dict[str, Any]] = []
    degenerate: list[int] = []
    if gold_list:
        g_index, g_norm, degenerate = _gold_tables_normalized(gold_list)
    if gold_list and not g_norm:
        structure = {"skipped": True, "reason": "every gold table is degenerate (no cells)"}
        cell = {"skipped": True, "reason": "every gold table is degenerate (no cells)"}
    elif gold_list:
        p_norm = _pred_tables_normalized(pred_tables)
        pairs = _best_table_assignment(g_norm, p_norm)
        per_table = [
            {"gold_index": g_index[gi], "pred_index": pj, **m} for gi, pj, m in pairs
        ]
        # Predicted tables paired with no gold: all their content is FP (MET-2).
        paired = {pj for _, pj, _ in pairs if pj >= 0}
        unmatched_pred = [
            {"pred_index": pj, "pred_shape": list(_shape(p)), "fp": _nonempty(p)}
            for pj, p in enumerate(p_norm)
            if pj not in paired
        ]
        # micro aggregate
        tp = sum(m["tp"] for *_, m in pairs)
        fp = sum(m["fp"] for *_, m in pairs) + sum(u["fp"] for u in unmatched_pred)
        fn = sum(m["fn"] for *_, m in pairs)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        row_acc = sum(1 for *_, m in pairs if m.get("row_exact")) / max(len(pairs), 1)
        col_acc = sum(1 for *_, m in pairs if m.get("col_exact")) / max(len(pairs), 1)
        shape_acc = sum(1 for *_, m in pairs if m.get("shape_exact")) / max(len(pairs), 1)
        structure = {
            "skipped": False,
            "row_accuracy": row_acc,
            "col_accuracy": col_acc,
            "shape_exact_rate": shape_acc,
            "n_gold_tables": len(g_norm),
            "n_pred_tables": len(p_norm),
            "degenerate_gold_tables": degenerate,
        }
        cell = {
            "skipped": False,
            "precision": prec,
            "recall": rec,
            "f1": f1,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "unmatched_pred_fp": sum(u["fp"] for u in unmatched_pred),
        }

    # content token recall inside cells (legacy)
    content_tokens = gold.get("table_cells_must_include") or []
    flat = []
    for t in pred_tables or []:
        for row in t:
            for c in row:
                if c is not None:
                    flat.append(str(c))
    blob = " | ".join(flat)
    if content_tokens:
        missing = [t for t in content_tokens if t not in blob]
        hit = len(content_tokens) - len(missing)
        content = {
            "recall": hit / len(content_tokens),
            "hit": hit,
            "total": len(content_tokens),
            "missing": missing,
        }
    else:
        content = {"recall": None, "skipped": True}

    # composite table score 0-100
    parts, weights = [], []
    if not det.get("skipped") and det.get("f1") is not None:
        parts.append(det["f1"])
        weights.append(0.35)
    if not structure.get("skipped"):
        parts.append(structure["shape_exact_rate"])
        weights.append(0.25)
    if not cell.get("skipped"):
        parts.append(cell["f1"])
        weights.append(0.40)
    elif content.get("recall") is not None:
        parts.append(content["recall"])
        weights.append(0.40)

    score = 100.0 * sum(p * w for p, w in zip(parts, weights)) / sum(weights) if parts else None

    return {
        "detection": det,
        "structure": structure,
        "cell": cell,
        "content_tokens": content,
        "per_table": per_table,
        "unmatched_pred_tables": unmatched_pred,
        "degenerate_gold_tables": degenerate,
        "scorer_version": SCORER_VERSION,
        "predicted_table_count": pred_n,
        "predicted_cell_count": len(flat),
        "predicted_row_counts": [len(t) for t in (pred_tables or [])],
        "score_0_100": score,
        "has_grid_gold": bool(gold_list),
    }


# ─────────────────────────── object metrics ───────────────────────────
