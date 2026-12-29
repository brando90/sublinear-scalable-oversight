"""Unit tests for Experiment 17 exhaustive binomial budget search and saved summary."""
from __future__ import annotations

import json
import sys
from pathlib import Path

EXP17_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP17_DIR / "scripts"))

from analyze_exp17 import exact_binomial_two_sided_m  # noqa: E402


def test_exhaustive_search_handles_non_monotone_counterexamples() -> None:
    # Counterexample 1: m=36462 fails after threshold jump while m=36461 passes
    assert exact_binomial_two_sided_m(0.25, 1.0, eps=0.01, max_m=36462) == 36461
    # Counterexample 2: true minimum 9823 lies >2500 below binary-search bracket
    assert exact_binomial_two_sided_m(5e-6, 0.03, eps=0.01, max_m=200000) == 9823
    # Endpoint boundaries (Stage 6D/6E exact rational checks): p0=0, p1 in {0.95, 1.0} -> m=1
    assert exact_binomial_two_sided_m(0.0, 1.0, eps=1.0) == 1
    assert exact_binomial_two_sided_m(0.0, 0.95, eps=1.0) == 1
    assert exact_binomial_two_sided_m(0.0, 1.0, eps=0.95, max_m=1) == 1
    assert exact_binomial_two_sided_m(0.0, 0.9499, eps=1.0) == 2


def test_saved_summary_exact_minima() -> None:
    summary = json.loads((EXP17_DIR / "results" / "summary.json").read_text())
    g = summary["models"]["gemini4_neon_med"]["by_r"]
    assert g["r1"]["q_tot_emp_unan_eps1"] == 36461
    assert g["r3"]["q_tot_emp_maj_eps1"] == 86670
    assert g["r5"]["q_tot_emp_unan_eps1"] == 110435
    assert g["r5"]["q_tot_indep_unan_eps1"] == 2290
    p8 = summary["p8_dual_witness_same_24_tasks"]
    assert p8["q_wr_eps1_cp95"] == 342
    assert p8["q_wr_eps1_cp95_matched_wp"] == 393
