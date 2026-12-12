#!/usr/bin/env python3
"""Per-document change report between two real-track structure results (MET-20).

Compares cell F1, shape, detection and predicted table count per doc, sorted by impact,
so an engine PR can show what it changed. Either side may be a structure results file
(`run_real_structure.py` output) or a freeze with `documents_auto` (such as g2.json).

  python3 benchmark/scripts/compare_structure_results.py --before OLD.json --after NEW.json [--markdown]

Exit 0 always: this reports changes, it doesn't judge them. Gates do that.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Optional

FIELDS = ("cell_f1", "shape", "det_f1", "n_pred")


def doc_values(path: Path) -> dict[str, dict[str, Any]]:
    """Per-doc values from either a structure results file or a freeze."""
    data = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    if data.get("documents_auto"):
        for d in data["documents_auto"]:
            out[d["id"]] = {
                "cell_f1": d.get("cell_f1"),
                "shape": d.get("shape_exact_rate"),
                "det_f1": d.get("det_f1"),
                "n_pred": d.get("n_pred"),
                "status": d.get("status", "ok"),
            }
        return out
    docs = (data.get("runs") or [{}])[0].get("documents") or data.get("documents") or []
    for d in docs:
        m = d.get("metrics") or {}
        out[d["id"]] = {
            "cell_f1": (m.get("cell") or {}).get("f1"),
            "shape": (m.get("structure") or {}).get("shape_exact_rate"),
            "det_f1": (m.get("detection_count") or {}).get("f1"),
            "n_pred": m.get("n_pred"),
            "status": d.get("status"),
        }
    return out


def _delta(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None:
        return None
    return b - a


def changes(before: dict[str, dict], after: dict[str, dict]) -> list[dict[str, Any]]:
    """Docs whose values differ, sorted by the size of the cell F1 change, then shape."""
    rows = []
    for doc_id in sorted(set(before) | set(after)):
        b, a = before.get(doc_id), after.get(doc_id)
        if b is None or a is None:
            rows.append({"id": doc_id, "note": "only in after" if b is None else "only in before", "impact": 9.0})
            continue
        if b.get("status") != a.get("status"):
            rows.append({"id": doc_id, "note": f"status {b.get('status')} -> {a.get('status')}", "impact": 9.0})
            continue
        if all(b.get(k) == a.get(k) for k in FIELDS):
            continue
        d_cell, d_shape = _delta(b.get("cell_f1"), a.get("cell_f1")), _delta(b.get("shape"), a.get("shape"))
        rows.append({
            "id": doc_id,
            "before": {k: b.get(k) for k in FIELDS},
            "after": {k: a.get(k) for k in FIELDS},
            "d_cell": d_cell,
            "d_shape": d_shape,
            "impact": abs(d_cell or 0) + 0.5 * abs(d_shape or 0) + (0.01 if b.get("n_pred") != a.get("n_pred") else 0),
        })
    rows.sort(key=lambda r: (-r["impact"], r["id"]))
    return rows


def _fmt(v: Any) -> str:
    if v is None:
        return "n/a"
    return f"{v:.3f}" if isinstance(v, float) else str(v)


def _fmt_delta(v: Optional[float]) -> str:
    return "" if v is None or abs(v) < 5e-4 else f"{v:+.3f}"


def render(rows: list[dict[str, Any]], markdown: bool) -> str:
    if not rows:
        return "No per-document changes."
    if markdown:
        lines = ["| Doc | Cell F1 | Δ cell | Shape | Δ shape | Det F1 | Tables |", "|---|--:|--:|--:|--:|--:|--:|"]
    else:
        lines = [f"{len(rows)} docs changed, largest first:"]
    for r in rows:
        if "note" in r:
            lines.append(f"| {r['id']} | {r['note']} | | | | | |" if markdown else f"  {r['id']}: {r['note']}")
            continue
        b, a = r["before"], r["after"]
        cell = f"{_fmt(b['cell_f1'])} → {_fmt(a['cell_f1'])}"
        shape = f"{_fmt(b['shape'])} → {_fmt(a['shape'])}"
        det = f"{_fmt(b['det_f1'])} → {_fmt(a['det_f1'])}"
        n = f"{_fmt(b['n_pred'])} → {_fmt(a['n_pred'])}"
        if markdown:
            lines.append(f"| {r['id']} | {cell} | {_fmt_delta(r['d_cell'])} | {shape} | {_fmt_delta(r['d_shape'])} | {det} | {n} |")
        else:
            lines.append(f"  {r['id']}: cell {cell} ({_fmt_delta(r['d_cell']) or '0'}), shape {shape}, det {det}, tables {n}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--before", type=Path, required=True, help="earlier results or freeze")
    ap.add_argument("--after", type=Path, required=True, help="later results")
    ap.add_argument("--markdown", action="store_true", help="a table to paste into a PR description")
    ap.add_argument("--json", type=Path, default=None, help="also write the rows as JSON")
    args = ap.parse_args()
    rows = changes(doc_values(args.before), doc_values(args.after))
    print(render(rows, args.markdown))
    if args.json:
        args.json.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
