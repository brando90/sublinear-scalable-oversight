"""Deterministic tests for Experiment 01 (01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026)."""

from __future__ import annotations

import json
import math
import random
import sys
from fractions import Fraction
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = EXP_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import run_numeric_and_sim as sim  # noqa: E402


def test_exact_rational_checks_pass_with_zero_failures() -> None:
    rep = sim.run_exact_rational_checks()
    assert rep["outcome"] == "passed"
    assert rep["executed"] > 500
    assert rep["failed"] == 0
    assert rep["invalid"] == 0
    assert rep["counterexamples"] == []


def test_lean_witness_exact_rationals() -> None:
    # Witness 1: N=10000, B=1000, D=10, s=8, m=13, t=7, q=91 -> miss <= 1/128
    miss = Fraction(10 * 10000 - 8 * 1000, 10 * 10000) ** (7 * 13)
    assert miss <= Fraction(1, 2 ** 7)
    # Witness 2: N=10000, q=5000 -> miss >= 1/2
    lb_miss = Fraction(10000 - 1, 10000) ** 5000
    assert lb_miss >= Fraction(1, 2)


def test_simulation_is_deterministic() -> None:
    r1 = sim.simulate_regime(random.Random(20261214), "regime_a_noisy_80", 10000, 91, 500)
    r2 = sim.simulate_regime(random.Random(20261214), "regime_a_noisy_80", 10000, 91, 500)
    assert r1 == r2


def test_committed_receipts_and_regimes_match_protocol() -> None:
    lean_receipt = json.loads((EXP_DIR / "results" / "lean_check_receipt.json").read_text())
    assert lean_receipt["outcome"] == "passed"
    assert lean_receipt["problems"] == []
    assert len(lean_receipt["declarations"]) == 12
    for decl, axioms in lean_receipt["axioms"].items():
        assert set(axioms) <= {"propext", "Classical.choice", "Quot.sound"}, f"Unexpected axioms on {decl}: {axioms}"

    manifest = json.loads((EXP_DIR / "sources" / "course_manifest.json").read_text())
    assert manifest["summary"]["total_files_attempted"] == 42
    assert manifest["summary"]["http_200_count"] == 42
    assert manifest["summary"]["text_extracted_count"] == 42

    sim_summary = json.loads((EXP_DIR / "results" / "simulation_summary.json").read_text())
    recs = {(r["regime"], r["N"], r["q"]): r for r in sim_summary["records"]}
    lean_ub = sim_summary["lean_witness_q91_upper_bound"]

    # Regime A (noisy 0.8) and Regime B (amplified) stay below the Lean witness bound 1/128 at q=91
    for reg in ("regime_a_ideal", "regime_a_noisy_80", "regime_b_amplified"):
        for N in (1000, 10000):
            r = recs[(reg, N, 91)]
            assert r["exact_analytical_miss_rate"] <= lean_ub
            assert r["abs_error_vs_exact"] < 0.02

    # Regime B single bug stays near 1.0 at q=91, N=10000 (far above 0.5 lower bound)
    r_b = recs[("regime_b_single_bug", 10000, 91)]
    assert r_b["empirical_miss_rate"] > 0.95

    # Both assumption-violated regimes strictly violate the Lean i.i.d. upper bound at q=91
    assert recs[("regime_a_blindspot_50", 10000, 91)]["empirical_miss_rate"] > 0.45
    assert recs[("regime_a_clustered_contiguous", 10000, 91)]["empirical_miss_rate"] > 0.85

    # Figure exists and is non-empty
    fig_path = EXP_DIR / "figures" / "sublinear_oversight_regimes.png"
    assert fig_path.exists() and fig_path.stat().st_size > 10_000


def test_wilson_ci_bounds() -> None:
    lo, hi = sim.wilson_ci(0, 5000)
    assert math.isclose(lo, 0.0)
    assert 0.0 < hi < 0.002
    lo2, hi2 = sim.wilson_ci(2500, 5000)
    assert 0.48 < lo2 < 0.50 < hi2 < 0.52
