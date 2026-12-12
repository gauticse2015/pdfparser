#!/usr/bin/env python3
"""One command for validating a change. Pick by what you changed:

  validate.py pr            anything: fmt, clippy, tests, policy and gold checks
  validate.py output        code that can change output: live suites, floors, per-doc changes
  validate.py identical     code that must not change output: dump vs baseline
  validate.py stable        parsing or ordering: repeat runs must match exactly
  validate.py robustness    malformed-input handling: crash corpus outcomes
  validate.py exit ta-N     finishing a TA phase: its exit criteria

Results go to target/validate/<timestamp>-<command>/. Validating never changes a
committed file, and a command fails if one changes.

Exit: 0 pass, 1 fail, 2 could not run or not fully automated yet.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

SCRIPTS = Path(__file__).resolve().parent
BENCH = SCRIPTS.parent
REPO = BENCH.parent
sys.path.insert(0, str(SCRIPTS))

from env_record import environment_record  # noqa: E402

RT = BENCH / "real_track"
VALIDATE_DIR = REPO / "target" / "validate"
RELEASE_BIN = REPO / "target" / "release" / "pdfparser"
BASELINE_DUMP = RT / "freezes" / "baseline_dump_auto.json.gz"
BASELINE_ENV = RT / "freezes" / "baseline_dump_auto.env.json"
PLAN_DOC = "docs/implementation-plan-table-accuracy-cycle.md"

PASS, FAIL, CANNOT_RUN = 0, 1, 2

# Corrected goldens, TA-1 engine and scorer. Cell is below the 0.710 first estimated, because
# DEC-3 merged doc 37's wrapped headers into one row, which the engine still splits.
# GLD-16 sign-off (2026-12-11) added doc 33's two summary tables (0.679/0.733/0.889 before).
# The engine finds only the main grid, and the greedy table pairing gives it to the first
# gold table, so doc 33 scores 0 until MET-3 replaces the pairing.
# These are per-doc means under the TA-1 scorer (scorer_version absent), so `exit ta-1`
# can't reproduce them after TA-2's scorer changes; it now checks only that they're recorded.
TA1_DRY_RUN = {"mean_cell_f1": 0.612, "mean_shape_exact_rate": 0.667, "mean_det_count_f1": 0.861}
TA1_DRY_RUN_TOLERANCE = 0.01

# The single list of `pr` checks. CI's Rust job runs on three OSes, where `python3` isn't
# dependable, so it spells these out. test_validation_tools.py fails if they drift.
RUST_CHECKS = [
    ("cargo fmt", ["cargo", "fmt", "--all", "--", "--check"]),
    ("cargo clippy", ["cargo", "clippy", "--workspace", "--all-targets", "--", "-D", "warnings"]),
    ("cargo test", ["cargo", "test", "--workspace"]),
]
PYTHON_CHECKS = [
    "test_iou_metrics.py",
    "test_scoring.py",
    "test_reports.py",
    "test_structure_track.py",
    "test_mutations.py",
    "test_latency_freeze.py",
    "test_check_owned_gates.py",
    "test_validation_tools.py",
    "assert_no_icdar.py",
    "validate_structure_gold.py",
]
# These read PDFs with pdfplumber, so they need an interpreter that has it.
GOLD_CHECKS = ["test_gold_validators.py", "gold_content_check.py"]
GOLD_REQUIREMENTS = "benchmark/requirements-validate.txt"

# What each TA phase can check automatically so far. `checks` run; `pending` isn't built
# yet, so `exit ta-N` reports it as incomplete rather than passing. Each phase moves its
# entries from pending to checks as it builds them.
EXIT_CRITERIA: dict[int, dict[str, list[str]]] = {
    0: {
        "checks": ["robustness", "plan_on_main"],
        "pending": [],
        "manual": ["All decisions in TA-0 have a recorded answer"],
    },
    1: {
        # `pr` includes the gold schema, duplicate-PDF and PDF-content checks.
        "checks": ["pr", "dry_run", "gold_signoff"],
        "pending": [],
        "manual": [],
    },
    2: {
        # `pr` runs the scorer and gate negative tests and the mutation check (CHK-8).
        "checks": ["pr", "output", "stable", "regression_suite", "freeze"],
        "pending": [],
        "manual": ["Review of why the numbers changed"],
    },
    3: {
        # robustness: both groups, no crash or hang, each file within its time and memory
        # limits (SEC-21). output: Fast latency within the freeze budget, owned floors.
        "checks": ["pr", "robustness", "identical", "output", "corpus_committed"],
        "pending": [],
        "manual": [],  # Fuzzing: mutation_smoke.rs runs in `pr` (cargo test); nightly fuzz job
    },
    4: {
        "checks": ["output"],
        "pending": ["Default-output evaluation (MET-18)", "Data-loss tests"],
        "manual": ["R003 sample count", "Review of any new false positives"],
    },
    5: {
        "checks": ["output", "stable"],
        "pending": ["U+FFFD count", "Font test files"],
        "manual": ["A reason for each file still containing U+FFFD"],
    },
    6: {
        "checks": ["output", "stable"],
        "pending": ["Named document targets", "Per-document floors (CHK-7)"],
        "manual": ["Review of each change above 0.05"],
    },
    7: {
        "checks": ["pr"],
        "pending": ["Held-out suite sizes", "Held-out baseline present"],
        "manual": ["Second-pass label review"],
    },
    8: {
        "checks": ["output"],
        "pending": ["Held-out scores", "Document-name check (FIT-11)", "Line counts"],
        "manual": ["Reasons for accepted score drops"],
    },
    9: {
        "checks": ["output"],
        "pending": ["Quality targets"],
        "manual": ["Any revised target", "External ICDAR report"],
    },
    10: {
        "checks": ["output"],
        "pending": ["Shadow difference report"],
        "manual": ["Rollback test"],
    },
}


class Run:
    """One validate.py invocation: where its logs and results go, and how steps went."""

    def __init__(self, command: str) -> None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        self.dir = VALIDATE_DIR / f"{stamp}-{command}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.failed: list[str] = []
        print(f"results: {self.dir.relative_to(REPO)}")

    def step(self, name: str, cmd: list[str]) -> bool:
        """Run a command, logging its output. Print the end of the log if it fails."""
        log = self.dir / (name.replace(" ", "_") + ".log")
        start = time.monotonic()
        with log.open("w", encoding="utf-8") as f:
            try:
                rc = subprocess.run(cmd, cwd=REPO, stdout=f, stderr=subprocess.STDOUT).returncode
            except OSError as e:
                f.write(f"could not run: {e}\n")
                rc = -1
        took = time.monotonic() - start
        if rc == 0:
            print(f"  PASS  {name} ({took:.1f}s)")
            return True
        print(f"  FAIL  {name} (exit {rc}, {took:.1f}s); log: {log.relative_to(REPO)}")
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]:
            print(f"        {line}")
        self.failed.append(name)
        return False

    def finish(self, before: Optional[str]) -> int:
        """Fail if validating changed a committed file. Print the overall result."""
        after = git_status()
        if before is not None and after != before:
            print("  FAIL  files in the repo changed while validating:")
            for path in changed_paths(before, after or ""):
                print(f"        {path}")
            self.failed.append("working tree changed")
        if self.failed:
            print(f"RESULT: FAIL ({', '.join(self.failed)})")
            return FAIL
        print("RESULT: PASS")
        return PASS


def git_status() -> Optional[str]:
    """Fingerprint of the working tree, or None outside a git checkout.

    One line per changed path: its `git status` code, the path, and a hash of its current
    content, so a further edit to an already modified file still shows. `changed_paths`
    compares two fingerprints by path (VLD-12).
    """
    try:
        status = subprocess.run(
            ["git", "status", "--porcelain", "-z", "--untracked-files=all"], cwd=REPO, capture_output=True, timeout=60
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if status.returncode != 0:
        return None
    lines = []
    for entry in status.stdout.decode("utf-8", "replace").split("\0"):
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        target = REPO / path
        digest = hashlib.sha256(target.read_bytes()).hexdigest()[:16] if target.is_file() else "-"
        lines.append(f"{code}\t{path}\t{digest}")
    return "\n".join(sorted(lines))


def changed_paths(before: str, after: str) -> list[str]:
    """Paths whose status or content differs between two `git_status` fingerprints."""
    def by_path(fp: str) -> dict[str, str]:
        return {line.split("\t")[1]: line for line in fp.splitlines() if line.count("\t") == 2}

    b, a = by_path(before), by_path(after)
    return sorted(p for p in set(b) | set(a) if b.get(p) != a.get(p))


def resolve_binary(args: argparse.Namespace, run: Run) -> Optional[Path]:
    """Use --binary, or build the release CLI so results match the current sources."""
    if args.binary:
        if not args.binary.is_file():
            print(f"  FAIL  missing binary: {args.binary}")
            run.failed.append("binary")
            return None
        return args.binary.resolve()
    if not run.step("build", ["cargo", "build", "--release", "-p", "pdfparser-cli"]):
        return None
    return RELEASE_BIN


def write_env(run: Run, binary: Optional[Path], preset: Optional[str] = "auto") -> None:
    (run.dir / "env.json").write_text(
        json.dumps(environment_record(binary, preset), indent=2) + "\n", encoding="utf-8"
    )


# ---- pr ---------------------------------------------------------------------------


def has_pdfplumber(python: str) -> bool:
    try:
        return subprocess.run([python, "-c", "import pdfplumber"], capture_output=True, timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def python_with_pdfplumber() -> Optional[str]:
    """This interpreter if it has pdfplumber, otherwise the repo's .venv if that does."""
    for python in (sys.executable, str(REPO / ".venv" / "bin" / "python")):
        if Path(python).exists() and has_pdfplumber(python):
            return python
    return None


