#!/usr/bin/env python3
"""Check structure goldens against the text in their PDFs. Uses pdfplumber, no engine code.

Finds what a gold invents or leaves out:

  - a token that isn't on the page
  - a character used more often than the page has it (invented zeros, for example)
  - placeholder text in a cell
  - a bbox that is invalid or outside the page
  - page text inside a table's bbox that the gold doesn't contain
  - a row whose text doesn't fit on the PDF's text lines

A gold declares intended differences with `known_omissions` or `row_line_exceptions`,
each with a reason. Rules: benchmark/real_track/GOLD_POLICY.md.

Needs pdfplumber: pip install -r benchmark/requirements-validate.txt

Exit: 0 clean, 1 problems found, 2 can't run.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Optional

BENCH = Path(__file__).resolve().parents[1]
REPO = BENCH.parent
RT = BENCH / "real_track"
MANIFEST = RT / "manifests" / "real_structure_v0.json"

PLACEHOLDER = re.compile(r"\[[^\]]*(nested|table|todo|expected_tables)[^\]]*\]|\bTODO\b", re.IGNORECASE)
# A chars' vertical position differs a little within one printed line.
LINE_TOLERANCE = 2.5
# A wrapped row can span several printed lines.
MAX_LINES_PER_ROW = 14


def squeeze(text: Any) -> str:
    return re.sub(r"\s+", "", str(text or ""))


def table_cells(table: dict) -> list[list[Any]]:
    return table.get("cells") or []


def gold_chars(tables: Iterable[dict]) -> Counter:
    total: Counter = Counter()
    for table in tables:
        for row in table_cells(table):
            for cell in row:
                total.update(squeeze(cell))
    return total


def page_chars(chars: list[dict]) -> Counter:
    """Characters on the page, with ligatures such as U+FB01 expanded to match typed text."""
    total: Counter = Counter()
    for c in chars:
        if c["text"].strip():
            total.update(squeeze(unicodedata.normalize("NFKC", c["text"])))
    return total


def text_lines(chars: list[dict]) -> list[str]:
    """The page's printed lines, top to bottom, with characters in x order."""
    lines: list[dict] = []
    for c in sorted((c for c in chars if c["text"].strip()), key=lambda c: c["top"]):
        for line in lines:
            if abs(line["top"] - c["top"]) < LINE_TOLERANCE:
                line["chars"].append(c)
                break
        else:
            lines.append({"top": c["top"], "chars": [c]})
    lines.sort(key=lambda line: line["top"])
    return ["".join(c["text"] for c in sorted(line["chars"], key=lambda c: c["x0"])) for line in lines]


def token_errors(table: dict, page_text: str) -> list[str]:
    errors = []
    for r, row in enumerate(table_cells(table)):
        for c, cell in enumerate(row):
            for token in str(cell or "").split():
                if squeeze(token) not in page_text:
                    errors.append(f"cell[{r}][{c}]: token {token!r} isn't on the page")
    return errors


def placeholder_errors(table: dict) -> list[str]:
    return [
        f"cell[{r}][{c}]: placeholder text {str(cell)[:50]!r}"
        for r, row in enumerate(table_cells(table))
        for c, cell in enumerate(row)
        if PLACEHOLDER.search(str(cell or ""))
    ]


def bbox_errors(table: dict, width: float, height: float, slack: float = 1.0) -> list[str]:
    box = table.get("bbox")
    if not box:
        return ["no bbox"]
    if not (box["x0"] < box["x1"] and box["y0"] < box["y1"]):
        return [f"invalid bbox {box}"]
    if box["x0"] < -slack or box["y0"] < -slack or box["x1"] > width + slack or box["y1"] > height + slack:
        return [f"bbox {box} is outside the page ({width}x{height})"]
    return []


def chars_in_bbox(chars: list[dict], box: dict, height: float) -> list[dict]:
    """Characters whose centre is inside a bbox. Gold bboxes have y measured from the page bottom."""
    top, bottom = height - box["y1"], height - box["y0"]
    return [
        c
        for c in chars
        if box["x0"] <= (c["x0"] + c["x1"]) / 2 <= box["x1"] and top <= (c["top"] + c["bottom"]) / 2 <= bottom
    ]


