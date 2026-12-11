#!/usr/bin/env python3
"""Retired. Exits 2 and prints the replacement. Delete at the end of this plan cycle."""
import sys

print(
    "check_phase_gates.py is retired: its phase numbers came from an older plan.\n"
    "  Owned gates:  python3 benchmark/scripts/check_owned_gates.py\n"
    "  Validating:   python3 benchmark/scripts/validate.py --help\n"
    "  Why:          docs/implementation-plan-table-accuracy-cycle.md, section 13",
    file=sys.stderr,
)
sys.exit(2)
