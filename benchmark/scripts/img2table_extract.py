#!/usr/bin/env python3
"""Run img2table on one PDF and print {page_index: [grid, ...]} as JSON.

img2table's current releases don't install on every Python the benchmarks use, so the
runners can call this helper with another interpreter: set IMG2TABLE_PYTHON to a Python
that has img2table and pandas installed. Digital PDFs only; no OCR.

  $IMG2TABLE_PYTHON benchmark/scripts/img2table_extract.py FILE.pdf
"""
from __future__ import annotations

import json
import sys


def extract(path: str) -> dict[int, list[list[list[str]]]]:
    from img2table.document import PDF

    out: dict[int, list] = {}
    for page, tables in PDF(src=path).extract_tables().items():
        grids = []
        for t in tables or []:
            df = t.df
            if df is None or df.empty:
                continue
            grids.append([["" if v is None or str(v) == "nan" else str(v) for v in row] for row in df.values.tolist()])
        if grids:
            out[int(page)] = grids
    return out


if __name__ == "__main__":
    json.dump(extract(sys.argv[1]), sys.stdout)
