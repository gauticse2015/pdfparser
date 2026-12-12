#!/usr/bin/env python3
"""Write a baseline freeze from one live run of every owned suite (BASE-1).

Runs `validate.py output` (structure, discipline, FP strict, latency), the synthetic
accuracy `regression` suite and the default-output report on one binary, then writes a
freeze with per-doc values, suite summaries and the environment record. Refuses to write
a baseline from uncommitted engine sources.

  python3 benchmark/scripts/write_freeze.py --out benchmark/real_track/freezes/g4_baseline.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
BENCH = SCRIPTS.parent
REPO = BENCH.parent
sys.path.insert(0, str(SCRIPTS))

from env_record import environment_record  # noqa: E402
from metriclib.tables import SCORER_VERSION  # noqa: E402

VALIDATE_DIR = REPO / "target" / "validate"


def run(cmd: list[str]) -> None:
    print("$ " + " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=REPO, check=True)


def latest(pattern: str) -> Path:
    runs = sorted(VALIDATE_DIR.glob(pattern))
    if not runs:
        raise SystemExit(f"no run matching {pattern}")
    return runs[-1]


def structure_docs(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for d in data["runs"][0]["documents"]:
        m = d.get("metrics") or {}
        cell = m.get("cell") or {}
        out.append({
            "id": d["id"],
            "status": d.get("status"),
            "cell_f1": cell.get("f1"),
            "cell_f1_row_tolerant": (cell.get("row_tolerant") or {}).get("f1"),
            "shape_exact_rate": (m.get("structure") or {}).get("shape_exact_rate"),
            "det_f1": (m.get("detection_count") or {}).get("f1"),
            "det_iou_f1": (m.get("detection_iou") or {}).get("f1"),
            "n_pred": m.get("n_pred"),
            "n_exp": m.get("n_exp"),
            "missed_cells": cell.get("missed_cells"),
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--binary", type=Path, default=REPO / "target" / "release" / "pdfparser")
    ap.add_argument("--allow-dirty", action="store_true", help="allow uncommitted engine sources (not for a baseline)")
    args = ap.parse_args()

    env = environment_record(args.binary, "auto")
    if env["engine_sources_dirty"] and not args.allow_dirty:
        print("refusing: engine sources have uncommitted changes; a baseline must come from a commit", file=sys.stderr)
        return 2

    py = sys.executable
    # The gates at the end of `output` may fail here: a new baseline is what sets their
    # floors. The suites themselves must all have produced results.
    print("$ validate.py output", flush=True)
    subprocess.run([py, str(SCRIPTS / "validate.py"), "output", "--binary", str(args.binary)], cwd=REPO)
    out_dir = latest("*-output")
    for name in ("structure.json", "discipline.json", "fp_strict.json", "latency.json", "env.json"):
        if not (out_dir / name).is_file():
            print(f"refusing: {out_dir.name} has no {name}; a suite failed to run", file=sys.stderr)
            return 1
    with tempfile.TemporaryDirectory() as td:
        report = Path(td) / "output_report.json"
        run([py, str(SCRIPTS / "run_output_report.py"), "--binary", str(args.binary), "--out", str(report)])
        output_report = json.loads(report.read_text(encoding="utf-8"))
    # The accuracy runner writes into benchmark/results; keep that out of the repo.
    tag = "freeze_tmp"
    run([py, str(SCRIPTS / "run_accuracy_benchmark.py"), "--suite", "regression", "--libs", "pdfparser", "--tag", tag])
    acc_path = BENCH / "results" / f"accuracy_results_{tag}.json"
    accuracy = json.loads(acc_path.read_text(encoding="utf-8"))
    for f in (BENCH / "results").glob(f"*_{tag}.*"):
        f.unlink()
    for f in (REPO / "docs").glob(f"*{tag}*"):
        f.unlink()

    structure = json.loads((out_dir / "structure.json").read_text(encoding="utf-8"))
    discipline = json.loads((out_dir / "discipline.json").read_text(encoding="utf-8"))
    fp = json.loads((out_dir / "fp_strict.json").read_text(encoding="utf-8"))
    latency = json.loads((out_dir / "latency.json").read_text(encoding="utf-8"))
    docs = structure_docs(out_dir / "structure.json")

    freeze = {
        "schema": "pdfparser_freeze_v2",
        "id": args.out.stem,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "environment": env,
        "scorer_version": SCORER_VERSION,
        "source_run": out_dir.name,
        "policy": "TA-2 baseline (BASE-1): corrected goldens, honest scorer; ICDAR is not a gate.",
        "summaries": {
            "real_structure": structure["summary"],
            "detect_discipline": discipline["summary"],
            "fp_strict": fp["summary"],
            "latency_fast": latency["summary"],
            "accuracy_regression_pdfparser": accuracy["summary"]["pdfparser"],
            "default_output": output_report["summary"],
        },
        "documents": docs,
        "discipline_documents": [
            {k: d.get(k) for k in ("id", "status", "n_pred", "n_exp", "exact", "over", "under")}
            for d in discipline["documents"]
        ],
        "default_output_documents": [
            {k: d.get(k) for k in ("id", "page_tables", "default_output_tables", "merged_by_stitching", "dropped_by_scrub", "failures")}
            for d in output_report["documents"]
        ],
    }
    args.out.write_text(json.dumps(freeze, indent=2) + "\n", encoding="utf-8")
    s = structure["summary"]
    print(f"wrote {args.out}: mean cell {s['mean_cell_f1']:.4f}, micro cell {s['micro_cell_f1']:.4f}, "
          f"mean shape {s['mean_shape_exact_rate']:.4f}, mean det {s['mean_det_count_f1']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
