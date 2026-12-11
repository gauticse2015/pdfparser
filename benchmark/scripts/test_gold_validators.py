#!/usr/bin/env python3
"""Each gold rule must reject a deliberately broken gold.

Run: python3 benchmark/scripts/test_gold_validators.py
Needs pdfplumber for the content checks, as gold_content_check.py does.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
BENCH = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

import gold_content_check as content  # noqa: E402
import validate_structure_gold as schema  # noqa: E402

failed = 0
passed = 0


def check(name: str, cond: bool, detail: object = "") -> None:
    global failed, passed
    if cond:
        passed += 1
    else:
        failed += 1
        print(f"FAIL {name}: {detail}")


def good_gold() -> dict:
    return {
        "id": "doc",
        "track": "real_structure",
        "status": "ai_reviewed",
        "expected_table_count": 1,
        "provenance": {
            "reviewer": "someone",
            "method": "pdf_visual",
            "reviewed_at": "2026-12-10",
            "draft_tools": ["camelot"],
            "scope": "rendered page",
            "human_signoff": None,
        },
        "expected_tables": [
            {
                "page": 0,
                "rows": 2,
                "cols": 2,
                "cells": [["a", "b"], ["c", "d"]],
                "bbox": {"x0": 1, "y0": 1, "x1": 50, "y1": 50},
            }
        ],
    }


def rejects(name: str, change) -> None:
    gold = good_gold()
    change(gold)
    errors = schema.gold_errors(gold)
    check(name, bool(errors), "accepted")


check("a good gold passes", schema.gold_errors(good_gold()) == [], schema.gold_errors(good_gold()))

# VAL-2: structure
rejects("wrong rows", lambda g: g["expected_tables"][0].update(rows=3))
rejects("wrong cols", lambda g: g["expected_tables"][0].update(cols=3))
rejects("jagged rows", lambda g: g["expected_tables"][0].update(cells=[["a", "b"], ["c"]]))
rejects("count disagrees with tables", lambda g: g.update(expected_table_count=2))
rejects("inverted bbox", lambda g: g["expected_tables"][0].update(bbox={"x0": 50, "y0": 1, "x1": 1, "y1": 50}))
rejects("missing track", lambda g: g.pop("track"))
rejects("unknown track", lambda g: g.update(track="smoke"))
rejects("missing cells", lambda g: g["expected_tables"][0].pop("cells"))
rejects("omission without a reason", lambda g: g["expected_tables"][0].update(known_omissions={"chars": {".": 1}}))

# VAL-2: status is an allow-list, so a draft status can't slip through
for status in ("reviewed", "draft", "peer_consensus_draft", None):
    rejects(f"status {status}", lambda g, s=status: g.update(status=s))

# Provenance: no claim of a human review without a named sign-off
rejects("missing provenance", lambda g: g.pop("provenance"))
rejects("human_reviewed without sign-off", lambda g: g.update(status="human_reviewed"))
rejects("sign-off without human_reviewed", lambda g: g["provenance"].update(human_signoff={"by": "x", "at": "y"}))
rejects("unknown method", lambda g: g["provenance"].update(method="guess"))
signed = good_gold()
signed["status"] = "human_reviewed"
signed["provenance"]["human_signoff"] = {"by": "A Person", "at": "2026-12-11"}
check("a signed-off gold passes", schema.gold_errors(signed) == [], schema.gold_errors(signed))

# VAL-6: auto-promotion
rejects("auto-promoted builder", lambda g: g.update(builder="peer + automated_promote_phase2"))

# GLD-17: zero-table goldens explain themselves
zero = good_gold()
zero.update(expected_table_count=0, expected_tables=[])
check("zero tables need a reason", bool(schema.gold_errors(zero)))
zero["zero_table_reason"] = "Cover page"
check("zero tables with a reason pass", schema.gold_errors(zero) == [], schema.gold_errors(zero))

# VAL-4: duplicates
check("duplicate PDF is rejected", bool(schema.duplicate_errors([("a", b"x"), ("b", b"x")])))
check("different PDFs pass", schema.duplicate_errors([("a", b"x"), ("b", b"y")]) == [])

# VAL-5: independence
check("draft tool is flagged", schema.not_independent(good_gold()) == ["camelot"])

# The real manifests and goldens pass
errors, _ = schema.all_errors()
check("committed goldens are clean", errors == [], errors[:5])

# ---- VAL-3: content, against a real page
pdfplumber = content.load_pdfplumber()
if pdfplumber is None:
    print("pdfplumber is missing: pip install -r benchmark/requirements-validate.txt")
    sys.exit(2)

doc_id = "31_real_background_checks"
pdf_path = BENCH / "corpus" / "real" / f"{doc_id}.pdf"
gold = json.loads((BENCH / "real_track" / "gold" / f"{doc_id}.json").read_text(encoding="utf-8"))
with pdfplumber.open(str(pdf_path)) as pdf:
    page = pdf.pages[0]
    chars = list(page.chars)
    width, height = float(page.width), float(page.height)
    page_text = content.squeeze(page.extract_text() or "")


def page_errors(tables: list[dict]) -> list[str]:
    return content.check_page(tables, chars, width, height, page_text)


check("the corrected gold is clean", page_errors(gold["expected_tables"]) == [], page_errors(gold["expected_tables"])[:3])


def broken(change) -> list[dict]:
    tables = copy.deepcopy(gold["expected_tables"])
    change(tables[0])
    return tables


def expect_error(name: str, change, text: str) -> None:
    errors = page_errors(broken(change))
    check(name, any(text in e for e in errors), errors[:3])


expect_error("wrong total is caught", lambda t: t["cells"][-1].__setitem__(24, "2,236,547"), "isn't on the page")
expect_error("placeholder is caught", lambda t: t["cells"][2].__setitem__(0, "[nested table]"), "placeholder")
expect_error("bbox outside the page is caught", lambda t: t["bbox"].update(x1=5000), "outside the page")
expect_error("missing bbox is caught", lambda t: t.pop("bbox"), "no bbox")


def invent_zeros(table: dict) -> None:
    # The errors found in the original gold: a zero in every blank Rentals cell.
    for row in table["cells"][2:-1]:
        row[16] = row[17] = "0"


expect_error("invented zeros are caught", invent_zeros, "more often than the page")
expect_error("a dropped value is caught", lambda t: t["cells"][2].__setitem__(1, ""), "aren't in the gold")


def swap_rows(table: dict) -> None:
    cells = table["cells"]
    cells[2], cells[-2] = cells[-2], cells[2]


def swap_columns(table: dict) -> None:
    row = table["cells"][2]
    row[1], row[2] = row[2], row[1]


expect_error("rows out of order are caught", swap_rows, "fit on consecutive")
expect_error("swapped columns are caught", swap_columns, "left-to-right")

allowed = broken(lambda t: t["cells"][2].__setitem__(1, ""))
allowed[0]["known_omissions"] = {"chars": dict.fromkeys("18,870", 1) | {"8": 2}, "reason": "test"}
check("a declared omission passes", not any("aren't in the gold" in e for e in page_errors(allowed)), page_errors(allowed)[:2])

print(f"test_gold_validators: {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
