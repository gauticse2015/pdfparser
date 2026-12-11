"""Helpers shared by the benchmark runners."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Optional

BENCH = Path(__file__).resolve().parent.parent
REPO = BENCH.parent
RELEASE_BIN = REPO / "target" / "release" / "pdfparser"


def find_binary() -> Optional[Path]:
    for cand in (
        RELEASE_BIN,
        REPO / "target" / "debug" / "pdfparser",
    ):
        if cand.is_file():
            return cand
    which = shutil.which("pdfparser")
    return Path(which) if which else None


def try_build_release(timeout: float = 600.0) -> tuple[bool, str]:
    """Run cargo build --release -p pdfparser-cli. Returns (ok, message)."""
    cargo = shutil.which("cargo")
    if not cargo:
        return False, "cargo not found on PATH"
    cmd = [cargo, "build", "--release", "-p", "pdfparser-cli"]
    print(f"building release CLI: {' '.join(cmd)}", flush=True)
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(REPO),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False, f"cargo build timed out after {timeout}s"
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-20:]
        return False, "cargo build failed:\n" + "\n".join(tail)
    if not RELEASE_BIN.is_file():
        return False, f"build finished but binary missing: {RELEASE_BIN}"
    return True, f"built {RELEASE_BIN}"


def resolve_pdf(pdf_rel: str) -> Path:
    # manifest paths like corpus/real/foo.pdf relative to benchmark/
    for base in (BENCH, REPO, REPO / "benchmark"):
        p = base / pdf_rel
        if p.is_file():
            return p
    return BENCH / pdf_rel
