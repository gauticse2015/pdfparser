#!/usr/bin/env python3
"""Unit tests for validate.py and its helpers. Needs no binary and no local PDFs.

Run: python3 benchmark/scripts/test_validation_tools.py
"""
from __future__ import annotations

import gzip
import json
import signal
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import compare_table_dumps as cmp  # noqa: E402
import env_record  # noqa: E402
import run_robustness_corpus as robust  # noqa: E402
import validate  # noqa: E402

failed = 0
passed = 0


def check(name: str, cond: bool) -> None:
    global failed, passed
    if cond:
        passed += 1
    else:
        failed += 1
        print(f"FAIL {name}")


# Outcome classification
check("classify ok", robust.classify(0) == "ok")
check("classify refused", robust.classify(2) == "refused")
check("classify panic", robust.classify(101) == "panic")
check("classify abort", robust.classify(-signal.SIGABRT) == "abort")
check("classify segv", robust.classify(-signal.SIGSEGV) == "abort")
check("classify hang", robust.classify(None) == "hang")
check("classify other", robust.classify(1) == "other")

# A regression and an improvement must both be reported
check("no diffs", robust.differences({"a": "ok"}, {"a": "ok"}) == [])
check("regression", len(robust.differences({"a": "ok"}, {"a": "abort"})) == 1)
check("improvement", len(robust.differences({"a": "abort"}, {"a": "ok"})) == 1)
check("unknown file", len(robust.differences({}, {"a": "ok"})) == 1)

# SEC-21: time and memory limits, and outcomes no committed file may have
R = robust.Result
limits = {"seconds": 5, "rss_mb": 400}
files = {"a.pdf": {}, "b.pdf": {"max_seconds": 10}, "c.pdf": {"max_rss_mb": 50}}
check("within limits", robust.limit_failures(files, limits, {"a.pdf": R("ok", 4.9, 399)}) == [])
check("too slow", len(robust.limit_failures(files, limits, {"a.pdf": R("ok", 5.1, 10)})) == 1)
check("too big", len(robust.limit_failures(files, limits, {"a.pdf": R("refused", 0.1, 401)})) == 1)
check("per-file time limit", robust.limit_failures(files, limits, {"b.pdf": R("ok", 9.0, 10)}) == [])
check("per-file memory limit", len(robust.limit_failures(files, limits, {"c.pdf": R("ok", 0.1, 60)})) == 1)
check("a hang is not also 'slow'", robust.limit_failures(files, limits, {"a.pdf": R("hang", 10.0, 5)}) == [])
for bad in ("panic", "abort", "hang", "other"):
    check(f"{bad} is unacceptable", len(robust.unacceptable({"a.pdf": R(bad, 1, 1)})) == 1)
check("ok and refused are acceptable", robust.unacceptable({"a": R("ok", 1, 1), "b": R("refused", 1, 1)}) == [])
manifest = json.loads(robust.MANIFEST.read_text())
check("manifest has limits per group", set(manifest["limits"]) >= {"default", "stress"})
check(
    "no committed baseline is a crash or hang",
    all(f["baseline"] in robust.ACCEPTABLE for f in manifest["files"]),
)
check("hang timeout above the time limit", all(
    manifest["timeout_seconds"][g] > manifest["limits"][g]["seconds"] for g in ("default", "stress")
))

# Environment record
with tempfile.TemporaryDirectory() as td:
    binary = Path(td) / "pdfparser"
    binary.write_bytes(b"abc")
    rec = env_record.environment_record(binary, "auto")
    check("record schema", rec["schema"] == env_record.SCHEMA)
    check(
        "record binary hash",
        rec["binary_sha256"]
        == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    )
    check("record preset", rec["preset"] == "auto")
    check("record renderers", set(rec["renderers"]) == set(env_record.RENDERERS))
    check("record has no local path", td not in json.dumps(rec))
    check(
        "record missing binary",
        env_record.environment_record(Path(td) / "nope", None)["binary_sha256"] is None,
    )