def cmd_pr(args: argparse.Namespace) -> int:
    before = git_status()
    run = Run("pr")
    if args.only in (None, "rust"):
        for name, cmd in RUST_CHECKS:
            run.step(name, cmd)
    if args.only in (None, "python"):
        for script in PYTHON_CHECKS:
            run.step(script.removesuffix(".py"), [sys.executable, str(SCRIPTS / script)])
        python = python_with_pdfplumber()
        if python is None:
            print(
                "  FAIL  gold checks need pdfplumber. Set it up with:\n"
                f"        python3 -m venv .venv && .venv/bin/pip install -r {GOLD_REQUIREMENTS}"
            )
            run.failed.append("gold checks")
        else:
            for script in GOLD_CHECKS:
                run.step(script.removesuffix(".py"), [python, str(SCRIPTS / script)])
    return run.finish(before)


# ---- output -----------------------------------------------------------------------


def doc_scores(results_path: Path) -> dict[str, dict[str, Any]]:
    """Per-document scores from a real_structure result file."""
    data = json.loads(results_path.read_text(encoding="utf-8"))
    scores: dict[str, dict[str, Any]] = {}
    for doc in data.get("documents") or []:
        metrics = doc.get("metrics") or {}
        scores[doc["id"]] = {
            "cell": (metrics.get("cell") or {}).get("f1"),
            "shape": (metrics.get("structure") or {}).get("shape_exact_rate"),
            "tables": metrics.get("n_pred"),
            "status": doc.get("status"),
        }
    return scores


