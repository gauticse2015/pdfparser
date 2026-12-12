#!/usr/bin/env python3
"""Refuse ICDAR-2013 competition PDFs/gold in benchmark corpus paths.

Policy: ICDAR is external competitive-only. Never copy into corpus, real_track,
ground_truth or results used by CI/regression. See docs/design-table-engine-v2.md.

Report files that only hold ICDAR *metrics* (benchmark/results/*icdar*.json and .md,
camelot_icdar_headtohead.json) may stay: they name documents but contain no PDF or
gold content (decided 2026-12-11, CHK-6). Only the competition files themselves are
refused: the PDFs, their `-str.xml` structure gold and `-reg.xml` region gold.

Exit 0 if clean; exit 1 with diagnostics if forbidden basenames/patterns found.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN_DIRS = [
    ROOT / "corpus",
    ROOT / "real_track",
    ROOT / "ground_truth",
    ROOT / "downloads",
    ROOT / "results",
]

# ICDAR-2013 competition package files: eu-001.pdf, us-012a.pdf, and their gold,
# eu-001-str.xml (structure) and eu-001-reg.xml (regions). Names are public; we never
# store the files.
FORBIDDEN_BASENAME_RE = re.compile(
    r"^(eu|us)-\d{3}[a-z]?(-(str|reg))?(-result)?\.(pdf|xml)$",
    re.IGNORECASE,
)
# Any structure or region gold, whatever its prefix.
FORBIDDEN_GOLD_RE = re.compile(r"-(str|reg)(-result)?\.xml$", re.IGNORECASE)
# Directory / path markers that must not appear under benchmark regression trees.
FORBIDDEN_PATH_FRAGMENTS = (
    "icdar2013",
    "icdar-2013",
    "icdar_2013",
    "tabula/icdar",
)


def forbidden(rel: str, is_file: bool) -> list[str]:
    """Reasons this path (relative to benchmark/) is forbidden; empty if allowed."""
    reasons = []
    name = rel.replace("\\", "/").rsplit("/", 1)[-1]
    if is_file and FORBIDDEN_BASENAME_RE.match(name):
        reasons.append(f"basename:{rel}")
    elif is_file and FORBIDDEN_GOLD_RE.search(name):
        reasons.append(f"icdar_gold_xml:{rel}")
    low = rel.lower().replace("\\", "/")
    for frag in FORBIDDEN_PATH_FRAGMENTS:
        if frag in low:
            reasons.append(f"path_fragment:{rel}")
    return reasons


def main() -> int:
    hits: list[str] = []
    for d in SCAN_DIRS:
        if not d.exists():
            continue
        for p in d.rglob("*"):
            hits.extend(forbidden(str(p.relative_to(ROOT)), p.is_file()))

    # Allow docs and scripts that *mention* ICDAR; only binary/data trees scanned.
    if hits:
        print("ERROR: ICDAR competition material must not live under benchmark regression paths.", file=sys.stderr)
        for h in sorted(set(hits))[:50]:
            print(f"  {h}", file=sys.stderr)
        print(f"  total hits: {len(set(hits))}", file=sys.stderr)
        return 1
    print("assert_no_icdar: OK (no forbidden ICDAR basenames/paths under benchmark data trees)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
