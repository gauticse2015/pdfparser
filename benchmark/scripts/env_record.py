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


def environment_record(binary: Optional[Path], preset: Optional[str]) -> dict:
    """Build the record. Stores no absolute paths, so results can be shared."""
    dirty = _git("status", "--porcelain", "--", "crates", "Cargo.toml", "Cargo.lock")
    return {
        "schema": SCHEMA,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "commit": _git("rev-parse", "HEAD"),
        "engine_sources_dirty": None if dirty is None else bool(dirty),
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