def score_changes(old: dict[str, dict], new: dict[str, dict], tol: float = 1e-6) -> list[str]:
    """Readable lines for every per-document difference, largest cell change first."""

    def differs(a: Any, b: Any) -> bool:
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return abs(a - b) > tol
        return a != b

    found: list[tuple[float, str]] = []
    for doc in sorted(old.keys() | new.keys()):
        a, b = old.get(doc), new.get(doc)
        if a is None or b is None:
            found.append((1.0, f"{doc}: {'added' if a is None else 'removed'}"))
            continue
        parts = [f"{k} {a.get(k)} -> {b.get(k)}" for k in a if differs(a.get(k), b.get(k))]
        if parts:
            ac, bc = a.get("cell"), b.get("cell")
            size = abs(ac - bc) if isinstance(ac, (int, float)) and isinstance(bc, (int, float)) else 1.0
            found.append((size, f"{doc}: {', '.join(parts)}"))
    return [line for _, line in sorted(found, key=lambda x: -x[0])]


def previous_output_run(current: Path) -> Optional[Path]:
    runs = sorted(p for p in VALIDATE_DIR.glob("*-output") if p != current and (p / "structure.json").is_file())
    return runs[-1] if runs else None


def cmd_output(args: argparse.Namespace) -> int:
    before = git_status()
    run = Run("output")
    binary = resolve_binary(args, run)
    if binary is None:
        return run.finish(before)
    write_env(run, binary)
    d = run.dir
    bin_args = ["--binary", str(binary)]
    py = sys.executable
    run.step("detect_discipline", [py, str(SCRIPTS / "run_detect_discipline.py"), *bin_args, "--out", str(d / "discipline.json")])
    run.step("fp_strict", [py, str(SCRIPTS / "run_fp_strict.py"), *bin_args, "--out", str(d / "fp_strict.json")])
    run.step("real_structure", [py, str(SCRIPTS / "run_real_structure.py"), *bin_args, "--out", str(d / "structure.json")])
    run.step("latency_probe", [py, str(SCRIPTS / "run_latency_probe.py"), *bin_args, "--out", str(d / "latency.json")])
    if not run.failed:
        run.step("owned_gates", [py, str(SCRIPTS / "check_owned_gates.py"), "--discipline", str(d / "discipline.json"), "--fp-strict", str(d / "fp_strict.json"), "--structure", str(d / "structure.json")])
        run.step("latency_freeze", [py, str(SCRIPTS / "check_latency_freeze.py"), "--live", str(d / "latency.json")])
        summary = json.loads((d / "structure.json").read_text(encoding="utf-8")).get("summary") or {}
        def num(key: str) -> str:
            v = summary.get(key)
            return "n/a" if v is None else f"{v:.4f}"

        print(f"  mean per doc: cell {num('mean_cell_f1')}, shape {num('mean_shape_exact_rate')}, detection {num('mean_det_count_f1')}")
        print(f"  pooled micro: cell {num('micro_cell_f1')}, shape {num('micro_shape_exact_rate')}, detection {num('micro_det_count_f1')}")
        previous = args.compare_to or previous_output_run(d)
        if previous is None:
            print("  per-document changes: no earlier run to compare with")
        else:
            changes = score_changes(doc_scores(previous / "structure.json"), doc_scores(d / "structure.json"))
            print(f"  per-document changes vs {previous.name}: {len(changes)}")
            for line in changes:
                print(f"    {line}")
    return run.finish(before)


