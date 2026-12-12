#!/usr/bin/env python3
"""Write token_amp100M.pdf: one page whose content stream is 100,000,000 '[' (SEC-14).

Too large for git, so run_robustness_corpus.py builds it from here when it's missing
and checks the result against the SHA-256 in MANIFEST.json.

  python3 token_amp100M.py OUT.pdf
"""
import sys

N = 100_000_000
PREFIX = (
    b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
    b"/Resources << /Font << /F1 5 0 R >> >>  >>\nendobj\n"
    b"4 0 obj\n<< /Length 100000000  >>\nstream\n"
)
SUFFIX = (
    b"\nendstream\nendobj\n5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\n"
    b"endobj\nxref\n0 6\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n"
    b"0000000115 00000 n \n0000000242 00000 n \n0100000300 00000 n \ntrailer\n"
    b"<< /Size 6 /Root 1 0 R >>\nstartxref\n100000370\n%%EOF\n"
)

with open(sys.argv[1], "wb") as out:
    out.write(PREFIX)
    chunk = b"[" * (1 << 20)
    left = N
    while left:
        n = min(left, len(chunk))
        out.write(chunk[:n])
        left -= n
    out.write(SUFFIX)