# Dump loading: plain and gzip give the same data
with tempfile.TemporaryDirectory() as td:
    data = {"schema": cmp.SCHEMA, "documents": []}
    plain = Path(td) / "d.json"
    plain.write_text(json.dumps(data), encoding="utf-8")
    packed = Path(td) / "d.json.gz"
    with gzip.open(packed, "wt", encoding="utf-8") as f:
        json.dump(data, f)
    check("load plain", cmp.load_dump(plain) == data)
    check("load gz", cmp.load_dump(packed) == data)

# Per-document change report
old = {"a": {"cell": 0.5, "shape": 1.0}, "b": {"cell": 0.9, "shape": 1.0}, "c": {"cell": 0.1, "shape": 0.0}}
new = {"a": {"cell": 0.5, "shape": 1.0}, "b": {"cell": 0.2, "shape": 1.0}, "d": {"cell": 0.3, "shape": 0.0}}
changes = validate.score_changes(old, new)
check("no change, no line", not any(line.startswith("a:") for line in changes))
check("changed doc reported", any(line.startswith("b:") and "0.9 -> 0.2" in line for line in changes))
check("removed doc reported", "c: removed" in changes)
check("added doc reported", "d: added" in changes)
check("identical scores report nothing", validate.score_changes(old, old) == [])
check("tiny float noise ignored", validate.score_changes({"a": {"cell": 0.5}}, {"a": {"cell": 0.5 + 1e-9}}) == [])

# Stability
check("timing ignored", validate.strip_timing({"elapsed_ms": 1, "a": [{"elapsed_ms": 2, "b": 3}]}) == {"a": [{"b": 3}]})
check("same results are stable", validate.unstable_docs({"a": ["x", "x"]}) == [])
check("different results are unstable", validate.unstable_docs({"a": ["x", "y"], "b": ["z", "z"]}) == ["a"])
check("a run that fails once is unstable", validate.unstable_docs({"a": ["x", "exit 2"]}) == ["a"])

# A phase can't pass while something is failing or not automated yet
check("exit pass", validate.exit_outcome({"pr": True}, []) == validate.PASS)
check("exit pending never passes", validate.exit_outcome({"pr": True}, ["todo"]) == validate.CANNOT_RUN)
check("exit failure outranks pending", validate.exit_outcome({"pr": False}, ["todo"]) == validate.FAIL)
check("every TA phase has criteria", sorted(validate.EXIT_CRITERIA) == list(range(11)))
known_checks = {"pr", "output", "identical", "stable", "robustness", "plan_on_main", "dry_run", "gold_signoff", "regression_suite", "freeze", "corpus_committed"}
# TA-1's one manual item, the GLD-16 sign-off, is now checked from the goldens.
# TA-3's fuzz item became mutation_smoke.rs, which runs in `pr` (owner, 2026-12-12).
fully_automated = {1, 3}
for number, spec in validate.EXIT_CRITERIA.items():
    check(f"ta-{number} uses known checks", set(spec["checks"]) <= known_checks)
    check(f"ta-{number} lists manual items", bool(spec["manual"]) or number in fully_automated)

# pr: every script exists, and CI can't drift from the one list of checks
for script in validate.PYTHON_CHECKS:
    check(f"{script} exists", (SCRIPTS / script).is_file())
