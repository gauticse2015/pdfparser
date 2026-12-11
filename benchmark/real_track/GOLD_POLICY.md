# Gold policy

Goldens define what "correct" means, so every gold must reflect its PDF. `benchmark/scripts/validate_structure_gold.py` and `gold_content_check.py` enforce most of these rules.

## What counts as a table

| Content | Table? |
|---|---|
| Rows and columns of data, with or without rules | Yes |
| A table nested inside another table's cell | Yes, as its own entry |
| Forms: 1040, Schedule C, Schedule D | No |
| Ruled key-value boxes with no header row: OMB box, NIST notice | No |
| Small summary blocks with a header row, ruled or not: doc 33's attendance and vote totals | Yes, each as its own entry |
| Prose, multi-column text, author lists, covers | No |

A zero-table gold must say why in `zero_table_reason`.

## How to write cells

| Case | Rule |
|---|---|
| Text | As printed on the page. Don't add or normalize thousands separators or dashes. The scorer handles equivalence |
| Spanned text | In the first covered cell; the other cells are blank |
| Wrapped header | One row, with its lines joined by a space |
| Wrapped data label | One row, with its lines joined by a space |
| Footnote mark | Not in the cell. Record it in `footnote_marks` as `{row, col, mark}`, so `24.91²` is stored as `24.91` |
| Nested table | Its text belongs only to its own entry, not to the outer cell |
| Totals row | A normal row |
| Dot leaders | Left out |
| Cell with nothing printed | Blank, never `0` or `-` |
| Text outside the table's frame | Left out, including titles and footnotes |

## Bounding boxes

Every table needs a `bbox` in PDF points, with `y` measured from the page bottom. It should match the table's frame, or the extent of its text if it has no frame. Check it on a rendered overlay. Don't copy one from extractor output.

## Declaring differences

If page text inside a bbox intentionally isn't in the gold, list it, with a reason:

```json
"known_omissions": { "chars": { ".": 1 }, "reason": "Stray full stop beside the total" }
```

If a row can't fit on consecutive printed lines, for example a very long cell, list it:

```json
"row_line_exceptions": { "rows": [4], "reason": "Cell is longer than the line window" }
```

## Sources

| Allowed | Not allowed |
|---|---|
| A person reading the PDF | Accepting pdfparser output as gold |
| A peer tool or AI model drafting, then a review against the PDF | Auto-promoting any tool's output |
| Ground truth from a script that generated the PDF | ICDAR-2013 files or gold |

Never edit a gold to raise a score. Each change needs a reason based on what the PDF shows.

## Provenance

Each gold records who actually checked it. Never claim a review that didn't happen.

| `status` | Meaning |
|---|---|
| `human_reviewed` | A named person checked it against the PDF. `provenance.human_signoff` has `by` and `at` |
| `ai_reviewed` | An AI model checked it against the PDF. `provenance.scope` says how far |
| `generator` | Ground truth from the script that generated the PDF |
| `unverified` | Nobody has checked it |

| `provenance` field | Meaning |
|---|---|
| `reviewer`, `reviewed_at` | Who checked it, and when |
| `method` | `pdf_visual`, `generator`, or `peer_draft` |
| `scope` | What the check covered |
| `draft_tools` | Tools that drafted it. A tool's score on its own draft isn't independent |
| `human_signoff` | `{by, at}` once a person signs off, otherwise `null` |
| `prior_claims` | Earlier fields, kept as history. Don't treat them as evidence: some `human_confirmed` goldens contained errors |

## Reviewing a gold

1. Run `gold_review_sheet.py` to get the page, bbox overlay, and grid side by side.
2. Compare each row with the page.
3. Run `gold_content_check.py`, which reports invented or missing text.
4. Record the result in `provenance`, and set `status`.
5. Run `python3 benchmark/scripts/validate.py pr`.

## Suites

A suite must not list the same PDF twice, because that counts one document twice. New PDFs need an entry in `SOURCES.md`.
