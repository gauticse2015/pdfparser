#!/usr/bin/env python3
"""Validate gold files and suite manifests: schema, provenance, duplicates. No PDF parsing here.

Text-versus-PDF checks are in gold_content_check.py. Rules: real_track/GOLD_POLICY.md.

Exit: 0 clean, 1 problems found.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
RT = ROOT / "real_track"
GOLD = RT / "gold"
STRUCTURE_MANIFEST = RT / "manifests" / "real_structure_v0.json"
DISCIPLINE_MANIFEST = RT / "manifests" / "detect_discipline_v1.json"
FP_MANIFEST = RT / "manifests" / "real_fp_smoke_v1_strict.json"
SUITES = (STRUCTURE_MANIFEST, DISCIPLINE_MANIFEST, FP_MANIFEST)

MIN_STRUCTURE_DOCS = 15
MIN_DISCIPLINE_DOCS = 25
MIN_COUNT_GOLDS = 25

ALLOWED_STATUS = {"ai_reviewed", "human_reviewed", "generator", "unverified"}
ALLOWED_METHOD = {"pdf_visual", "generator", "peer_draft"}
ALLOWED_TRACK = {"real_structure", "detect_discipline"}
PROVENANCE_FIELDS = ("reviewer", "method", "reviewed_at", "draft_tools", "scope")
# Tools that can draft a gold. A tool's own score on a gold it drafted isn't independent.
DRAFT_TOOLS = ("camelot", "pdfplumber", "vision")


def table_errors(table: dict) -> list[str]:
    cells = table.get("cells")
    if not cells:
        return ["missing cells"]
    errors = []
    widths = {len(row) for row in cells}
    if len(widths) > 1:
        errors.append(f"jagged rows: widths {sorted(widths)}")
    if table.get("rows") != len(cells):
        errors.append(f"rows={table.get('rows')} but the grid has {len(cells)}")
    if len(widths) == 1 and table.get("cols") != len(cells[0]):
        errors.append(f"cols={table.get('cols')} but the grid has {len(cells[0])}")
    box = table.get("bbox")
    if box and not (box["x0"] < box["x1"] and box["y0"] < box["y1"]):
        errors.append(f"invalid bbox {box}")
    for field in ("known_omissions", "row_line_exceptions"):
        if table.get(field) and not table[field].get("reason"):
            errors.append(f"{field} needs a reason")
    return errors


def provenance_errors(gold: dict) -> list[str]:
    errors = []
    status = gold.get("status")
    if status not in ALLOWED_STATUS:
        errors.append(f"status {status!r} isn't one of {sorted(ALLOWED_STATUS)}")
    # A past builder is kept under provenance.prior_claims; this is the current one.
    if "automated_promote" in str(gold.get("builder", "")):
        errors.append("auto-promoted gold isn't allowed")
    provenance = gold.get("provenance")
    if not isinstance(provenance, dict):
        return errors + ["missing provenance"]
    errors += [f"provenance missing {f}" for f in PROVENANCE_FIELDS if f not in provenance]
    if provenance.get("method") not in ALLOWED_METHOD:
        errors.append(f"provenance.method {provenance.get('method')!r} isn't allowed")
    signoff = provenance.get("human_signoff")
    if status == "human_reviewed" and not (isinstance(signoff, dict) and signoff.get("by") and signoff.get("at")):
        errors.append("human_reviewed needs provenance.human_signoff with by and at")
    if signoff and status != "human_reviewed":
        errors.append("human_signoff is set, so status must be human_reviewed")
    return errors


def gold_errors(gold: dict, count_only: bool = False) -> list[str]:
    """All schema and provenance problems for one gold."""
    errors = provenance_errors(gold)
    if gold.get("track") not in ALLOWED_TRACK:
        errors.append(f"track {gold.get('track')!r} isn't one of {sorted(ALLOWED_TRACK)}")
    expected = gold.get("expected_table_count")
    if not isinstance(expected, int):
        return errors + ["missing expected_table_count"]
    if expected == 0 and not gold.get("zero_table_reason"):
        errors.append("a zero-table gold needs zero_table_reason")
    if count_only:
        return errors
    tables = gold.get("expected_tables") or []
    if expected != len(tables):
        errors.append(f"expected_table_count={expected} but {len(tables)} tables")
    for i, table in enumerate(tables):
        errors += [f"table {i}: {e}" for e in table_errors(table)]
    return errors


def not_independent(gold: dict) -> list[str]:
    """Tools whose score on this gold isn't independent, because they drafted it."""
    return [t for t in (gold.get("provenance") or {}).get("draft_tools", []) if t in DRAFT_TOOLS]


