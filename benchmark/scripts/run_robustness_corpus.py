#!/usr/bin/env python3
"""Run the robustness corpus and compare outcomes, time and memory with MANIFEST.json.

Every file must end the way the manifest says (ok or refused) within its time and
memory limits. A crash (panic, abort), a hang, a slow file or a file over its memory
limit fails --check (SEC-21). Limits come from the manifest's `limits` per group, and a
file may override them with `max_seconds` or `max_rss_mb`.

A file listed with `generator` is too large for git: it is built from that script the
first time it is needed (and checked against its SHA-256).

  python3 benchmark/scripts/run_robustness_corpus.py --binary target/release/pdfparser
  python3 benchmark/scripts/run_robustness_corpus.py --check     # exit 1 on any failure
  python3 benchmark/scripts/run_robustness_corpus.py --group stress --check

Exit: 0 ok, 1 a check failed (--check), 2 missing files or binary.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

BENCH = Path(__file__).resolve().parents[1]
REPO = BENCH.parent
CORPUS = BENCH / "corpus" / "robustness"
MANIFEST = CORPUS / "MANIFEST.json"
DEFAULT_BINARY = REPO / "target" / "release" / "pdfparser"

# The CLI's exit code for a handled error, and Rust's for a panic.
RC_REFUSED = 2
RC_PANIC = 101

OUTCOMES = ("ok", "refused", "panic", "abort", "hang", "other")
# Outcomes a committed file may have. Anything else is a defect (TA-3 exit).
ACCEPTABLE = ("ok", "refused")


def classify(returncode: Optional[int]) -> str:
    """Map a process result to an outcome. ``None`` means it hit the time limit."""
    if returncode is None:
        return "hang"
    if returncode == 0:
        return "ok"
    if returncode == RC_REFUSED:
        return "refused"
    if returncode == RC_PANIC:
        return "panic"
    if returncode in (-signal.SIGABRT, -signal.SIGSEGV, -signal.SIGBUS):
        return "abort"
    return "other"


@dataclass
class Result:
    outcome: str
    seconds: float
    rss_mb: float


def rss_mb(ru_maxrss: int) -> float:
    """ru_maxrss is bytes on macOS and KiB on Linux."""
    return ru_maxrss / (1 << 20) if sys.platform == "darwin" else ru_maxrss / 1024


def run_one(binary: Path, pdf: Path, timeout: float) -> Result:
    cmd = [str(binary), "extract", "--tables", "--format", "json", str(pdf)]
    start = time.perf_counter()
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    while True:
        pid, status, usage = os.wait4(proc.pid, os.WNOHANG)
        elapsed = time.perf_counter() - start
        if pid:
            code = os.waitstatus_to_exitcode(status)
            proc.returncode = code
            return Result(classify(code), elapsed, rss_mb(usage.ru_maxrss))
        if elapsed > timeout:
            proc.kill()
            _, _, usage = os.wait4(proc.pid, 0)
            return Result(classify(None), elapsed, rss_mb(usage.ru_maxrss))
        time.sleep(0.005)


def differences(expected: dict[str, str], actual: dict[str, str]) -> list[str]:
    return [
        f"{name}: expected {expected.get(name)}, got {actual[name]}"
        for name in sorted(actual)
        if expected.get(name) != actual[name]
    ]


def limit_failures(files: dict[str, dict], limits: dict, results: dict[str, Result]) -> list[str]:
    """Files over their time or memory limit."""
    out = []
    for name, r in sorted(results.items()):
        f = files[name]
        max_s = f.get("max_seconds", limits["seconds"])
        max_mb = f.get("max_rss_mb", limits["rss_mb"])
        if r.outcome != "hang" and r.seconds > max_s:
            out.append(f"{name}: {r.seconds:.2f} s, limit {max_s} s")
        if r.rss_mb > max_mb:
            out.append(f"{name}: {r.rss_mb:.0f} MB peak, limit {max_mb} MB")
    return out


def unacceptable(results: dict[str, Result]) -> list[str]:
    return [f"{n}: {r.outcome}" for n, r in sorted(results.items()) if r.outcome not in ACCEPTABLE]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_generated(entry: dict) -> Optional[str]:
    """Build a generated file if it's missing. Returns an error message, or None."""
    path = CORPUS / entry["name"]
    if path.is_file() or "generator" not in entry:
        return None
    script = CORPUS / entry["generator"]
    r = subprocess.run([sys.executable, str(script), str(path)], capture_output=True, text=True)
    if r.returncode != 0:
        return f"{entry['name']}: generator failed: {r.stderr.strip()[-200:]}"
    if sha256(path) != entry["sha256"]:
        path.unlink()
        return f"{entry['name']}: generated file doesn't match its SHA-256"
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--binary", type=Path, default=DEFAULT_BINARY)
    ap.add_argument("--timeout", type=float, default=None, help="seconds per file")
    ap.add_argument("--group", choices=("default", "stress"), default="default")
    ap.add_argument("--check", action="store_true", help="exit 1 on any failure")
    ap.add_argument("--json", type=Path, help="also write per-file results here")
    args = ap.parse_args()

    if not args.binary.is_file():
        print(f"missing binary: {args.binary}", file=sys.stderr)
        return 2
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    files = {f["name"]: f for f in manifest["files"] if f["group"] == args.group}
    for entry in files.values():
        err = ensure_generated(entry)
        if err:
            print(err, file=sys.stderr)
            return 2
    missing = sorted(n for n in files if not (CORPUS / n).is_file())
    if missing:
        print(
            f"{len(missing)} of {len(files)} PDFs are missing. First: {missing[0]}",
            file=sys.stderr,
        )
        return 2

    limits = manifest["limits"][args.group]
    timeout = args.timeout or manifest["timeout_seconds"][args.group]
    results = {n: run_one(args.binary, CORPUS / n, timeout) for n in sorted(files)}
    actual = {n: r.outcome for n, r in results.items()}
    counts = collections.Counter(actual.values())
    print(f"group={args.group} files={len(results)} timeout={timeout:g}s "
          f"limits={limits['seconds']}s/{limits['rss_mb']}MB")
    print("  " + "  ".join(f"{o}={counts.get(o, 0)}" for o in OUTCOMES))
    slowest = max(results.items(), key=lambda kv: kv[1].seconds)
    biggest = max(results.items(), key=lambda kv: kv[1].rss_mb)
    print(f"  slowest {slowest[0]} {slowest[1].seconds:.2f} s; "
          f"largest {biggest[0]} {biggest[1].rss_mb:.0f} MB")
    for name, r in results.items():
        if r.outcome != "ok":
            print(f"  {r.outcome:8} {name}")
    if args.json:
        args.json.write_text(json.dumps(
            {n: {"outcome": r.outcome, "seconds": round(r.seconds, 3), "rss_mb": round(r.rss_mb, 1)}
             for n, r in results.items()}, indent=1) + "\n")

    problems = (
        differences({n: f["baseline"] for n, f in files.items()}, actual)
        + unacceptable(results)
        + limit_failures(files, limits, results)
    )
    if problems:
        print(f"{len(problems)} problem(s):")
        for p in problems:
            print(f"  {p}")
    else:
        print("all outcomes match the manifest; no crash, hang, or file over its limits")
    return 1 if args.check and problems else 0


if __name__ == "__main__":
    sys.exit(main())