# ---- identical --------------------------------------------------------------------


def cmd_identical(args: argparse.Namespace) -> int:
    before = git_status()
    run = Run("identical")
    binary = resolve_binary(args, run)
    if binary is None:
        return run.finish(before)
    after_json = run.dir / "after.json"
    dumped = run.step("dump", [sys.executable, str(SCRIPTS / "dump_product_tables.py"), "--binary", str(binary), "--freeze", str(RT / "freezes" / "g2.json"), "--structure-manifest", str(RT / "manifests" / "real_structure_v0.json"), "--out", str(after_json)])
    if not dumped:
        return run.finish(before)
    if args.update_baseline:
        return update_baseline(after_json, binary, args.allow_dirty)
    write_env(run, binary)
    if not BASELINE_DUMP.is_file():
        print(f"  cannot compare: no baseline at {BASELINE_DUMP.relative_to(REPO)}")
        return CANNOT_RUN
    if BASELINE_ENV.is_file() and json.loads(BASELINE_ENV.read_text(encoding="utf-8")).get("engine_sources_dirty"):
        print("  note: baseline was recorded from uncommitted engine sources")
    run.step("compare_dumps", [sys.executable, str(SCRIPTS / "compare_table_dumps.py"), "--before", str(BASELINE_DUMP), "--after", str(after_json)])
    return run.finish(before)


def update_baseline(dump: Path, binary: Path, allow_dirty: bool) -> int:
    """Replace the comparison baseline. This is the one command that writes to the repo."""
    env = environment_record(binary, "auto")
    if env["engine_sources_dirty"] and not allow_dirty:
        print("  refusing: engine sources have uncommitted changes (pass --allow-dirty to override)")
        return CANNOT_RUN
    # The binary path differs per machine and isn't part of what's compared.
    data = json.loads(dump.read_text(encoding="utf-8"))
    data["binary"] = "pdfparser"
    payload = json.dumps(data, sort_keys=True).encode("utf-8")
    BASELINE_DUMP.write_bytes(gzip.compress(payload, compresslevel=9, mtime=0))
    BASELINE_ENV.write_text(json.dumps(env, indent=2) + "\n", encoding="utf-8")
    print(f"  wrote {BASELINE_DUMP.relative_to(REPO)} and its environment record")
    return PASS


# ---- stable -----------------------------------------------------------------------


def corpus_pdfs() -> list[Path]:
    """Every corpus PDF. The robustness set is excluded: it's meant to misbehave."""
    roots = [BENCH / "corpus", BENCH / "downloads"]
    found = [p for root in roots for p in root.rglob("*.pdf")]
    return sorted(p for p in found if "robustness" not in p.parts)


