#!/usr/bin/env python3
"""Write an HTML page for checking goldens by eye: page image, bbox overlay, and grid.

Output goes under target/, never into the repo.

  python3 benchmark/scripts/gold_review_sheet.py
  python3 benchmark/scripts/gold_review_sheet.py --doc 31_real_background_checks

Needs pdfplumber: pip install -r benchmark/requirements-validate.txt
"""
from __future__ import annotations

import argparse
import base64
import html
import io
import json
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
REPO = BENCH.parent
RT = BENCH / "real_track"
DEFAULT_OUT = REPO / "target" / "gold-review" / "index.html"
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gold_content_check import load_pdfplumber, resolve  # noqa: E402

STYLE = """
body { font: 14px system-ui, sans-serif; margin: 16px; color: #222; background: #fff; }
section { border-top: 2px solid #888; margin-top: 28px; padding-top: 8px; }
.pair { display: flex; gap: 16px; align-items: flex-start; flex-wrap: wrap; }
.page img { border: 1px solid #ccc; max-width: 100%; }
.grid { overflow: auto; max-height: 1000px; flex: 1; min-width: 320px; }
table { border-collapse: collapse; font-size: 12px; }
td, th { border: 1px solid #bbb; padding: 2px 5px; white-space: pre-wrap; }
td.blank { background: #f2f2f2; }
.meta { color: #555; }
.question { background: #fff3cd; padding: 6px 10px; }
"""


def page_image(page, tables: list[dict], resolution: int) -> str:
    image = page.to_image(resolution=resolution)
    height = float(page.height)
    for table in tables:
        box = table.get("bbox")
        if box:
            rect = (box["x0"], height - box["y1"], box["x1"], height - box["y0"])
            image.draw_rect(rect, fill=(255, 0, 0, 20), stroke=(255, 0, 0), stroke_width=2)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def grid_html(table: dict) -> str:
    rows = []
    for r, row in enumerate(table.get("cells") or []):
        cells = "".join(
            f'<td class="blank"></td>' if str(c or "") == "" else f"<td>{html.escape(str(c))}</td>" for c in row
        )
        rows.append(f"<tr><th>{r}</th>{cells}</tr>")
    return f"<table>{''.join(rows)}</table>"


def doc_section(doc: dict, gold: dict, pdf, resolution: int) -> str:
    tables = gold.get("expected_tables") or []
    number = int(tables[0].get("page", 0)) if tables else 0
    provenance = gold.get("provenance") or {}
    parts = [
        f'<section id="{html.escape(doc["id"])}"><h2>{html.escape(doc["id"])}</h2>',
        f'<p class="meta">page {number} (0-based), {gold.get("expected_table_count")} tables; status {html.escape(str(gold.get("status")))}; human sign-off: {html.escape(str(provenance.get("human_signoff")))}</p>',
    ]
    if gold.get("zero_table_reason"):
        parts.append(f"<p>Zero tables: {html.escape(gold['zero_table_reason'])}</p>")
    if gold.get("open_question"):
        parts.append(f'<p class="question">Question: {html.escape(gold["open_question"])}</p>')
    grids = "".join(f"<h3>Table {i}: {t.get('rows')}x{t.get('cols')}</h3>{grid_html(t)}" for i, t in enumerate(tables))
    image = page_image(pdf.pages[number], tables, resolution)
    parts.append(f'<div class="pair"><div class="page"><img alt="page {number}" src="data:image/png;base64,{image}"></div><div class="grid">{grids}</div></div></section>')
    return "".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--doc", help="one document id")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--resolution", type=int, default=110)
    args = ap.parse_args()
    pdfplumber = load_pdfplumber()
    if pdfplumber is None:
        print("pdfplumber is missing: pip install -r benchmark/requirements-validate.txt", file=sys.stderr)
        return 2
    manifest = json.loads((RT / "manifests" / "real_structure_v0.json").read_text(encoding="utf-8"))
    docs = [d for d in manifest["documents"] if not args.doc or d["id"] == args.doc]
    sections = []
    for doc in docs:
        gold = json.loads((RT / doc["gold_path"]).read_text(encoding="utf-8"))
        with pdfplumber.open(str(resolve(doc["pdf"]))) as pdf:
            sections.append(doc_section(doc, gold, pdf, args.resolution))
    links = " | ".join(f'<a href="#{html.escape(d["id"])}">{html.escape(d["id"])}</a>' for d in docs)
    page = f"<!doctype html><html><head><meta charset='utf-8'><title>Gold review</title><style>{STYLE}</style></head><body><h1>Gold review</h1><p>{links}</p>{''.join(sections)}</body></html>"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding="utf-8")
    print(f"wrote {args.out} ({len(docs)} documents)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
