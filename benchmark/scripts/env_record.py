#!/usr/bin/env python3
"""Environment record for benchmark results (schema: real_track/schema/environment_record.md).

Prints a JSON record to stdout, or use ``environment_record()`` from a runner.

  python3 benchmark/scripts/env_record.py --binary target/release/pdfparser --preset auto
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

REPO = Path(__file__).resolve().parents[2]
SCHEMA = "pdfparser_env_record_v1"
RENDERERS = ("pdftoppm", "mutool", "gs")
# Each tool prints its version with a different flag, and pdftoppm writes to stderr.
VERSION_FLAGS = {"pdftoppm": "-v", "mutool": "-v", "gs": "--version"}


def _first_line(cmd: list[str]) -> Optional[str]:
    """First non-empty output line of ``cmd``, or None if it can't run."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    for line in (p.stdout + "\n" + p.stderr).splitlines():
        if line.strip():
            return line.strip()
    return None


def _git(*args: str) -> Optional[str]:
    try:
        p = subprocess.run(
            ["git", *args], cwd=REPO, capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout.strip() if p.returncode == 0 else None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def renderers_found() -> dict[str, Optional[str]]:
    """Render tools on PATH, with versions. Auto uses these opportunistically."""
    found: dict[str, Optional[str]] = {}
    for tool in RENDERERS:
        if shutil.which(tool):
            found[tool] = _first_line([tool, VERSION_FLAGS[tool]]) or "unknown"
        else:
            found[tool] = None
    return found


ENGINE_PATHS = ("crates", "Cargo.toml", "Cargo.lock")
# Folders that can't change engine output: integration tests, benchmarks and examples.
NOT_ENGINE_DIRS = {"tests", "benches", "examples"}


def engine_tree_hash(repo: Path = REPO) -> Optional[str]:
    """SHA-256 over the engine sources as they are on disk, committed or not.

    Covers tracked and untracked, non-ignored files under ENGINE_PATHS, except those in
    NOT_ENGINE_DIRS, so a test-only change doesn't make results stale. Results record it,
    and check_owned_gates.py compares it with the checkout: a mismatch means the engine
    changed after the results were produced (CHK-3). Line endings are normalized, so a
    Windows checkout hashes the same.
    """
    try:
        p = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", *ENGINE_PATHS],
            cwd=repo, capture_output=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0:
        return None
    h = hashlib.sha256()
    for rel in sorted({r for r in p.stdout.decode("utf-8").split("\0") if r}):
        if NOT_ENGINE_DIRS & set(rel.split("/")[:-1]):
            continue
        path = repo / rel
        if not path.is_file():
            continue
        h.update(rel.encode("utf-8") + b"\0")
        h.update(hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).digest())
    return h.hexdigest()


def environment_record(binary: Optional[Path], preset: Optional[str]) -> dict:
    """Build the record. Stores no absolute paths, so results can be shared."""
    dirty = _git("status", "--porcelain", "--", "crates", "Cargo.toml", "Cargo.lock")
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "commit": _git("rev-parse", "HEAD"),
        "engine_sources_dirty": None if dirty is None else bool(dirty),
        "engine_tree_hash": engine_tree_hash(),
        "binary_sha256": sha256_file(binary) if binary and binary.is_file() else None,
        "preset": preset,
        "os": platform.system(),
        "os_release": platform.release(),
        "cpu": platform.machine(),
        "rustc": _first_line(["rustc", "--version"]),
        "python": platform.python_version(),
        "renderers": renderers_found(),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--binary", type=Path, default=None)
    ap.add_argument("--preset", default=None)
    args = ap.parse_args()
    json.dump(environment_record(args.binary, args.preset), sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
