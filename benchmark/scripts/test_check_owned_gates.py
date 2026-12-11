#!/usr/bin/env python3
"""P0.6 unit tests: --owned-only, dump-compare, --binary argparse.

No live binary required. Exit 0 on success.
Run: python3 benchmark/scripts/test_check_owned_gates.py
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
BENCH = SCRIPTS.parent
REPO = BENCH.parent
sys.path.insert(0, str(SCRIPTS))

import check_owned_gates as gates  # noqa: E402
import compare_table_dumps as cmp  # noqa: E402

failed = 0
passed = 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global failed, passed
    if cond:
        print(f"  OK  {name}")
        passed += 1
    else:
        print(f"  FAIL {name}: {detail}")
        failed += 1


def _help(script: str) -> str:
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / script), "--help"],
        capture_output=True,
        text=True,
        cwd=str(REPO),
    )
    return (r.stdout or "") + (r.stderr or "")


def test_argparse_binary_and_owned() -> None:
    for script in (
        "run_detect_discipline.py",
        "run_fp_strict.py",
        "run_real_structure.py",
        "run_latency_probe.py",
    ):
        out = _help(script)
        check(f"{script} --binary", "--binary" in out, out[:200])
    out = _help("check_owned_gates.py")
    check("check_owned_gates --structure", "--structure" in out, out[:200])
    check("check_owned_gates has no --phase", "--phase" not in out, out[:200])
    dump_h = _help("dump_product_tables.py")
    check("dump --binary", "--binary" in dump_h)
    check("dump --freeze", "--freeze" in dump_h)
    check("dump --structure-manifest", "--structure-manifest" in dump_h)
    check("dump --out", "--out" in dump_h)
    cmp_h = _help("compare_table_dumps.py")
    check("compare --before", "--before" in cmp_h)
    check("compare --after", "--after" in cmp_h)


def test_owned_gates_file() -> None:
    """BASE-2: floors come from the g4 baseline freeze."""
    path = BENCH / "real_track" / "freezes" / "owned_gates_v1.json"
    check("owned_gates_v1 exists", path.is_file(), str(path))
    if not path.is_file():
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    freeze = json.loads((BENCH / "real_track" / "freezes" / "g4_baseline.json").read_text(encoding="utf-8"))
    check("icdar not a gate", (data.get("policy") or {}).get("icdar") == "not_a_gate")
    check("floors come from g4_baseline", data.get("source_freeze") == "g4_baseline.json")
    check("baseline freeze is from clean engine sources", freeze["environment"]["engine_sources_dirty"] is False)
    floors = data.get("floors") or {}
    disc = freeze["summaries"]["detect_discipline"]
    check("exact count floor is the baseline", abs(floors["exact_count_rate"] - disc["exact_count_rate"]) < 1e-9)
    for key, band in (data.get("bands") or {}).items():
        check(f"{key} floor = baseline - band", abs(floors[key] - (data["baseline"][key] - band)) < 1e-6)
    check("per-doc floor 0.05", (data.get("per_doc") or {}).get("cell_f1_max_drop") == 0.05)
    check("nested 42 n=2", int((data.get("nested_doc_42") or {}).get("n_tables", 0)) == 2)


def test_owned_only_no_icdar_load() -> None:
    orig = gates.load
    seen: list[str] = []

    def wrapped(p: Path):
        seen.append(str(p))
        low = str(p).lower()
        if "icdar" in low or "headtohead" in low:
            raise AssertionError(f"owned-only loaded ICDAR path: {p}")
        return orig(p)

    gates.load = wrapped  # type: ignore[assignment]
    try:
        with tempfile.TemporaryDirectory() as td:
            p = _fixture_paths(td)
            ok = gates.gate_owned_only(discipline_path=p["discipline"], fp_path=p["fp"], structure_path=p["structure"])
    finally:
        gates.load = orig  # type: ignore[assignment]
    check("owned-only PASS on the fixture results", ok is True, f"ok={ok}")
    check("owned-only loaded some JSON", len(seen) >= 3, f"n={len(seen)}")
    check(
        "owned-only never icdar/headtohead",
        all("icdar" not in s.lower() and "headtohead" not in s.lower() for s in seen),
        str(seen),
    )


def _mini_table(**kwargs) -> dict:
    t = {
        "page": 0,
        "method": "lattice",
        "rows": 2,
        "cols": 2,
        "header_rows": 1,
        "bbox": {"x0": 10.0, "y0": 20.0, "x1": 100.0, "y1": 80.0},
        "weak_edges": False,
        "text_row_recovery": False,
        "text_col_recovery": False,
        "multitable_stream_recovery": False,
        "stream_vs_overwide_hybrid": False,
        "continued_from_previous_page": False,
        "continued_to_next_page": False,
        "strategy_provenance": ["s2_lattice"],
        "confidence": 0.9,
        "notes": ["diag a"],
        "cells": [
            {"row": 0, "col": 0, "rowspan": 1, "colspan": 1, "text": "H1"},
            {"row": 0, "col": 1, "rowspan": 1, "colspan": 1, "text": "H2"},
        ],
    }
    t.update(kwargs)
    return t


def _dump(tables, *, notes_variant: str = "a", engine: str = "engine_v2") -> dict:
    tabs = []
    for t in tables:
        tt = dict(t)
        tt["notes"] = [f"diag {notes_variant}"]
        tabs.append(tt)
    return {
        "schema": "pdfparser_table_dump_v1",
        "binary": "target/release/pdfparser",
        "preset": "auto",
        "engine_path": engine,
        "stitch_multipage": False,
        "documents": [
            {
                "id": "30_real_ca_warn_report",
                "pdf": "corpus/real/30_real_ca_warn_report.pdf",
                "pages": [{"index": 0, "tables": tabs}],
            }
        ],
    }


def test_compare_dumps() -> None:
    a = _dump([_mini_table()], notes_variant="before")
    b = _dump([_mini_table()], notes_variant="after")
    diffs = cmp.compare_dumps(a, b)
    check("notes-only dumps identical", diffs == [], str(diffs))

    c = _dump([_mini_table(method="hybrid")])
    diffs = cmp.compare_dumps(a, c)
    check("method mismatch fails", any("method" in d for d in diffs), str(diffs))

    d = _dump([_mini_table(bbox={"x0": 10.0, "y0": 20.0, "x1": 100.0, "y1": 80.4})])
    diffs = cmp.compare_dumps(a, d)
    check("bbox within 0.5pt ok", diffs == [], str(diffs))

    e = _dump([_mini_table(bbox={"x0": 10.0, "y0": 20.0, "x1": 100.0, "y1": 81.2})])
    diffs = cmp.compare_dumps(a, e)
    check("bbox >0.5pt fails", any("bbox" in x for x in diffs), str(diffs))

    f = _dump([_mini_table(cells=[
        {"row": 0, "col": 0, "rowspan": 1, "colspan": 1, "text": "H1"},
        {"row": 0, "col": 1, "rowspan": 1, "colspan": 1, "text": "CHANGED"},
    ])])
    diffs = cmp.compare_dumps(a, f)
    check("cell text mismatch fails", any("text" in x for x in diffs), str(diffs))

    g = _dump([_mini_table(strategy_provenance=["s5_network", "s2_lattice"])])
    h = _dump([_mini_table(strategy_provenance=["s2_lattice", "s5_network"])])
    diffs = cmp.compare_dumps(g, h)
    check("provenance set order ignored", diffs == [], str(diffs))

    i = _dump([_mini_table()], engine="legacy")
    diffs = cmp.compare_dumps(a, i)
    check("engine_path mismatch fails", any("engine_path" in x for x in diffs), str(diffs))

    j = _dump([_mini_table(), _mini_table(page=0, bbox={"x0": 1, "y0": 1, "x1": 2, "y1": 2})])
    diffs = cmp.compare_dumps(a, j)
    check("count mismatch fails", any("count" in x for x in diffs), str(diffs))

    k = _dump([_mini_table(confidence=0.90005)])
    diffs = cmp.compare_dumps(a, k)
    check("confidence 1e-4 ok", diffs == [], str(diffs))


def test_compare_cli_roundtrip() -> None:
    a = _dump([_mini_table()], notes_variant="x")
    b = _dump([_mini_table()], notes_variant="y")
    with tempfile.TemporaryDirectory() as td:
        p1 = Path(td) / "before.json"
        p2 = Path(td) / "after.json"
        p1.write_text(json.dumps(a), encoding="utf-8")
        p2.write_text(json.dumps(b), encoding="utf-8")
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "compare_table_dumps.py"), "--before", str(p1), "--after", str(p2)],
            capture_output=True,
            text=True,
            cwd=str(REPO),
        )
        check("compare cli identical exit 0", r.returncode == 0, r.stdout + r.stderr)


def test_dump_dry_run() -> None:
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "dump.json"
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / "dump_product_tables.py"),
                "--freeze",
                str(BENCH / "real_track" / "freezes" / "g2.json"),
                "--structure-manifest",
                str(BENCH / "real_track" / "manifests" / "real_structure_v0.json"),
                "--out",
                str(out),
                "--dry-run",
            ],
            capture_output=True,
            text=True,
            cwd=str(REPO),
        )
        check("dump dry-run exit 0", r.returncode == 0, r.stdout + r.stderr)
        if not out.is_file():
            check("dump dry-run wrote file", False)
            return
        data = json.loads(out.read_text(encoding="utf-8"))
        freeze = json.loads((BENCH / "real_track" / "freezes" / "g2.json").read_text())
        ids = [d["id"] for d in freeze["documents_auto"]]
        got = [d["id"] for d in data.get("documents") or []]
        check("dump schema v1", data.get("schema") == "pdfparser_table_dump_v1")
        check("dump engine_path engine_v2", data.get("engine_path") == "engine_v2")
        check("dump freeze ids via manifest", got == ids, f"got={got}")
        check("no g2_core manifest created", not (BENCH / "real_track" / "manifests" / "g2_core.json").exists())


def test_check_owned_gates_cli() -> None:
    with tempfile.TemporaryDirectory() as td:
        p = _fixture_paths(td)
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "check_owned_gates.py"), "--discipline", str(p["discipline"]),
             "--fp-strict", str(p["fp"]), "--structure", str(p["structure"])],
            capture_output=True,
            text=True,
            cwd=str(REPO),
        )
    out = r.stdout + r.stderr
    check("cli exit 0", r.returncode == 0, out[-500:])
    check("cli RESULT PASS", "RESULT: PASS" in out, out[-200:])
    check("cli no ICDAR gate names", "G1.10" not in out and "G1.11" not in out and "G2.6" not in out, out[-500:])


def test_retired_command_points_to_replacement() -> None:
    for argv in (["--phase", "0"], ["--phase", "3"], ["--owned-only"]):
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "check_phase_gates.py"), *argv],
            capture_output=True,
            text=True,
            cwd=str(REPO),
        )
        check(f"retired {argv} exits 2", r.returncode == 2, str(r.returncode))
        check(f"retired {argv} names replacement", "check_owned_gates.py" in r.stderr, r.stderr)


def test_ci_yml_uses_current_commands() -> None:
    ci = (REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    # VLD-10: gates run on live results (validate.py output runs check_owned_gates.py);
    # no job gates on committed result files.
    check("ci gates on live results", "validate.py output" in ci)
    check("ci has no committed-results gate job", "real-track-gates" not in ci)
    check("ci has no --phase", "--phase" not in ci)
    check("ci has no check_phase_gates", "check_phase_gates" not in ci)
    check("ci keeps assert_no_icdar", "assert_no_icdar" in ci)
    # CHK-11 and MET-14: PRs run the suites live and check determinism on a sample.
    check("ci runs the owned suites live", "validate.py output" in ci)
    check("ci checks determinism on a sample", "validate.py stable --sample" in ci)
    nightly = REPO / ".github" / "workflows" / "nightly.yml"
    check("nightly workflow exists (CHK-10)", nightly.is_file())
    if nightly.is_file():
        text = nightly.read_text(encoding="utf-8")
        check("nightly is scheduled", "schedule:" in text and "cron:" in text)
        check("nightly runs the owned suites live", "validate.py output" in text)
        check("nightly checks determinism over 8 runs", "validate.py stable --runs 8" in text)
        check("nightly publishes results", "upload-artifact" in text)


def test_notes_not_control_plane() -> None:
    """A1.9 / P1.4: product must not read notes.iter().any (tests + writes OK)."""
    pat = re.compile(r"notes\s*\.\s*iter\s*\(\s*\)\s*\.\s*any\s*\(")
    hits: list[str] = []
    for p in (REPO / "crates").rglob("*.rs"):
        rel = p.relative_to(REPO).as_posix()
        if "/tests/" in f"/{rel}":
            continue
        text = p.read_text(encoding="utf-8")
        cut = text.find("#[cfg(test)]")
        if cut >= 0:
            text = text[:cut]
        for m in pat.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            hits.append(f"{rel}:{line}")
    check("product notes.iter().any absent (A1.9)", hits == [], str(hits))


# ---- CHK-8: every gate fails when it should ------------------------------------------

FIXTURES = SCRIPTS / "testdata" / "gates"


def _committed() -> dict:
    """Passing results from testdata/gates, marked as produced by the checkout's engine.

    Gates no longer read committed results (VLD-10); these are test fixtures only.
    """
    from env_record import engine_tree_hash

    data = {
        "discipline": json.loads((FIXTURES / "discipline.json").read_text(encoding="utf-8")),
        "fp": json.loads((FIXTURES / "fp_strict.json").read_text(encoding="utf-8")),
        "structure": json.loads((FIXTURES / "structure.json").read_text(encoding="utf-8")),
    }
    current = engine_tree_hash()
    for result in data.values():
        result["environment"]["engine_tree_hash"] = current
    return data


def _fixture_paths(td: str) -> dict:
    paths = {}
    for key, value in _committed().items():
        path = Path(td) / f"{key}.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        paths[key] = path
    return paths


def _run_gates(data: dict, raw: dict | None = None) -> bool:
    """Gate result for these results; `raw` overrides a file's text (or None = absent)."""
    import contextlib
    import io

    raw = raw or {}
    with tempfile.TemporaryDirectory() as td:
        paths = {}
        for key, value in data.items():
            path = Path(td) / f"{key}.json"
            if key in raw:
                if raw[key] is not None:
                    path.write_text(raw[key], encoding="utf-8")
            else:
                path.write_text(json.dumps(value), encoding="utf-8")
            paths[key] = path
        with contextlib.redirect_stdout(io.StringIO()):
            return gates.gate_owned_only(
                discipline_path=paths["discipline"], fp_path=paths["fp"], structure_path=paths["structure"]
            )


