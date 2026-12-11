#!/usr/bin/env python3
"""Unit tests for latency_fast_v0 freeze math and the two independent fail rules.

No binary / ICDAR / full-page render. Exit 0 on success.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parents[1]
sys.path.insert(0, str(SCRIPTS))

import check_latency_freeze as C  # noqa: E402


def _approx(a: float, b: float, eps: float = 1e-6) -> bool:
    return abs(a - b) <= eps


def test_budget_is_max_not_min() -> None:
    # Design sample: p95~409, max~604 => max(613.5, 724.8) = 724.8-class
    p95 = 409.03888345346803
    mx = 604.4711249996908
    budget = C.compute_budget_p95_ms(p95, mx)
    assert budget == max(p95 * 1.5, mx * 1.2)
    assert budget != min(p95 * 1.5, mx * 1.2)
    assert budget > p95 * 1.5
    assert _approx(budget, mx * 1.2)


def test_committed_freeze_matches_formula() -> None:
    path = ROOT / "benchmark" / "real_track" / "freezes" / "latency_fast_v0.json"
    freeze = json.loads(path.read_text(encoding="utf-8"))
    errs = C.validate_freeze_schema(freeze)
    assert errs == [], errs
    expected = C.compute_budget_p95_ms(
        float(freeze["recorded_p95_ms"]), float(freeze["recorded_max_ms"])
    )
    assert _approx(float(freeze["budget_p95_ms"]), expected)
    assert freeze["n_docs"] == 8
    assert freeze["enable_full_page_render"] is False
    assert freeze["allow_auto_render"] is False
    assert freeze["hardware"]["runner_os"]
    assert freeze["hardware"]["note"]
    assert freeze["rules"]["do_not_wrap_in_min"] is True
    assert freeze["rules"]["do_not_gate_vs_freeze_recorded_p95_x_1_10"] is True
    # Honesty: freeze must not claim ubuntu-latest tightening is done.
    note = freeze["hardware"]["note"].lower()
    assert "ubuntu-latest" in note
    assert "tbd" in note or "not an ubuntu-latest" in note


def test_rule1_fails_over_budget() -> None:
    rows = C.evaluate_rules(
        live_p95_ms=800.0,
        budget_p95_ms=725.365,
        prev_commit_p95_ms=None,
        same_machine_class=False,
    )
    by = {n: (ok, d) for n, ok, d in rows}
    assert by["absolute_ceiling"][0] is False
    assert by["same_class_drift"][0] is True  # skipped / first sample


def test_rule2_independent_of_budget() -> None:
    """Drift can fail even when live p95 is under budget (no min())."""
    rows = C.evaluate_rules(
        live_p95_ms=700.0,
        budget_p95_ms=725.365,
        prev_commit_p95_ms=600.0,
        same_machine_class=True,
    )
    by = {n: (ok, d) for n, ok, d in rows}
    assert by["absolute_ceiling"][0] is True  # 700 <= 725
    assert by["same_class_drift"][0] is False  # 700 > 600 * 1.10 = 660


def test_rule1_independent_when_drift_would_pass() -> None:
    """Budget fail still fires when drift vs prev would pass (no min())."""
    rows = C.evaluate_rules(
        live_p95_ms=800.0,
        budget_p95_ms=725.365,
        prev_commit_p95_ms=780.0,
        same_machine_class=True,
    )
    by = {n: (ok, d) for n, ok, d in rows}
    assert by["absolute_ceiling"][0] is False  # 800 > 725
    assert by["same_class_drift"][0] is True  # 800 <= 780 * 1.10 = 858


def test_freeze_records_hardware_and_required_nightly() -> None:
    """Moved from the retired G0.9 checks."""
    freeze = json.loads((ROOT / "benchmark" / "real_track" / "freezes" / "latency_fast_v0.json").read_text())
    hardware = freeze.get("hardware") or {}
    assert hardware.get("runner_os") and hardware.get("note")
    nightly = (ROOT / ".github" / "workflows" / "nightly-latency-fast.yml").read_text(encoding="utf-8")
    keys = [line.split("#", 1)[0].strip() for line in nightly.splitlines()]
    assert not any(k.startswith("continue-on-error:") for k in keys), "nightly must be required"
    assert "actions: write" in keys, "actions/cache and rust-cache need actions: write"
    for required in ("check_latency_freeze.py", "run_latency_probe.py", "schedule:"):
        assert required in nightly, required
    lowered = nightly.lower()
    assert "run_icdar_competitive" not in lowered and "icdar2013" not in lowered, "no ICDAR in nightly"


def test_do_not_gate_vs_recorded_p95_x_110() -> None:
    """Live p95 above recorded*1.10 but under budget must PASS both rules.

    Wrapping min(budget, recorded_p95*1.10) would incorrectly fail this case
    (Issue 11 / design Latency section).
    """
    recorded_p95 = 409.03888345346803
    budget = C.compute_budget_p95_ms(recorded_p95, 604.4711249996908)
    live = recorded_p95 * 1.15  # ~470 > 450 but << 725
    assert live > recorded_p95 * 1.10
    assert live < budget
    rows = C.evaluate_rules(
        live_p95_ms=live,
        budget_p95_ms=budget,
        prev_commit_p95_ms=None,
        same_machine_class=False,
    )
    assert all(ok for _n, ok, _d in rows), rows


def test_first_sample_on_class_skips_drift() -> None:
    rows = C.evaluate_rules(
        live_p95_ms=700.0,
        budget_p95_ms=725.365,
        prev_commit_p95_ms=600.0,
        same_machine_class=False,
    )
    by = {n: (ok, d) for n, ok, d in rows}
    assert by["absolute_ceiling"][0] is True
    assert by["same_class_drift"][0] is True
    assert "skipped" in by["same_class_drift"][1]


def test_fast_never_renders_rejects_hq() -> None:
    errs = C.check_fast_never_renders(
        {
            "preset": "fast",
            "enable_full_page_render": False,
            "allow_auto_render": False,
            "cli_args": ["extract", "--tables", "--table-preset", "highquality"],
        }
    )
    assert errs, "HighQuality CLI must fail Fast never-render check"


def test_fast_never_renders_rejects_true_flags() -> None:
    errs = C.check_fast_never_renders(
        {
            "preset": "fast",
            "enable_full_page_render": True,
            "allow_auto_render": False,
        }
    )
    assert any("enable_full_page_render" in e for e in errs)
    errs2 = C.check_fast_never_renders(
        {
            "preset": "fast",
            "enable_full_page_render": False,
            "allow_auto_render": True,
        }
    )
    assert any("allow_auto_render" in e for e in errs2)


def test_normalize_machine_class() -> None:
    assert C.normalize_machine_class("Darwin") == "macos"
    assert C.normalize_machine_class("ubuntu-latest") == "linux"
    assert C.normalize_machine_class("Windows") == "windows"


def test_prev_json_class_mismatch_is_first_sample() -> None:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "prev.json"
        p.write_text(
            json.dumps({"machine_class": "macos", "prev_commit_p95_ms": 400.0}),
            encoding="utf-8",
        )
        assert C.prev_p95_from_file(p, "linux") is None
        assert C.prev_p95_from_file(p, "macos") == 400.0


def test_cli_end_to_end_pass_and_fail() -> None:
    freeze_path = ROOT / "benchmark" / "real_track" / "freezes" / "latency_fast_v0.json"
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    budget = float(freeze["budget_p95_ms"])
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        live_ok = {
            "summary": {
                "preset": "fast",
                "n_docs": 8,
                "n_ok": 8,
                "p50_ms": 12.0,
                "p95_ms": budget - 10.0,
                "max_ms": 600.0,
                "budget_p95_ms": 30000.0,
                "enable_full_page_render": False,
                "allow_auto_render": False,
                "cli_args": ["extract", "--tables", "--table-preset", "fast"],
            }
        }
        live_fail = {
            "summary": {
                **live_ok["summary"],
                "p95_ms": budget + 50.0,
            }
        }
        ok_path = td_p / "ok.json"
        fail_path = td_p / "fail.json"
        ok_path.write_text(json.dumps(live_ok), encoding="utf-8")
        fail_path.write_text(json.dumps(live_fail), encoding="utf-8")
        prev = td_p / "prev.json"
        rc = C.main(
            [
                "--freeze",
                str(freeze_path),
                "--live",
                str(ok_path),
                "--machine-class",
                "linux",
                "--write-prev",
                str(prev),
            ]
        )
        assert rc == 0, "first linux sample under budget must pass (rule 1 only)"
        snap = json.loads(prev.read_text(encoding="utf-8"))
        assert snap["machine_class"] == "linux"
        assert _approx(snap["prev_commit_p95_ms"], budget - 10.0)

        rc2 = C.main(
            [
                "--freeze",
                str(freeze_path),
                "--live",
                str(fail_path),
                "--machine-class",
                "linux",
            ]
        )
        assert rc2 == 1, "over-budget must fail rule 1"


def test_write_prev_only_on_success() -> None:
    """A FAIL must not ratchet prev_commit_p95 (rule 2 must stay sticky)."""
    freeze_path = ROOT / "benchmark" / "real_track" / "freezes" / "latency_fast_v0.json"
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    budget = float(freeze["budget_p95_ms"])
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        prev = td_p / "prev.json"
        prev.write_text(
            json.dumps({"machine_class": "linux", "prev_commit_p95_ms": 400.0}),
            encoding="utf-8",
        )
        live_fail = {
            "summary": {
                "preset": "fast",
                "n_docs": 8,
                "n_ok": 8,
                "p50_ms": 12.0,
                "p95_ms": 500.0,  # > 400*1.10, < budget
                "max_ms": 600.0,
                "enable_full_page_render": False,
                "allow_auto_render": False,
                "cli_args": ["extract", "--tables", "--table-preset", "fast"],
            }
        }
        live_path = td_p / "live.json"
        live_path.write_text(json.dumps(live_fail), encoding="utf-8")
        rc = C.main(
            [
                "--freeze",
                str(freeze_path),
                "--live",
                str(live_path),
                "--machine-class",
                "linux",
                "--prev-json",
                str(prev),
                "--write-prev",
                str(prev),
            ]
        )
        assert rc == 1, f"drift fail expected, got {rc}"
        snap = json.loads(prev.read_text(encoding="utf-8"))
        assert snap["prev_commit_p95_ms"] == 400.0, snap
        assert budget > 500.0  # still under absolute ceiling


def test_incomplete_n_ok_fails_even_fast_p95() -> None:
    """Crashing the slow doc (n_ok=7, tiny p95) must FAIL, not green the freeze."""
    freeze_path = ROOT / "benchmark" / "real_track" / "freezes" / "latency_fast_v0.json"
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        prev = td_p / "prev.json"
        live = {
            "summary": {
                "preset": "fast",
                "n_docs": 8,
                "n_ok": 7,
                "p50_ms": 10.0,
                "p95_ms": 40.0,
                "max_ms": 46.0,
                "enable_full_page_render": False,
                "allow_auto_render": False,
                "cli_args": ["extract", "--tables", "--table-preset", "fast"],
            },
            "documents": [
                {"id": "30_real_ca_warn_report", "error": "extract crashed"},
                {"id": "31_real_background_checks", "ms": 20.0, "ok": True},
                {"id": "32_real_census_table324", "ms": 14.0, "ok": True},
                {"id": "33_real_argentina_votes", "ms": 7.0, "ok": True},
                {"id": "34_real_schools_contributions", "ms": 40.0, "ok": True},
                {"id": "35_real_camelot_fuel", "ms": 6.0, "ok": True},
                {"id": "36_real_two_tables", "ms": 6.0, "ok": True},
                {"id": "37_real_liabilities_superscript", "ms": 6.0, "ok": True},
            ],
        }
        live_path = td_p / "live.json"
        live_path.write_text(json.dumps(live), encoding="utf-8")
        rc = C.main(
            [
                "--freeze",
                str(freeze_path),
                "--live",
                str(live_path),
                "--machine-class",
                "linux",
                "--write-prev",
                str(prev),
            ]
        )
        assert rc == 1
        assert not prev.exists(), "incomplete FAIL must not write prev p95"
        errs = C.check_complete_sample(live["summary"], freeze, live)
        assert errs, errs
        assert any("n_ok=7" in e for e in errs)


def test_check_complete_sample_requires_n_ok() -> None:
    freeze = {
        "n_docs": 8,
        "recorded_p50_ms": 1,
        "recorded_p95_ms": 2,
        "recorded_max_ms": 3,
        "budget_p95_ms": C.compute_budget_p95_ms(2, 3),
        "enable_full_page_render": False,
        "allow_auto_render": False,
        "hardware": {"runner_os": "macOS", "note": "x"},
    }
    assert C.check_complete_sample({"n_ok": 8, "n_docs": 8}, freeze) == []
    assert C.check_complete_sample({"n_docs": 8}, freeze)  # missing n_ok
    assert C.check_complete_sample({"n_ok": 1, "n_docs": 8}, freeze)


def main() -> int:
    tests = [
        test_budget_is_max_not_min,
        test_committed_freeze_matches_formula,
        test_rule1_fails_over_budget,
        test_rule2_independent_of_budget,
        test_rule1_independent_when_drift_would_pass,
        test_freeze_records_hardware_and_required_nightly,
        test_do_not_gate_vs_recorded_p95_x_110,
        test_first_sample_on_class_skips_drift,
        test_fast_never_renders_rejects_hq,
        test_fast_never_renders_rejects_true_flags,
        test_normalize_machine_class,
        test_prev_json_class_mismatch_is_first_sample,
        test_cli_end_to_end_pass_and_fail,
        test_write_prev_only_on_success,
        test_incomplete_n_ok_fails_even_fast_p95,
        test_check_complete_sample_requires_n_ok,
    ]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"  OK  {fn.__name__}")
        except Exception as e:  # noqa: BLE001 — surface assertion text
            failed += 1
            print(f"  FAIL {fn.__name__}: {e}")
    print(f"{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
