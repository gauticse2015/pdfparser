#!/usr/bin/env python3
"""Mutation check for the scorer and the gates: each deliberate bug must make a test fail.

For every mutation, copies benchmark/scripts to a temporary folder, applies one edit, and
runs that mutation's tests there. A mutation the tests don't catch ("survives") fails this
check. TA-2 exit criteria: mutation of the scorer causes failures, and forcing a gate True
makes a test fail (CHK-8).

Exit 0 when every mutation is caught, 1 otherwise.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
BENCH = SCRIPTS.parent
REPO = BENCH.parent
SCORER_TESTS = ["test_scoring.py", "test_iou_metrics.py"]
GATE_TESTS = ["test_check_owned_gates.py"]

# (name, file under benchmark/scripts, text to find, replacement); scorer tests catch these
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


# Each forces one gate condition to pass; test_check_owned_gates.py must catch it.
GATE = "check_owned_gates.py"
GATE_MUTATIONS = [
    ("core docs missing or failed ignored (CHK-1)", GATE, 'not core["missing"] and not core["failed"],', "True,"),
    ("stale engine accepted (CHK-3)", GATE, "recorded is not None and recorded == current,", "True,"),
    ("any preset accepted (CHK-3)", GATE, 'env.get("preset") == "auto"', "True"),
    ("old scorer accepted (CHK-3)", GATE, 'result.get("scorer_version") == SCORER_VERSION,', "True,"),
    ("structure provenance not checked (CHK-3)", GATE,
     '        check_provenance("real_structure", struct, scored=True, results=results)\n', "        pass\n"),
    ("unscored discipline docs ignored (CHK-2)", GATE, "n_scored == n_docs,", "True,"),
    ("under-count rate not gated (CHK-4)", GATE,
     'float(s.get("under_doc_rate") if s.get("under_doc_rate") is not None else 1) <= under_max,', "True,"),
    ("unscored fp_strict docs ignored", GATE, 'int(fs.get("n_scored") or 0) == n_docs,', "True,"),
    ("cell floor not enforced", GATE, "cell is not None and cell >= cell_floor,", "True,"),
    ("detection floor not enforced", GATE, "det is not None and det >= det_floor,", "True,"),
    ("missing IoU skipped (CHK-9)", GATE, "iou is not None and iou >= iou_floor,", "iou is None or iou >= iou_floor,"),
    ("doc 42 count not enforced", GATE, "n_pred == nest_n,", "True,"),
    ("per-doc floor not enforced (CHK-7)", GATE, "        if cell < base - max_drop and f[\"id\"] not in exceptions:\n", "        if False:\n"),
    ("unreadable input treated as empty pass (CHK-9)", GATE,
     '    if not fp or not (fp.get("summary") or {}).get("n_docs"):\n', "    if False:\n"),
    ("gate result ignored", GATE, '    print("  [INFO] ICDAR is not a gate (H8)")\n    return all(results)', '    print("  [INFO] ICDAR is not a gate (H8)")\n    return True'),
]


def mirror(root: Path) -> Path:
    """A repo at `root` whose benchmark/scripts is a real copy and everything else links back.

    Tests then see the real results, goldens, crates and git index, and a mutation only
    touches the copy.
    """
    repo = root / "repo"
    (repo / "benchmark").mkdir(parents=True)
    for entry in REPO.iterdir():
        if entry.name != "benchmark":
            (repo / entry.name).symlink_to(entry)
    for entry in BENCH.iterdir():
        if entry.name != "scripts":
            (repo / "benchmark" / entry.name).symlink_to(entry)
    scripts = repo / "benchmark" / "scripts"
    shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
    return scripts


def run_tests(scripts: Path, tests: list[str]) -> bool:
    """True when every test file passes."""
    for test in tests:
        r = subprocess.run([sys.executable, str(scripts / test)], capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            return False
    return True


def main() -> int:
    # Control: the tests must pass in an unmutated mirror, or "caught" would mean nothing.
    with tempfile.TemporaryDirectory() as td:
        if not run_tests(mirror(Path(td)), SCORER_TESTS + GATE_TESTS):
            print("test_mutations: the tests fail in an unmutated mirror; fix that first", file=sys.stderr)
            return 1
    survived = []
    plan = [(m, SCORER_TESTS) for m in MUTATIONS] + [(m, GATE_TESTS) for m in GATE_MUTATIONS]
    for (name, rel, old, new), tests in plan:
        with tempfile.TemporaryDirectory() as td:
            copy = mirror(Path(td))
            target = copy / rel
            text = target.read_text(encoding="utf-8")
            if text.count(old) != 1:
                print(f"  STALE     {name}: pattern not found once in {rel}; update the mutation")
                survived.append(name)
                continue
            target.write_text(text.replace(old, new), encoding="utf-8")
            caught = not run_tests(copy, tests)
        print(f"  {'caught   ' if caught else 'SURVIVED '} {name}")
        if not caught:
            survived.append(name)
    if survived:
        print(f"test_mutations: {len(survived)}/{len(plan)} mutations not caught", file=sys.stderr)
        return 1
    print(f"test_mutations: OK ({len(plan)} mutations caught)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
