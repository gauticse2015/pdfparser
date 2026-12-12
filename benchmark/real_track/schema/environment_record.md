# Environment record (normative)

Every benchmark result and freeze must say what produced it, so a score can be traced to a commit and a machine. July's committed results couldn't be reproduced, partly because they recorded only a binary path.

Create a record with `benchmark/scripts/env_record.py`. Every result runner writes it under `environment` (MET-13).

## Fields (`pdfparser_env_record_v1`)

| Field | Meaning |
|---|---|
| `schema` | Always `pdfparser_env_record_v1` |
| `generated_at` | UTC time, ISO 8601 |
| `commit` | `git rev-parse HEAD` |
| `engine_sources_dirty` | True if `crates/`, `Cargo.toml` or `Cargo.lock` have uncommitted changes. A dirty result can't be used as a baseline |
| `engine_tree_hash` | SHA-256 over the engine sources on disk (`crates/`, `Cargo.toml`, `Cargo.lock`, tracked and untracked, except `tests/`, `benches/` and `examples/` folders, which can't change output), line endings normalized. `check_owned_gates.py` rejects results whose hash differs from the checkout: the engine changed after they were produced (CHK-3) |
| `binary_sha256` | SHA-256 of the `pdfparser` binary measured |
| `preset` | Table preset, such as `auto` |
| `os`, `os_release`, `cpu` | Machine class |
| `rustc`, `python` | Tool versions |
| `renderers` | `pdftoppm`, `mutool` and `gs`: the version line if found, `null` if not |

## Rules

- Don't store absolute paths; they leak local details and differ per machine.
- Record renderers even though they don't currently affect scores. With poppler installed, `real_structure` scores were identical, but Auto's latency changed a lot (R005 took 46 s).
- A baseline needs `engine_sources_dirty: false`.