def _struct_docs(d: dict) -> list:
    return d["structure"]["runs"][0]["documents"]


def _core_doc(d: dict, doc_id: str = "30_real_ca_warn_report") -> dict:
    return next(x for x in _struct_docs(d) if x["id"] == doc_id)


def test_gate_failure_paths() -> None:
    import copy

    base = _committed()
    check("gates pass on the committed results", _run_gates(base))

    def fails(name: str, mutate) -> None:
        d = copy.deepcopy(base)
        mutate(d)
        check(f"gate fails: {name}", not _run_gates(d))

    # CHK-1: core docs missing or failed
    fails("core doc missing", lambda d: d["structure"]["runs"][0].__setitem__(
        "documents", [x for x in _struct_docs(d) if x["id"] != "30_real_ca_warn_report"]))
    fails("core doc failed", lambda d: _core_doc(d).__setitem__("status", "extract_error"))
    # CHK-3: provenance
    fails("structure preset not auto", lambda d: d["structure"]["environment"].__setitem__("preset", "engine-v2"))
    fails("structure from other engine sources", lambda d: d["structure"]["environment"].__setitem__("engine_tree_hash", "0" * 64))
    fails("structure without environment", lambda d: d["structure"].pop("environment"))
    fails("structure from an old scorer", lambda d: d["structure"].__setitem__("scorer_version", 1))
    fails("discipline from other engine sources", lambda d: d["discipline"]["environment"].__setitem__("engine_tree_hash", "x"))
    fails("fp_strict preset not auto", lambda d: d["fp"]["environment"].__setitem__("preset", "fast"))
    # CHK-2 and CHK-4: discipline
    fails("discipline doc unscored", lambda d: d["discipline"]["summary"].__setitem__("n_scored", 24))
    fails("discipline exact rate low", lambda d: d["discipline"]["summary"].__setitem__("exact_count_rate", 0.5))
    fails("discipline over rate high", lambda d: d["discipline"]["summary"].__setitem__("over_doc_rate", 0.2))
    fails("discipline under rate high", lambda d: d["discipline"]["summary"].__setitem__("under_doc_rate", 0.2))
    # fp_strict
    fails("fp_strict zero rate low", lambda d: d["fp"]["summary"].__setitem__("fp_zero_rate", 0.85))
    fails("fp_strict too few docs", lambda d: d["fp"]["summary"].__setitem__("n_docs", 6))
    fails("fp_strict doc unscored", lambda d: d["fp"]["summary"].__setitem__("n_scored", 6))
    # floors
    def all_docs(d: dict, path: tuple, value: float) -> None:
        # Doc 42 is left alone: it has its own gate, which would otherwise fail instead.
        for x in _struct_docs(d):
            if x["id"] == "42_real_insurance_italian":
                continue
            m = x.get("metrics") or {}
            for k in path[:-1]:
                m = m.setdefault(k, {}) if isinstance(m, dict) else {}
            if isinstance(m, dict):
                m[path[-1]] = value
    def lower_cells(d: dict, by: float) -> None:
        for x in _struct_docs(d):
            if x["id"] != "42_real_insurance_italian" and (x.get("metrics") or {}).get("cell", {}).get("f1") is not None:
                x["metrics"]["cell"]["f1"] = max(0.0, x["metrics"]["cell"]["f1"] - by)
    # Each doc drops 0.04, inside the per-doc limit (0.05); the mean drops past its band (0.03).
    fails("mean cell F1 below floor, no single doc past its limit", lambda d: lower_cells(d, 0.04))
    fails("detection F1 below floor", lambda d: all_docs(d, ("detection_count", "f1"), 0.5))
    fails("IoU F1 below floor", lambda d: all_docs(d, ("detection_iou", "f1"), 0.5))
    fails("IoU missing while a floor exists (CHK-9)", lambda d: [x["metrics"].__setitem__("detection_iou", None) for x in _struct_docs(d)])
    # CHK-7: one doc dropping more than 0.05 fails, even when the mean holds
    fails("one doc drops 0.1 below the freeze", lambda d: _core_doc(d)["metrics"]["cell"].__setitem__(
        "f1", _core_doc(d)["metrics"]["cell"]["f1"] - 0.1))
    freeze = json.loads((BENCH / "real_track" / "freezes" / "g4_baseline.json").read_text(encoding="utf-8"))
    d = copy.deepcopy(base)
    _core_doc(d)["metrics"]["cell"]["f1"] -= 0.1
    check("per-doc drop is found", len(gates.per_doc_drops(d["structure"], freeze, 0.05, {})) == 1)
    check("a named exception allows it",
          gates.per_doc_drops(d["structure"], freeze, 0.05, {"30_real_ca_warn_report": {"reason": "x"}}) == [])
    _core_doc(d)["metrics"]["cell"]["f1"] += 0.06
    check("a drop within 0.05 passes", gates.per_doc_drops(d["structure"], freeze, 0.05, {}) == [])
    # nested doc 42
    fails("doc 42 table count", lambda d: _core_doc(d, "42_real_insurance_italian")["metrics"]["detection_count"].__setitem__("predicted", 1))
    fails("doc 42 cell F1", lambda d: _core_doc(d, "42_real_insurance_italian")["metrics"]["cell"].__setitem__("f1", 0.5))
    # CHK-9: missing, empty and unreadable inputs
    for key in ("discipline", "fp", "structure"):
        check(f"gate fails: {key} file missing", not _run_gates(base, {key: None}))
        check(f"gate fails: {key} file empty object", not _run_gates(base, {key: "{}"}))
        check(f"gate fails: {key} file not JSON", not _run_gates(base, {key: "not json"}))



