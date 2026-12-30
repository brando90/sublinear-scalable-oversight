"""Deterministic regression tests for Experiment 20 (Tolerant Auditing & Distance Certification),
including exact global-minimality verification and conservative sensitivity-interval validation.
"""
from __future__ import annotations

import json
from pathlib import Path
from scipy.stats import binom

EXP_DIR = Path(__file__).resolve().parents[1]
ROOT = EXP_DIR.parents[1]


def _is_feasible(q: int, p0: float, p1: float, delta: float = 0.05) -> bool:
    if q < 1:
        return False
    k = int(binom.isf(delta, q, p0)) + 1
    while k > 1 and binom.sf(k - 2, q, p0) <= delta:
        k -= 1
    while k <= q and binom.sf(k - 1, q, p0) > delta:
        k += 1
    if k > q:
        return False
    return float(binom.sf(k - 1, q, p0)) <= delta and float(binom.sf(k - 1, q, p1)) >= 1.0 - delta


def test_exp20_summary_and_gates():
    summary = json.loads((EXP_DIR / "results/summary.json").read_text())
    assert summary["gates"]["H20a_lean_tolerant_module"] == "SUPPORTED"
    assert summary["gates"]["H20b_fixed_rate_tolerant_separation"] == "SUPPORTED"
    assert summary["gates"]["H20b_interval_robust_beats_ref_all7"] == "NOT_SUPPORTED"
    assert summary["tolerant_grid_extrema"]["robust_cp95_beats_fixed_ref_cells"] == "6/7"
    assert summary["tolerant_grid_extrema"]["robust_cp95_beats_p7_neon_cells"] == "7/7"
    assert summary["gates"]["H20c_distance_cert_mc_coverage"] == "SUPPORTED"
    assert summary["gates"]["H20d_consistency_ne_soundness_p7_descriptive"] == "SUPPORTED"
    assert summary["lean_module_14"]["declarations_count"] == 12
    assert summary["lean_module_14"]["outcome"] == "passed"
    for mc in summary["distance_certs_mc_validation"]:
        assert mc["lower_cert_err"] <= 0.05
        assert mc["upper_cert_err"] <= 0.05


def test_exp20_tolerant_exact_global_minima_and_robust_calibration():
    summary = json.loads((EXP_DIR / "results/summary.json").read_text())
    sw_p8 = 46.0 / 48.0
    sw_lo = summary["calibrated_inputs"]["sw_p13b_cp95"]
    a_ref, s_ref = 0.05, 0.80

    for row in summary["tolerant_grid"]:
        e0, e1 = row["eps0"], row["eps1"]
        # P8 fixed-rate witness exact global minimum check (including q-1 and lookback)
        q, k = row["q_wit_p8"], row["k_wit_p8"]
        p0, p1 = e0 * sw_p8, e1 * sw_p8
        assert float(binom.sf(k - 1, q, p0)) <= 0.05 + 1e-12
        assert float(binom.sf(k - 1, q, p1)) >= 0.95 - 1e-12
        assert not _is_feasible(q - 1, p0, p1)

        # Interval-robust CP95 witness: valid simultaneously at s_w = 1.0 (H0) and s_w = sw_lo (H1)
        qr, kr = row["q_wit_p13b_cp95_robust"], row["k_wit_p13b_cp95_robust"]
        assert float(binom.sf(kr - 1, qr, e0 * 1.0)) <= 0.05 + 1e-12
        assert float(binom.sf(kr - 1, qr, e1 * sw_lo)) >= 0.95 - 1e-12
        assert not _is_feasible(qr - 1, e0 * 1.0, e1 * sw_lo)

        # Reference noisy scalar exact global minimum check
        qs, ks = row["q_scalar_ref"], row["k_scalar_ref"]
        ps0 = a_ref + e0 * (s_ref - a_ref)
        ps1 = a_ref + e1 * (s_ref - a_ref)
        assert float(binom.sf(ks - 1, qs, ps0)) <= 0.05 + 1e-12
        assert float(binom.sf(ks - 1, qs, ps1)) >= 0.95 - 1e-12
        assert not _is_feasible(qs - 1, ps0, ps1)

        assert row["vanilla_1strike_fr_at_eps0"] > 0.05
        assert q < qs < row["q_scalar_p7_neon"] < row["q_scalar_p7_opus"]
        assert qr < row["q_scalar_p7_neon"]
        if e0 < a_ref:
            assert qr < qs
        else:
            assert qr > qs  # Boundary case eps0 == alpha == 5%: sensitivity uncertainty compresses witness gap


def test_exp20_consistency_matches_exp17_receipts():
    s17 = json.loads((ROOT / "experiments/17_identity_aware_repeat_denoising_vs_persistent_fp_start_27Dec2026/results/summary.json").read_text())
    s20 = json.loads((EXP_DIR / "results/summary.json").read_text())
    for key in ("gemini4_neon_med", "gpt6_astra"):
        h = s17["models"][key]["clean_flag_count_hist"]
        d = s20["p7_consistency_vs_soundness"][key]
        assert d["unanimous_5of5_correct_clean"] == h["0"]
        assert d["unanimous_5of5_wrong_fp"] == h["5"]
        assert d["unanimous_5of5_total"] == h["0"] + h["5"] == 22