def strip_timing(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: strip_timing(v) for k, v in value.items() if k != "elapsed_ms"}
    if isinstance(value, list):
        return [strip_timing(v) for v in value]
    return value


def output_fingerprint(binary: Path, pdf: Path, timeout: float) -> str:
    """Hash of the full JSON output minus timing, or the way the run ended."""
    cmd = [str(binary), "extract", "--tables", "--format", "json", str(pdf)]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "timeout"
    if p.returncode != 0:
        return f"exit {p.returncode}"
    text = json.dumps(strip_timing(json.loads(p.stdout)), sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def unstable_docs(fingerprints: dict[str, list[str]]) -> list[str]:
    return sorted(doc for doc, seen in fingerprints.items() if len(set(seen)) > 1)


def cmd_stable(args: argparse.Namespace) -> int:
    before = git_status()
    run = Run("stable")
    binary = resolve_binary(args, run)
    if binary is None:
        return run.finish(before)
    write_env(run, binary)
    pdfs = corpus_pdfs()
    if getattr(args, "sample", None):
        # Every Nth file: spread over all corpus folders, and the same files every time.
        pdfs = pdfs[:: max(1, len(pdfs) // args.sample)][: args.sample]
    jobs = [pdf for pdf in pdfs for _ in range(args.runs)]
    workers = min(os.cpu_count() or 2, 6)
    with ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(lambda pdf: output_fingerprint(binary, pdf, args.timeout), jobs))
    fingerprints: dict[str, list[str]] = {}
    for pdf, result in zip(jobs, results):
        fingerprints.setdefault(str(pdf.relative_to(BENCH)), []).append(result)
    unstable = unstable_docs(fingerprints)
    print(f"  {len(pdfs)} PDFs, {args.runs} runs each")
    if unstable:
        print(f"  FAIL  {len(unstable)} documents changed between runs:")
        for doc in unstable:
            print(f"        {doc}")
        run.failed.append("stable")
    else:
        print("  PASS  every document gave identical output on every run")
    return run.finish(before)


# ---- robustness -------------------------------------------------------------------


def cmd_robustness(args: argparse.Namespace) -> int:
    before = git_status()
    run = Run("robustness")
    binary = resolve_binary(args, run)
    if binary is None:
        return run.finish(before)
    # SEC-21: both groups, each file against its outcome, time and memory limits.
    for group in ("default", "stress"):
        cmd = [
            sys.executable, str(SCRIPTS / "run_robustness_corpus.py"), "--binary", str(binary),
            "--group", group, "--check", "--json", str(run.dir / f"robustness_{group}.json"),
        ]
        rc = subprocess.run(cmd, cwd=REPO).returncode
        if rc == CANNOT_RUN:
            print("RESULT: COULD NOT RUN (robustness PDFs are missing)")
            return CANNOT_RUN
        if rc != 0:
            run.failed.append(f"robustness {group}")
    return run.finish(before)


# ---- exit -------------------------------------------------------------------------


def check_dry_run(args: argparse.Namespace) -> bool:
    """Scores with corrected goldens, before TA-2 changes the scorer.

    Only meaningful while closing TA-1: the TA-2 scorer fixes change these on purpose.
    TA-1 closed on 2026-12-11 under scorer 1. With a later scorer the values can't be
    reproduced, so the check says it is superseded instead of comparing.
    """
    from metriclib.tables import SCORER_VERSION

    if SCORER_VERSION > 1:
        print(f"  SUPERSEDED  TA-1 dry-run values were measured with scorer 1; this is scorer {SCORER_VERSION}.")
        print("              TA-1 closed 2026-12-11; see the plan's completion log. Running output only.")
        return cmd_output(argparse.Namespace(binary=args.binary, compare_to=None)) == PASS
    sub = argparse.Namespace(binary=args.binary, compare_to=None)
    if cmd_output(sub) != PASS:
        return False
    runs = sorted(p for p in VALIDATE_DIR.glob("*-output") if (p / "structure.json").is_file())
    summary = json.loads((runs[-1] / "structure.json").read_text(encoding="utf-8"))["summary"]
    good = True
    for key, expected in TA1_DRY_RUN.items():
        actual = summary[key]
        near = abs(actual - expected) <= TA1_DRY_RUN_TOLERANCE
        good = good and near
        print(f"  {'PASS' if near else 'FAIL'}  {key}: {actual:.3f}, expected {expected:.3f}")
    return good


# Goldens built with vision input, which GLD-16 requires a person to sign off.
GLD16_SIGNOFF_DOCS = [
    "31_real_background_checks", "32_real_census_table324", "R003_bea_gdp_sample",
    "R010_bea_nipa_highlights", "42_real_insurance_italian", "43_real_row_span_gmc",
    "44_real_spanning_cells", "45_real_campaign_donors", "R018_camelot_health",
]


def check_gold_signoff() -> bool:
    """GLD-16: each vision-built gold is human_reviewed, with a named sign-off and date."""
    good = True
    for doc in GLD16_SIGNOFF_DOCS:
        gold = json.loads((BENCH / "real_track" / "gold" / f"{doc}.json").read_text(encoding="utf-8"))
        signoff = (gold.get("provenance") or {}).get("human_signoff") or {}
        ok = gold.get("status") == "human_reviewed" and bool(signoff.get("by")) and bool(signoff.get("at"))
        good = good and ok
        print(f"  {'PASS' if ok else 'FAIL'}  {doc}: " + (f"signed off by {signoff['by']} on {signoff['at']}" if ok else "no human sign-off"))
    return good


def check_regression_suite() -> bool:
    """The synthetic accuracy suite runs from this checkout (MET-0); pdfparser crashes on
    nothing but the known encrypted-PDF doc."""
    tag = "exit_check"
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / "run_accuracy_benchmark.py"), "--suite", "regression", "--libs", "pdfparser", "--tag", tag],
        cwd=REPO, capture_output=True, text=True,
    )
    path = BENCH / "results" / f"accuracy_results_{tag}.json"
    ok_run = r.returncode == 0 and path.is_file()
    failed = []
    if ok_run:
        rows = json.loads(path.read_text(encoding="utf-8"))["rows"]
        failed = [x["doc_id"] for x in rows if not x.get("success") and not x.get("skipped")]
    for f in (BENCH / "results").glob(f"*_{tag}.*"):
        f.unlink()
    good = ok_run and set(failed) <= {"12_encrypted_password"}
    print(f"  {'PASS' if good else 'FAIL'}  regression suite ran" + (f"; failed docs {failed}" if failed else ""))
    return good


