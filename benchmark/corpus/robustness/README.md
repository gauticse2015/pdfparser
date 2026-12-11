# Robustness corpus

Malformed and stress PDFs for checking that the parser fails safely, plus files that exercise specific font and encoding bugs.

**The PDFs are local only for now.** This repo is public and [`SECURITY.md`](../../../.github/SECURITY.md) asks that exploitable issues not be disclosed publicly, so `.gitignore` keeps everything here except this file and `MANIFEST.json` out of git.

- **A fresh clone has no PDFs.** `run_robustness_corpus.py` exits 2 rather than passing.
- **`git clean -fdx` deletes them.** Keep a private backup.
- **Commit a PDF in the same PR as its fix,** once it no longer crashes anything. Add a `.gitignore` exception or move it to a tracked folder.

## Contents

| Path | What |
|---|---|
| `*.pdf` | 58 files: group `default` (55) and group `stress` (3, in `MANIFEST.json`) |
| `MANIFEST.json` | Every file's SHA-256, group, and outcome at `511bfef` |
| `generators/` | The scripts that created the PDFs. They contain hard-coded paths from the review, so use them as a reference for inputs |
| `reviewer-repros/` | Rust repro tests and probes from the review, covering the data-loss and NaN findings. They need adapting before use |

## Running

```bash
cargo build --release -p pdfparser-cli
python3 benchmark/scripts/run_robustness_corpus.py          # report
python3 benchmark/scripts/run_robustness_corpus.py --check  # exit 1 if outcomes change
python3 benchmark/scripts/run_robustness_corpus.py --group stress
```

`stress` files can use several GB of memory before the time limit kills them, so they aren't part of the default run.

## Outcomes

| Outcome | Meaning | Acceptable after TA-3? |
|---|---|---|
| `ok` | Exit 0. This shows only that it didn't crash; the text may still be wrong | Yes |
| `refused` | Handled error, exit 2 | Yes, unless the file is valid |
| `panic` | Rust panic, exit 101 | No |
| `abort` | Stack overflow or failed allocation | No |
| `hang` | Hit the time limit | No |

When a fix changes an outcome, update `baseline` in `MANIFEST.json` in the same PR. Items are tracked in [TA-3 in the plan](../../../docs/implementation-plan-table-accuracy-cycle.md).
