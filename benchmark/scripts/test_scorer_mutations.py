#!/usr/bin/env python3
"""Mutation check for the scorer: each deliberate bug must make the scoring tests fail.

For every mutation, copies benchmark/scripts to a temporary folder, applies one edit to
metriclib, and runs test_scoring.py and test_iou_metrics.py there. A mutation the tests
don't catch ("survives") fails this check. TA-2 exit criterion: mutation of the scorer
causes failures.

Exit 0 when every mutation is caught, 1 otherwise.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
TESTS = ["test_scoring.py", "test_iou_metrics.py"]

# (name, file under benchmark/scripts, text to find, replacement)
MUTATIONS = [
    ("wrong text counts as FN only (MET-1)", "metriclib/tables.py",
     "                    fp += 1\n                    fn += 1\n", "                    fn += 1\n"),
    ("pred cells outside the grid are free (MET-2)", "metriclib/tables.py",
     "            elif pv:\n                fp += 1\n", "            elif pv:\n                pass\n"),
    ("unmatched predicted tables are free (MET-2)", "metriclib/tables.py",
     ' + sum(u["fp"] for u in unmatched_pred)\n', "\n"),
    ("tables paired in gold order (MET-3)", "metriclib/tables.py",
     "    assignment = _max_weight_assignment(weight)\n",
     "    assignment = list(range(min(len(gold_tables), len(pred_tables)))) + [-1] * max(0, len(gold_tables) - len(pred_tables))\n"),
    ("pairs kept without a TP (MET-3)", "metriclib/tables.py",
     'if pj >= 0 and metrics[gi][pj]["tp"] > 0:', "if pj >= 0:"),
    ("shape bonus outweighs a TP (MET-3)", "metriclib/tables.py",
     "    per_tp = float(len(gold_tables) + 1)\n", "    per_tp = 0.5\n"),
    ("dashes not normalized (MET-4)", "metriclib/text.py",
     "    s = s.translate(_DASHES)\n", ""),
    ("currency ignored (MET-5)", "metriclib/text.py",
     "return f\"{m['cur'] or ''}|", "return f\"|"),
    ("percent ignored (MET-5)", "metriclib/text.py",
     "|{m['pct'] or ''}\"", "|\""),
    ("space not a thousands separator (MET-5)", "metriclib/text.py",
     r'(?P<int>\d{1,3}(?:[, ]\d{3})+|\d+)', r'(?P<int>\d{1,3}(?:[,]\d{3})+|\d+)'),
    ("any comma stripped (MET-5)", "metriclib/text.py",
     r'(?P<int>\d{1,3}(?:[, ]\d{3})+|\d+)', r'(?P<int>[\d, ]*\d)'),
    ("parentheses not negative (MET-5)", "metriclib/text.py",
     'negative = bool(m["open"]) or', "negative ="),
    ("degenerate golds scored (MET-8)", "metriclib/tables.py",
     "        if any(c for row in grid for c in row):\n", "        if True:\n"),
    ("containment matching restored (MET-22)", "metriclib/tables.py",
     "    soft = normalize_numeric_soft(g)\n",
     "    if g and p and (g in p or p in g) and min(len(g), len(p)) >= 4:\n        return True\n    soft = normalize_numeric_soft(g)\n"),
    ("recall uses FP", "metriclib/tables.py",
     "    rec = tp / (tp + fn) if (tp + fn) else 0.0\n    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0\n    return {\n        \"gold_shape\"",
     "    rec = tp / (tp + fp) if (tp + fp) else 0.0\n    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0\n    return {\n        \"gold_shape\""),
    ("IoU pairing greedy-equivalent", "metriclib/geom.py",
     "        per_pair = float(len(g_boxes) + 1)\n", "        per_pair = 0.0\n"),
    ("IoU ignores page", "metriclib/geom.py", "            if pp == gp:\n", "            if True:\n"),
    ("detection FP ignored", "metriclib/tables.py", "    fp = max(n_pred - n_exp, 0)\n", "    fp = 0\n"),
]


def run_tests(scripts: Path) -> bool:
    """True when every test file passes."""
    for test in TESTS:
        r = subprocess.run([sys.executable, str(scripts / test)], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            return False
    return True


def main() -> int:
    if not run_tests(SCRIPTS):
        print("test_scorer_mutations: the unmutated tests fail; fix them first", file=sys.stderr)
        return 1
    survived = []
    for name, rel, old, new in MUTATIONS:
        with tempfile.TemporaryDirectory() as td:
            copy = Path(td) / "scripts"
            shutil.copytree(SCRIPTS, copy, ignore=shutil.ignore_patterns("__pycache__"))
            target = copy / rel
            text = target.read_text(encoding="utf-8")
            if text.count(old) != 1:
                print(f"  STALE     {name}: pattern not found once in {rel}; update the mutation")
                survived.append(name)
                continue
            target.write_text(text.replace(old, new), encoding="utf-8")
            caught = not run_tests(copy)
        print(f"  {'caught   ' if caught else 'SURVIVED '} {name}")
        if not caught:
            survived.append(name)
    if survived:
        print(f"test_scorer_mutations: {len(survived)}/{len(MUTATIONS)} mutations not caught", file=sys.stderr)
        return 1
    print(f"test_scorer_mutations: OK ({len(MUTATIONS)} mutations caught)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
