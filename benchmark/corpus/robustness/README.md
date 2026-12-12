# Robustness corpus

Malformed and stress PDFs for checking that the parser fails safely, plus files that exercise specific font and encoding bugs.

**Committed since TA-3.** Until then the crash files stayed local, so that exploitable issues weren't disclosed before they were fixed ([`SECURITY.md`](../../../.github/SECURITY.md)). TA-3 fixed every crash, hang and unbounded allocation in this folder, and each file was committed with its fix. A new crash file follows the same rule: keep it out of git until the fix is ready, then commit it in the same PR.

## Contents

| Path | What |
|---|---|
| `*.pdf` | 58 files: group `default` (55) and group `stress` (3) |
| `MANIFEST.json` | Every file's SHA-256, group and expected outcome; per-group time and memory limits |
| `generators/token_amp100M.py` | Builds `token_amp100M.pdf` (100 MB, too large for git); the runner calls it when the file is missing and checks the SHA-256 |
| `generators/` (others) | The review's scripts that created the other PDFs; a reference for the inputs |
| `reviewer-repros/` | Rust repro tests and probes from the review (data loss and NaN findings); they need adapting before use |

## Running

```bash
cargo build --release -p pdfparser-cli
python3 benchmark/scripts/run_robustness_corpus.py --check                 # default group
python3 benchmark/scripts/run_robustness_corpus.py --group stress --check  # bombs and amplification
python3 benchmark/scripts/validate.py robustness                           # both, as CI runs them
```

`--check` fails when any file:

- ends differently from its `baseline` in `MANIFEST.json`,
- panics, aborts or hangs (no committed file may),
- takes longer than its time limit, or
- peaks above its memory limit.

Limits are per group in `MANIFEST.json` (`limits`): 5 s and 400 MB for `default`, 8 s and 400 MB for `stress`. 400 MB is `ResourceLimits`' 128 MB input plus 256 MB expansion budget, with headroom. A file may override them with `max_seconds` or `max_rss_mb`. Peak memory is measured with `wait4` on the CLI process.

`crates/pdfparser-cli/tests/robustness.rs` also runs every committed `default` file against its baseline in `cargo test`, with one named test per fix.

## Outcomes

| Outcome | Meaning | Allowed for a committed file? |
|---|---|---|
| `ok` | Exit 0. This shows only that it didn't crash; the text may still be wrong | Yes |
| `refused` | Handled error, exit 2 | Yes, unless the file is valid |
| `panic` | Rust panic, exit 101 | No |
| `abort` | Stack overflow or failed allocation | No |
| `hang` | Still running at `timeout_seconds` | No |

When a fix changes an outcome, update `baseline` in `MANIFEST.json` in the same PR. Items are tracked in [TA-3 in the plan](../../../docs/implementation-plan-table-accuracy-cycle.md).
