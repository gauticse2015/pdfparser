#!/usr/bin/env python3
"""Default-output and all-page report (MET-18, MET-19). Report only; not a gate.

The scored suites run with `--no-stitch --page-tables`, so they never see what a user gets.
For each real-track doc this runs the CLI twice:

  default      extract --tables                      what users get: stitched, scrubbed
  page tables  extract --tables --no-stitch --page-tables   every table found, all pages

and reports per doc: page tables, default output tables, tables merged by stitching,
tables dropped by the scrub, whether output is in reading order, and the all-page count
per page with outlier pages. A doc that finds tables but outputs none is a failure.

  python3 benchmark/scripts/run_output_report.py [--binary PATH] [--out PATH] [--strict]
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

SCRIPTS = Path(__file__).resolve().parent
BENCH = SCRIPTS.parent
REPO = BENCH.parent
sys.path.insert(0, str(SCRIPTS))

from benchlib import find_binary, resolve_pdf  # noqa: E402
from env_record import environment_record  # noqa: E402

RT = BENCH / "real_track"
MANIFESTS = [RT / "manifests" / "real_structure_v0.json", RT / "manifests" / "detect_discipline_v1.json"]
OUT_DEFAULT = RT / "results" / "output_report_latest.json"
STITCHED = re.compile(r"stitched_pages=(\d+)")


def docs_from_manifests() -> list[dict]:
    seen: dict[str, dict] = {}
    for m in MANIFESTS:
        for d in json.loads(m.read_text(encoding="utf-8")).get("documents") or []:
            if isinstance(d, dict) and d.get("id") not in seen:
                seen[d["id"]] = d
    return list(seen.values())


def extract(binary: Path, pdf: Path, extra: list[str]) -> tuple[Optional[dict], Optional[str]]:
    cmd = [str(binary), "extract", "--format", "json", "--tables", "--table-preset", "auto", *extra, str(pdf)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=300, cwd=str(REPO))
    except subprocess.TimeoutExpired:
        return None, "timeout"
    if p.returncode != 0:
        return None, (p.stderr or "extract failed")[:300]
    try:
        return json.loads(p.stdout, strict=False), None
    except json.JSONDecodeError as e:
        return None, f"json: {e}"


def page_tables(payload: dict) -> list[dict]:
    tabs = [t for p in payload.get("pages") or [] for t in p.get("tables") or [] if isinstance(t, dict)]
    return tabs or [t for t in payload.get("tables") or [] if isinstance(t, dict)]


def reading_order_key(t: dict) -> tuple:
    bb = t.get("bbox") or {}
    # PDF space: larger y is higher on the page, so read top (largest y1) first.
    return (int(t.get("page", 0)), -round(float(bb.get("y1", 0)), 1), round(float(bb.get("x0", 0)), 1))


def stitched_pages(t: dict) -> int:
    for note in t.get("notes") or []:
        m = STITCHED.search(str(note))
        if m:
            return int(m.group(1))
    return 1


def outlier_pages(per_page: dict[int, int]) -> list[int]:
    """Pages with far more tables than is usual for the doc: over 3, and 3x the median."""
    counts = [c for c in per_page.values() if c > 0]
    if not counts:
        return []
    median = statistics.median(counts)
    return sorted(p for p, c in per_page.items() if c > 3 and c >= 3 * median)


def report_doc(binary: Path, doc: dict) -> dict[str, Any]:
    pdf = resolve_pdf(doc["pdf"])
    entry: dict[str, Any] = {"id": doc["id"], "pdf": doc["pdf"]}
    if not pdf.is_file():
        return {**entry, "status": "missing_pdf"}
    default, err = extract(binary, pdf, [])
    if default is None:
        return {**entry, "status": "extract_error", "error": err}
    paged, err = extract(binary, pdf, ["--no-stitch", "--page-tables"])
    if paged is None:
        return {**entry, "status": "extract_error", "error": err}

    out_tables = [t for t in default.get("tables") or [] if isinstance(t, dict)]
    n_page = int(default.get("page_table_count") or 0)
    n_out = int(default.get("table_count") if default.get("table_count") is not None else len(out_tables))
    merged = sum(stitched_pages(t) - 1 for t in out_tables)
    dropped = max(n_page - n_out - merged, 0)
    in_order = [reading_order_key(t) for t in out_tables] == sorted(reading_order_key(t) for t in out_tables)

    all_pages = page_tables(paged)
    per_page: dict[int, int] = {}
    for t in all_pages:
        per_page[int(t.get("page", 0))] = per_page.get(int(t.get("page", 0)), 0) + 1

    failures = []
    if n_page > 0 and n_out == 0:
        failures.append(f"lost_all: {n_page} page tables, 0 in default output")
    elif dropped:
        failures.append(f"dropped: {dropped} of {n_page} page tables removed by the scrub")
    if not in_order:
        failures.append("not_in_reading_order")
    return {
        **entry,
        "status": "ok",
        "page_tables": n_page,
        "default_output_tables": n_out,
        "logical_tables": len(default.get("logical_tables") or []),
        "merged_by_stitching": merged,
        "dropped_by_scrub": dropped,
        "in_reading_order": in_order,
        "all_pages": {
            "table_count": len(all_pages),
            "count_per_page": {str(p): c for p, c in sorted(per_page.items())},
            "outlier_pages": outlier_pages(per_page),
        },
        "failures": failures,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--binary", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--strict", action="store_true", help="exit 1 if any doc has a failure")
    args = ap.parse_args()
    binary = args.binary.expanduser() if args.binary else find_binary()
    if binary is None or not binary.is_file():
        print("missing pdfparser binary; build with cargo build --release -p pdfparser-cli", file=sys.stderr)
        return 2
    if args.limit is not None and args.out.resolve() == OUT_DEFAULT.resolve():
        print("--limit runs a partial report; pass --out so it can't replace the default results", file=sys.stderr)
        return 2

    docs = docs_from_manifests()[: args.limit]
    rows = []
    for doc in docs:
        r = report_doc(binary, doc)
        rows.append(r)
        if r.get("status") != "ok":
            print(f"  {r['id']}: {r.get('status')} {r.get('error') or ''}")
            continue
        flag = "; ".join(r["failures"]) or "ok"
        print(
            f"  {r['id']}: page={r['page_tables']} out={r['default_output_tables']} "
            f"merged={r['merged_by_stitching']} dropped={r['dropped_by_scrub']} "
            f"all_pages={r['all_pages']['table_count']} {flag}"
        )
    ok = [r for r in rows if r.get("status") == "ok"]
    failing = [r["id"] for r in rows if r.get("status") != "ok" or r.get("failures")]
    summary = {
        "n_docs": len(rows),
        "n_ok": len(ok),
        "page_tables": sum(r["page_tables"] for r in ok),
        "default_output_tables": sum(r["default_output_tables"] for r in ok),
        "merged_by_stitching": sum(r["merged_by_stitching"] for r in ok),
        "dropped_by_scrub": sum(r["dropped_by_scrub"] for r in ok),
        "n_lost_all": sum(1 for r in ok if any(f.startswith("lost_all") for f in r["failures"])),
        "n_not_in_reading_order": sum(1 for r in ok if not r["in_reading_order"]),
        "failing_ids": failing,
    }
    out = {
        "suite": "output_report",
        "version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "environment": environment_record(binary, "auto"),
        "note": "Report only (MET-18, MET-19); not a gate.",
        "summary": summary,
        "documents": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(
        f"wrote {args.out}: page tables {summary['page_tables']}, default output {summary['default_output_tables']}, "
        f"merged {summary['merged_by_stitching']}, dropped {summary['dropped_by_scrub']}, "
        f"lost all {summary['n_lost_all']}, failing {len(failing)}"
    )
    return 1 if args.strict and failing else 0


if __name__ == "__main__":
    sys.exit(main())