def duplicate_errors(entries: list[tuple[str, bytes]]) -> list[str]:
    """Entries sharing the same PDF bytes. They count one document twice."""
    seen: dict[str, str] = {}
    errors = []
    for doc_id, data in entries:
        digest = hashlib.sha256(data).hexdigest()
        if digest in seen:
            errors.append(f"{doc_id} is byte-identical to {seen[digest]}")
        else:
            seen[digest] = doc_id
    return errors


def resolve_pdf(path: str) -> Path:
    for base in (REPO, ROOT):
        if (base / path).is_file():
            return base / path
    return REPO / path


def manifest_errors(path: Path) -> list[str]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    docs = manifest.get("documents") or []
    errors = []
    if manifest.get("n_docs") != len(docs):
        errors.append(f"n_docs={manifest.get('n_docs')} but {len(docs)} entries")
    entries = []
    for doc in docs:
        pdf = resolve_pdf(doc["pdf"])
        if not pdf.is_file():
            errors.append(f"{doc['id']}: missing PDF {doc['pdf']}")
            continue
        entries.append((doc["id"], pdf.read_bytes()))
    return [f"{path.name}: {e}" for e in errors + duplicate_errors(entries)]


def count_agreement_errors() -> list[str]:
    """A suite's expected count must match its gold, structure and count alike."""
    errors = []
    for path in (DISCIPLINE_MANIFEST, FP_MANIFEST):
        for doc in json.loads(path.read_text(encoding="utf-8"))["documents"]:
            gold_path = GOLD / "count" / f"{doc['id']}.json"
            if not gold_path.is_file():
                errors.append(f"{path.name}: {doc['id']} has no count gold")
                continue
            count = json.loads(gold_path.read_text(encoding="utf-8")).get("expected_table_count")
            if doc.get("expected_table_count") != count:
                errors.append(f"{path.name}: {doc['id']} expects {doc.get('expected_table_count')}, count gold says {count}")
    return errors


def suite_size_errors() -> list[str]:
    discipline = json.loads(DISCIPLINE_MANIFEST.read_text(encoding="utf-8")).get("documents") or []
    structure = json.loads(STRUCTURE_MANIFEST.read_text(encoding="utf-8")).get("documents") or []
    errors = []
    if len(structure) < MIN_STRUCTURE_DOCS:
        errors.append(f"real_structure has {len(structure)} docs, need {MIN_STRUCTURE_DOCS}")
    if len(discipline) < MIN_DISCIPLINE_DOCS:
        errors.append(f"detect_discipline has {len(discipline)} docs, need {MIN_DISCIPLINE_DOCS}")
    untagged = [d.get("id") for d in discipline if not (d.get("failure_families") or d.get("failure_classes"))]
    if untagged:
        errors.append(f"discipline docs without failure_families: {untagged}")
    n_count = len(list((GOLD / "count").glob("*.json")))
    if n_count < MIN_COUNT_GOLDS:
        errors.append(f"{n_count} count golds, need {MIN_COUNT_GOLDS}")
    return errors


def all_errors() -> tuple[list[str], dict[str, list[str]]]:
    errors = suite_size_errors() + count_agreement_errors()
    for path in SUITES:
        errors += manifest_errors(path)
    structure_ids = {d["id"] for d in json.loads(STRUCTURE_MANIFEST.read_text(encoding="utf-8"))["documents"]}
    independence: dict[str, list[str]] = {}
    for path in sorted(GOLD.glob("*.json")):
        gold = json.loads(path.read_text(encoding="utf-8"))
        errors += [f"{path.name}: {e}" for e in gold_errors(gold)]
        structure_ids.discard(gold.get("id"))
        tools = not_independent(gold)
        if tools:
            independence[gold["id"]] = tools
    errors += [f"real_structure: {doc_id} has no gold file" for doc_id in sorted(structure_ids)]
    for path in sorted((GOLD / "count").glob("*.json")):
        gold = json.loads(path.read_text(encoding="utf-8"))
        errors += [f"count/{path.name}: {e}" for e in gold_errors(gold, count_only=True)]
    return errors, independence


def main() -> int:
    errors, independence = all_errors()
    for error in errors:
        print("ERR", error, file=sys.stderr)
    if errors:
        print(f"validate_structure_gold: {len(errors)} problems", file=sys.stderr)
        return 1
    print(f"validate_structure_gold: OK; {len(independence)} golds were drafted with a peer tool (not independent for that tool)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
