"""Deterministic tests for Experiment 05 (05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026)."""

from __future__ import annotations

import json
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent.parent


def test_exact_correlated_variance_identities() -> None:
    for M in (1, 2, 3, 5, 10):
        for v in (10, 100):
            for c in (0, v // 2, (3 * v) // 4, v):
                sv = M * v + M * (M - 1) * c
                assert sv == M * (v + (M - 1) * c)
                assert M * M * c <= sv
                if M >= 2 and c > 0:
                    assert M * v < sv


def test_lean_v4_receipt_passed_core_axioms_only() -> None:
    rec = json.loads((EXP_DIR / "results" / "lean_v4_check_receipt.json").read_text())
    assert rec["outcome"] == "passed"
    assert rec["problems"] == []
    assert len(rec["declarations"]) == 7
    for decl, axioms in rec["axioms"].items():
        assert set(axioms) <= {"propext", "Classical.choice", "Quot.sound"}, f"{decl}: {axioms}"


def test_exp05_empirical_results_and_figure() -> None:
    res = json.loads((EXP_DIR / "results" / "exp05_correlated_and_dist_results.json").read_text())
    pa = res["part_a_correlated_budget"]
    pb = res["part_b_dist_shift"]

    assert pa["n_items"] == 175
    assert pa["mean_cross_family_rho"] > 0.70
    assert pa["design_effect_M3"] > 2.4
    assert pa["effective_sample_size_M3"] < 1.3

    # At C=90 calls, spreading Argon or Opus beats 3x correlated ensemble
    ens90 = next(r["balanced_error"] for r in pa["strategies"]["ensemble_3x_majority"] if r["call_budget"] == 90)
    arg90 = next(r["balanced_error"] for r in pa["strategies"]["spread_1x_argon"] if r["call_budget"] == 90)
    opu90 = next(r["balanced_error"] for r in pa["strategies"]["spread_1x_opus"] if r["call_budget"] == 90)
    assert arg90 < ens90 and opu90 < ens90

    # Distribution-shift detection achieves > 90% power at q=40 on CINT10 and TTJ28
    p40_cint = next(r["shift_detection_power"]["rate"] for r in pb["cint10_valid_vs_eps30_mix"]["by_q"] if r["q"] == 40)
    p40_ttj = next(r["shift_detection_power"]["rate"] for r in pb["ttj28_argon_old_vs_new"]["by_q"] if r["q"] == 40)
    assert p40_cint > 0.90 and p40_ttj > 0.95

    fig = EXP_DIR / "figures" / "exp05_correlated_and_dist_shift.png"
    assert fig.exists() and fig.stat().st_size > 10_000
