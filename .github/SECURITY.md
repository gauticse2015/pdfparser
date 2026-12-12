# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 0.1.x   | Yes       |

## Reporting a vulnerability

PDF parsing is a high-risk domain (malformed streams, expansion bombs, etc.).

Please **do not** open a public issue for exploitable vulnerabilities.

Email: gauticse2015@gmail.com with:

- Description and impact
- Reproduction steps / minimal PDF if possible
- Affected commit or version

We will acknowledge receipt and work on a fix or mitigation timeline. A crash PDF stays out of the public repository until its fix lands, and is committed in the same change as the fix.

## What the library guarantees

Since TA-3 (crash and resource hardening), for any input bytes:

| Guarantee | How it holds | Checked by |
|---|---|---|
| No panic reaches the caller | Known panics are fixed; every fallible public method on `Document` and `Page` also turns a panic into `Error::Internal` | Unit tests; fuzzing |
| No stack overflow | Objects nested deeper than 128 are refused before `lopdf` parses them, including inside object streams; every reference walk (page tree, contents, forms, outline, form fields) has a visited set or path check and a depth limit | Robustness corpus |
| Memory is bounded by `ResourceLimits` | Input size (`max_file_bytes`, 128 MB by default); decompression stops at the document's expansion budget (`max_total_expanded_bytes`, 256 MB) and the per-stream ratio above 16 MiB; the content lexer is lazy and the operand stack is capped | Per-file peak RSS in CI: under 400 MB for every corpus file, bombs included |
| Work is bounded | Operator budgets per page and per form; caps on form expansions (4,096 per page), dash steps, and table detection (50,000 runs or rules per page); renders per document (50) | Per-file time limit in CI: under 5 s |
| Limits are reported, not silent | Truncation and skipped work produce `ExtractWarning`s (`LimitSoft`, `PageSkipped`, `Other`); a page that can't be read leaves the rest of the document readable and sets `partial` | Unit tests |

The corpus in `benchmark/corpus/robustness/` and four fuzz targets (`fuzz/`) exercise these. CI runs the corpus on every pull request and nightly, and the nightly workflow fuzzes each target for 10 minutes.

## What it does not guarantee

- **Correct output for malformed files.** Not crashing doesn't mean the text or tables are right.
- **Limits inside `lopdf`.** Parsing happens in `lopdf` 0.34. Our pre-scan covers nesting, and governed decoding covers object streams, but `lopdf` keeps its own copy of the file, so peak memory is roughly twice the input plus the expansion budget.
- **External renderers.** Optional full-page rendering runs `pdftoppm`, `mutool` or `gs` as separate processes with a per-page timeout; their own robustness is outside this project.
- **Encrypted PDFs.** They are refused (`Error::Encryption`); there is no decryption or JavaScript.

## Hardening notes

- Prefer process isolation when parsing untrusted uploads, and set an operating-system memory limit as well as `ResourceLimits`.
- Lower `ResourceLimits` for untrusted input if 128 MB files and a 256 MB expansion budget are more than you need.
