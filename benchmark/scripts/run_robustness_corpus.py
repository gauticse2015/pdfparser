#!/usr/bin/env python3
"""Run the robustness corpus and compare outcomes with MANIFEST.json.

The PDFs are local only until their fixes land (see corpus/robustness/README.md),
so a fresh clone may have none of them. Missing files exit 2, not 0.

  python3 benchmark/scripts/run_robustness_corpus.py --binary target/release/pdfparser
  python3 benchmark/scripts/run_robustness_corpus.py --check     # exit 1 on any change
  python3 benchmark/scripts/run_robustness_corpus.py --group stress --timeout 20

Exit: 0 ok, 1 outcome differs from the manifest (--check), 2 missing files or binary.
"""
from __future__ import annotations

import argparse
import collections
import json
import signal
import subprocess
import sys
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


def run_one(binary: Path, pdf: Path, timeout: float) -> str:
    cmd = [str(binary), "extract", "--tables", "--format", "json", str(pdf)]
    try:
        p = subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return classify(None)
    return classify(p.returncode)


def differences(expected: dict[str, str], actual: dict[str, str]) -> list[str]:
    return [
        f"{name}: expected {expected.get(name)}, got {actual[name]}"
        for name in sorted(actual)
        if expected.get(name) != actual[name]
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--binary", type=Path, default=DEFAULT_BINARY)
    ap.add_argument("--timeout", type=float, default=None, help="seconds per file")
    ap.add_argument("--group", choices=("default", "stress"), default="default")
    ap.add_argument("--check", action="store_true", help="exit 1 if outcomes change")
    args = ap.parse_args()

    if not args.binary.is_file():
        print(f"missing binary: {args.binary}", file=sys.stderr)
        return 2
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    files = {f["name"]: f for f in manifest["files"] if f["group"] == args.group}
    missing = sorted(n for n in files if not (CORPUS / n).is_file())
    if missing:
        print(
            f"{len(missing)} of {len(files)} PDFs are missing (local-only corpus; "
            f"see {CORPUS / 'README.md'}). First: {missing[0]}",
            file=sys.stderr,
        )
        return 2

    timeout = args.timeout or manifest["timeout_seconds"][args.group]
    actual = {n: run_one(args.binary, CORPUS / n, timeout) for n in sorted(files)}
    counts = collections.Counter(actual.values())
    print(f"group={args.group} files={len(actual)} timeout={timeout:g}s")
    print("  " + "  ".join(f"{o}={counts.get(o, 0)}" for o in OUTCOMES))
    for name, outcome in actual.items():
        if outcome != "ok":
            print(f"  {outcome:8} {name}")

    diffs = differences({n: f["baseline"] for n, f in files.items()}, actual)
    if diffs:
        print(f"{len(diffs)} outcome(s) differ from the manifest baseline:")
        for d in diffs:
            print(f"  {d}")
    else:
        print("all outcomes match the manifest baseline")
    return 1 if args.check and diffs else 0


if __name__ == "__main__":
    sys.exit(main())