ci = (SCRIPTS.parents[1] / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
for name, cmd in validate.RUST_CHECKS:
    check(f"ci runs {name}", " ".join(cmd) in ci)
check("ci runs the python checks", "validate.py pr --only python" in ci)

# The guard must see a further edit to a file that's already modified
with tempfile.TemporaryDirectory() as td:
    import subprocess as sp

    original_repo = validate.REPO
    validate.REPO = Path(td)
    sp.run(["git", "init", "-q"], cwd=td, check=True)
    tracked = Path(td) / "f.txt"
    tracked.write_text("one\n")
    sp.run(["git", "add", "f.txt"], cwd=td, check=True)
    sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x"], cwd=td, check=True)
    tracked.write_text("two\n")
    first = validate.git_status()
    check("guard reads a git tree", first is not None)
    tracked.write_text("three\n")
    check("guard sees further edit to a modified file", validate.git_status() != first)
    tracked.write_text("two\n")
    check("guard is stable when nothing changes", validate.git_status() == first)
    tracked.write_text("four\n")
    check("guard names the changed file (VLD-12)", validate.changed_paths(first, validate.git_status()) == ["f.txt"])
    (Path(td) / "new.txt").write_text("x\n")
    check("guard names a new untracked file", "new.txt" in validate.changed_paths(first, validate.git_status()))
    tracked.write_text("two\n")
    (Path(td) / "new.txt").unlink()
    validate.REPO = original_repo

# The corpus scan must leave out files meant to misbehave
check("stable skips robustness files", not any("robustness" in p.parts for p in validate.corpus_pdfs()))
check("stable finds the corpus", len(validate.corpus_pdfs()) > 100)

# GLD-16 check: passes only when every listed gold is human_reviewed with by and at
original_bench = validate.BENCH
with tempfile.TemporaryDirectory() as td:
    gold_dir = Path(td) / "real_track" / "gold"
    gold_dir.mkdir(parents=True)
    signed = {"status": "human_reviewed", "provenance": {"human_signoff": {"by": "a", "at": "2026-12-11"}}}
    for doc in validate.GLD16_SIGNOFF_DOCS:
        (gold_dir / f"{doc}.json").write_text(json.dumps(signed))
    validate.BENCH = Path(td)
    check("signoff passes when all are signed", validate.check_gold_signoff())
    first = gold_dir / f"{validate.GLD16_SIGNOFF_DOCS[0]}.json"
    first.write_text(json.dumps({"status": "ai_reviewed", "provenance": {"human_signoff": None}}))
    check("signoff fails on an unsigned gold", not validate.check_gold_signoff())
    first.write_text(json.dumps({"status": "human_reviewed", "provenance": {"human_signoff": {"by": "a"}}}))
    check("signoff fails without a date", not validate.check_gold_signoff())
    validate.BENCH = original_bench

# CHK-6: the ICDAR guard refuses competition PDFs and gold, not reports about them
import assert_no_icdar as icdar  # noqa: E402
for bad in ["corpus/eu-001.pdf", "real_track/us-012a.pdf", "results/eu-001-str.xml",
            "corpus/x/eu-014-reg.xml", "ground_truth/anything-str.xml", "downloads/icdar2013/a.txt"]:
    check(f"icdar guard refuses {bad}", bool(icdar.forbidden(bad, True)))
for ok_path in ["results/icdar_failure_analysis.json", "results/camelot_icdar_headtohead.json",
                "results/icdar_competitive_report.md", "corpus/01_simple_text.pdf"]:
    check(f"icdar guard allows {ok_path}", not icdar.forbidden(ok_path, True))
check("icdar guard scans results", any(d.name == "results" for d in icdar.SCAN_DIRS))

# CHK-3: the engine hash follows engine sources, not test files
with tempfile.TemporaryDirectory() as td:
    import subprocess as sp2

    root = Path(td)
    (root / "crates/a/src").mkdir(parents=True)
    (root / "crates/a/tests").mkdir(parents=True)
    (root / "crates/a/src/lib.rs").write_text("pub fn f() {}\n")
    (root / "crates/a/tests/t.rs").write_text("#[test] fn t() {}\n")
    (root / "Cargo.toml").write_text("[workspace]\n")
    sp2.run(["git", "init", "-q"], cwd=td, check=True)
    h0 = env_record.engine_tree_hash(root)
    (root / "crates/a/tests/t.rs").write_text("#[test] fn t() { assert!(true) }\n")
    check("engine hash ignores a test-only change", env_record.engine_tree_hash(root) == h0)
    (root / "crates/a/src/lib.rs").write_text("pub fn f() -> u8 { 1 }\n")
    check("engine hash changes with engine sources", env_record.engine_tree_hash(root) != h0)
    (root / "crates/a/src/new.rs").write_text("// untracked\n")
    h1 = env_record.engine_tree_hash(root)
    (root / "crates/a/src/new.rs").write_text("// edited\n")
    check("engine hash sees untracked engine files", env_record.engine_tree_hash(root) != h1)
    lf = env_record.engine_tree_hash(root)
    (root / "crates/a/src/lib.rs").write_bytes(b"pub fn f() -> u8 { 1 }\r\n")
    check("engine hash ignores CRLF line endings", env_record.engine_tree_hash(root) == lf)

print(f"test_validation_tools: {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