def test_strict_discipline_fails_without_scores() -> None:
    """CHK-2: a binary that always fails leaves every doc unscored; --strict must fail."""
    false_bin = Path("/usr/bin/false")
    if not false_bin.is_file():
        print("  SKIP strict discipline (no /usr/bin/false)")
        return
    with tempfile.TemporaryDirectory() as td:
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "run_detect_discipline.py"), "--binary", str(false_bin),
             "--strict", "--limit", "3", "--out", str(Path(td) / "d.json")],
            capture_output=True, text=True, cwd=str(REPO),
        )
        check("discipline --strict fails when no doc is scored", r.returncode == 1, r.stdout[-300:])
        summary = json.loads((Path(td) / "d.json").read_text(encoding="utf-8"))["summary"]
        check("unscored docs are listed", len(summary["failed_ids"]) == 3, str(summary))


def main() -> int:
    print("test_check_owned_gates: P0.6 owned contract...")
    test_argparse_binary_and_owned()
    test_owned_gates_file()
    test_owned_only_no_icdar_load()
    test_compare_dumps()
    test_compare_cli_roundtrip()
    test_dump_dry_run()
    test_check_owned_gates_cli()
    test_retired_command_points_to_replacement()
    test_ci_yml_uses_current_commands()
    test_notes_not_control_plane()
    test_gate_failure_paths()
    test_strict_discipline_fails_without_scores()
    print(f"test_check_owned_gates: {passed} passed, {failed} failed")
    if failed:
        return 1
    print(f"test_check_owned_gates: OK ({passed} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
