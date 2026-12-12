# Fuzzing (SEC-22)

Four [cargo-fuzz](https://github.com/rust-fuzz/cargo-fuzz) targets:

| Target | What it feeds arbitrary bytes to |
|---|---|
| `lexer` | the content-stream lexer and interpreter (`tokenize`, `interpret_page` with rules and images captured) |
| `cmap` | the ToUnicode CMap parser |
| `filters` | the stream filters and predictors (`decode_stream_data`), with the filter chain and predictor parameters chosen by the first bytes, under an 8 MB budget |
| `extract` | the whole public API: open, `extract`, `objects`, and Fast tables, under a 16 MB budget |

## Running

```bash
rustup toolchain install nightly
cargo install cargo-fuzz
fuzz/run.sh lexer 600        # target, seconds
```

`run.sh` builds with optimisations, grows a working corpus in `fuzz/corpus/<target>/` (local, gitignored) from the seeds in `fuzz/seeds/<target>/` and, for `extract` and `lexer`, the small benchmark PDFs. Each input has 10 s and 2 GB; a crash, out-of-memory, or timeout stops the run and writes the input to `fuzz/artifacts/<target>/`.

`Cargo.lock` here is the workspace's own lock plus the fuzzing crates, so the fuzzers run the same dependency versions as the library. Keep it in step after changing the workspace lock: `cp Cargo.lock fuzz/Cargo.lock`, then build.

## When it finds something

1. Reproduce: `cd fuzz && cargo +nightly fuzz run -O <target> artifacts/<target>/<file>`.
2. Add a robustness corpus file (`benchmark/corpus/robustness/`, with its manifest entry) or a unit test that fails before the fix, fix it, and copy the input into `fuzz/seeds/<target>/` so later runs keep covering it.

## Findings so far

| Item | Target | Input | Fixed by |
|---|---|---|---|
| SEC-26 | `lexer` | Dashed stroke under a huge CTM: 2 GB of rule segments, and an `f32` loop that stopped advancing | Dash step budget (`vm/path.rs`) |
| SEC-27 | `extract` | 48,000 runs on one line: quadratic text-line building, 2.5 s per table call | Running sum (`network/mod.rs`) |
| SEC-29 | `extract` | `startxref` pointing at a stream with `/Columns` 2^40: `lopdf` allocated 1 TB while loading (aborts on Linux) | Pre-scan predictor check (`core/nesting.rs`) |

TA-3's exit asks for at least 4 hours per target with no new crashes; results are in the plan's TA-3 section. The nightly workflow runs each target for 10 minutes.
