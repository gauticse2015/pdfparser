#!/usr/bin/env bash
# Run one fuzz target for a fixed time (SEC-22).
#
#   fuzz/run.sh TARGET SECONDS        # TARGET: lexer, cmap, filters or extract
#
# Needs a nightly toolchain and cargo-fuzz:
#   rustup toolchain install nightly && cargo install cargo-fuzz
# The working corpus grows in fuzz/corpus/TARGET (local, gitignored). Seeds come from
# fuzz/seeds/TARGET and, for PDF targets, the benchmark and robustness corpora.
# A crash is written to fuzz/artifacts/TARGET/ and the run exits non-zero; turn it
# into a robustness corpus file and a test, then fix it.
set -euo pipefail
target=${1:?target}
seconds=${2:?seconds}
here=$(cd "$(dirname "$0")" && pwd)
repo=$(dirname "$here")
mkdir -p "$here/corpus/$target"
seeds=("$here/seeds/$target")
case "$target" in
  extract|lexer)
    # Small PDFs only: libFuzzer reads every seed into memory.
    pdfs="$here/corpus/.pdf-seeds"
    mkdir -p "$pdfs"
    find "$repo/benchmark/corpus" -name '*.pdf' -size -64k -exec cp {} "$pdfs/" \;
    seeds+=("$pdfs")
    ;;
esac
for s in "${seeds[@]}"; do mkdir -p "$s"; done
cd "$here"
exec cargo +nightly fuzz run -O "$target" "corpus/$target" "${seeds[@]}" -- \
  -max_total_time="$seconds" -timeout=10 -rss_limit_mb=2048 -max_len=262144 \
  -print_final_stats=1