def check_freeze() -> bool:
    """BASE-1 and BASE-2: the baseline freeze exists, comes from clean engine sources and
    the current scorer, and the owned floors were derived from it."""
    from metriclib.tables import SCORER_VERSION

    fz = BENCH / "real_track" / "freezes"
    try:
        freeze = json.loads((fz / "g4_baseline.json").read_text(encoding="utf-8"))
        floors = json.loads((fz / "owned_gates_v1.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"  FAIL  freeze or floors missing: {e}")
        return False
    checks = {
        "freeze from clean engine sources": freeze["environment"].get("engine_sources_dirty") is False,
        "freeze uses the current scorer": freeze.get("scorer_version") == SCORER_VERSION,
        "freeze has per-doc values": len(freeze.get("documents") or []) >= 18,
        "floors derived from this freeze": floors.get("source_freeze") == "g4_baseline.json"
        and floors.get("source_commit") == freeze["environment"].get("commit"),
    }
    for name, passed in checks.items():
        print(f"  {'PASS' if passed else 'FAIL'}  {name}")
    return all(checks.values())


def check_corpus_committed() -> bool:
    """TA-3 exit: every robustness file is in git (or built by a committed generator),
    and the folder is no longer ignored as a whole."""
    corpus = BENCH / "corpus" / "robustness"
    manifest = json.loads((corpus / "MANIFEST.json").read_text(encoding="utf-8"))
    tracked = set(
        subprocess.run(["git", "ls-files", str(corpus)], cwd=REPO, capture_output=True, text=True)
        .stdout.split()
    )
    good = True
    for f in manifest["files"]:
        rel = str((corpus / f["name"]).relative_to(REPO))
        gen = f.get("generator")
        ok = rel in tracked or (gen and str((corpus / gen).relative_to(REPO)) in tracked)
        if not ok:
            print(f"  FAIL  {f['name']}: not committed")
            good = False
    probe = corpus / "a-new-file.pdf"
    ignored = subprocess.run(["git", "check-ignore", "-q", str(probe)], cwd=REPO).returncode == 0
    if ignored:
        print("  FAIL  .gitignore still ignores new files in corpus/robustness")
    print(f"  {'PASS' if good and not ignored else 'FAIL'}  robustness corpus committed ({len(manifest['files'])} files)")
    return good and not ignored


def check_plan_on_main() -> bool:
    return (
        subprocess.run(
            ["git", "cat-file", "-e", f"origin/main:{PLAN_DOC}"], cwd=REPO, capture_output=True
        ).returncode
        == 0
    )


def exit_outcome(results: dict[str, bool], pending: list[str]) -> int:
    """Failure outranks incompleteness. Never pass while anything is still pending."""
    if not all(results.values()):
        return FAIL
    return CANNOT_RUN if pending else PASS


def cmd_exit(args: argparse.Namespace) -> int:
    name = args.phase.lower()
    number = name[3:] if name.startswith("ta-") else ""
    if not number.isdigit() or int(number) not in EXIT_CRITERIA:
        print(f"unknown phase {args.phase!r}; use ta-0 to ta-{max(EXIT_CRITERIA)}", file=sys.stderr)
        return CANNOT_RUN
    spec = EXIT_CRITERIA[int(number)]
    print(f"=== exit criteria for {name.upper()} ===")
    commands = {"pr": cmd_pr, "output": cmd_output, "identical": cmd_identical, "stable": cmd_stable, "robustness": cmd_robustness}
    results: dict[str, bool] = {}
    for check in spec["checks"]:
        print(f"--- {check}")
        if check == "dry_run":
            results[check] = check_dry_run(args)
            continue
        if check == "regression_suite":
            results[check] = check_regression_suite()
            continue
        if check == "freeze":
            results[check] = check_freeze()
            continue
        if check == "gold_signoff":
            results[check] = check_gold_signoff()
            continue
        if check == "corpus_committed":
            results[check] = check_corpus_committed()
            continue
        if check == "plan_on_main":
            results[check] = check_plan_on_main()
            print(f"  {'PASS' if results[check] else 'FAIL'}  plan is on origin/main")
            continue
        sub = argparse.Namespace(binary=args.binary, only=None, compare_to=None, update_baseline=False, allow_dirty=False, runs=3, timeout=180.0)
        results[check] = commands[check](sub) == PASS
    outcome = exit_outcome(results, spec["pending"])
    print(f"=== {name.upper()} summary ===")
    for check, passed in results.items():
        print(f"  {'PASS' if passed else 'FAIL'}     {check}")
    for item in spec["pending"]:
        print(f"  PENDING  {item}: not automated yet")
    for item in spec["manual"]:
        print(f"  MANUAL   {item}")
    print(f"RESULT: {['PASS', 'FAIL', 'INCOMPLETE'][outcome]}" + (" (manual items above still need a person)" if outcome == PASS else ""))
    return outcome


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("pr", help="anything: fmt, clippy, tests, policy and gold checks")
    p.add_argument("--only", choices=("rust", "python"), help="run one half, as CI's jobs do")
    p.set_defaults(func=cmd_pr)

    def with_binary(name: str, help_text: str, func: Any) -> argparse.ArgumentParser:
        parser = sub.add_parser(name, help=help_text)
        parser.add_argument("--binary", type=Path, help="test this binary instead of building")
        parser.set_defaults(func=func)
        return parser

    p = with_binary("output", "code that can change output", cmd_output)
    p.add_argument("--compare-to", type=Path, help="earlier run folder (default: the latest)")
    p = with_binary("identical", "code that must not change output", cmd_identical)
    p.add_argument("--update-baseline", action="store_true", help="replace the baseline; writes to the repo")
    p.add_argument("--allow-dirty", action="store_true", help="allow --update-baseline with uncommitted engine sources")
    p = with_binary("stable", "parsing or ordering: repeat runs must match", cmd_stable)
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--timeout", type=float, default=180.0, help="seconds per file")
    p.add_argument(
        "--sample", type=int, default=None,
        help="check every Nth corpus PDF instead of all, for a quick CI run (MET-14)",
    )
    with_binary("robustness", "malformed-input handling", cmd_robustness)
    p = with_binary("exit", "a TA phase's exit criteria", cmd_exit)
    p.add_argument("phase", help="for example ta-1")
    return ap


def main() -> int:
    if shutil.which("git") is None:
        print("note: git not found; can't check that validating left files unchanged", file=sys.stderr)
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