def omission_errors(tables: list[dict], chars: list[dict], height: float) -> list[str]:
    """Page text inside the tables' bboxes that no gold table on this page contains."""
    inside: dict[int, dict] = {}
    for table in tables:
        if table.get("bbox"):
            inside.update((id(c), c) for c in chars_in_bbox(chars, table["bbox"], height))
    missing = page_chars(list(inside.values())) - gold_chars(tables)
    for table in tables:
        missing -= Counter((table.get("known_omissions") or {}).get("chars", {}))
    if not missing:
        return []
    sample = "".join(ch * n for ch, n in missing.most_common(30))[:60]
    return [f"{sum(missing.values())} page characters inside the bbox aren't in the gold: {sample!r}"]


def is_subsequence(needle: str, text: str) -> bool:
    remaining = iter(text)
    return all(ch in remaining for ch in needle)


def smallest_fit(want: Counter, counts: list[Counter], first: int) -> Optional[tuple[int, int]]:
    """The tightest run of lines from `first` onward holding these characters: (start, size)."""
    for size in range(1, MAX_LINES_PER_ROW + 1):
        for start in range(first, len(counts)):
            window: Counter = Counter()
            for line in counts[start : start + size]:
                window += line
            if not want - window:
                return start, size
    return None


def row_line_errors(table: dict, lines: list[str]) -> list[str]:
    """Rows must fit on the PDF's lines, in order, and in x order when on a single line.

    Dots and footnote marks may sit between a row's characters, so x order is a subsequence test.
    """
    allowed = {int(r) for r in (table.get("row_line_exceptions") or {}).get("rows", [])}
    counts = [Counter(line) for line in lines]
    errors = []
    position = 0
    for r, row in enumerate(table_cells(table)):
        text = squeeze("".join(str(c or "") for c in row))
        if r in allowed or not text:
            continue
        fit = smallest_fit(Counter(text), counts, position)
        if fit is None:
            errors.append(f"row {r}: text doesn't fit on consecutive PDF lines, in row order")
            continue
        position, size = fit
        if size == 1 and not is_subsequence(text, lines[position]):
            errors.append(f"row {r}: cells aren't in the same left-to-right order as the PDF line")
    return errors


def check_page(tables: list[dict], chars: list[dict], width: float, height: float, page_text: str) -> list[str]:
    """All content problems for the gold tables on one page."""
    errors: list[str] = []
    all_text = page_text + "".join(c["text"] for c in chars)
    for i, table in enumerate(tables):
        prefix = f"table {i}: "
        errors += [prefix + e for e in token_errors(table, all_text)]
        errors += [prefix + e for e in placeholder_errors(table)]
        errors += [prefix + e for e in bbox_errors(table, width, height)]
    invented = gold_chars(tables) - page_chars(chars)
    if invented:
        errors.append(
            f"{sum(invented.values())} characters used more often than the page has them: {dict(invented.most_common(8))}"
        )
    errors += omission_errors(tables, chars, height)
    lines = text_lines(chars)
    for i, table in enumerate(tables):
        errors += [f"table {i}: " + e for e in row_line_errors(table, lines)]
    return errors


def resolve(path: str) -> Path:
    for base in (REPO, BENCH):
        if (base / path).is_file():
            return base / path
    return REPO / path


def check_gold(gold: dict, pdf_path: Path, pdfplumber: Any) -> list[str]:
    by_page: dict[int, list[dict]] = {}
    for table in gold.get("expected_tables") or []:
        by_page.setdefault(int(table.get("page", 0)), []).append(table)
    errors: list[str] = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for number, tables in sorted(by_page.items()):
            page = pdf.pages[number]
            page_text = squeeze(page.extract_text() or "")
            errors += [f"page {number}: {e}" for e in check_page(tables, page.chars, float(page.width), float(page.height), page_text)]
    return errors


def load_pdfplumber() -> Optional[Any]:
    try:
        import pdfplumber
    except ImportError:
        return None
    return pdfplumber


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--doc", help="check one document id")
    args = ap.parse_args()
    pdfplumber = load_pdfplumber()
    if pdfplumber is None:
        print("pdfplumber is missing: pip install -r benchmark/requirements-validate.txt", file=sys.stderr)
        return 2
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    n_docs = n_problems = 0
    for doc in manifest["documents"]:
        if args.doc and doc["id"] != args.doc:
            continue
        gold_path = RT / (doc.get("gold_path") or f"gold/{doc['id']}.json")
        gold = json.loads(gold_path.read_text(encoding="utf-8"))
        errors = check_gold(gold, resolve(doc["pdf"]), pdfplumber)
        n_docs += 1
        n_problems += len(errors)
        for error in errors:
            print(f"ERR {doc['id']}: {error}")
    print(f"gold_content_check: {n_docs} docs, {n_problems} problems")
    return 1 if n_problems else 0


if __name__ == "__main__":
    sys.exit(main())
