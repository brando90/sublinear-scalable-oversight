"""Deterministic tests for Experiment 02 (02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026)."""

from __future__ import annotations

import json
import math
from fractions import Fraction
from pathlib import Path

EXP_DIR = Path(__file__).resolve().parent.parent


def exact_binom_sum(a: int, D: int, q: int, f) -> int:
    """Exact unnormalized binomial sum matching Lean's binomSumInt."""
    total = 0
    for k in range(q + 1):
        w = math.comb(q, k) * (a ** k) * ((D - a) ** (q - k))
        total += w * f(k)
    return total


def test_exact_rational_verification_of_lean_v2_theorems() -> None:
    # 1. Exact variance identity + two-sided Chebyshev bounds across grid & edges
    for D in (10, 100):
        for a0, a1 in ((0, D // 5), (D // 10, (4 * D) // 10), (D // 10, D), (0, D)):
            for q in (1, 5, 12, 25):
                var_sum = exact_binom_sum(a0, D, q, lambda k: (D * k - q * a0) ** 2)
                assert var_sum == q * a0 * (D - a0) * (D ** q)

                fr_w = exact_binom_sum(a0, D, q, lambda k: 1 if 2 * D * k > q * (a0 + a1) else 0)
                fa_w = exact_binom_sum(a1, D, q, lambda k: 1 if 2 * D * k <= q * (a0 + a1) else 0)
                gap_sq = (a1 - a0) ** 2
                assert q * gap_sq * fr_w <= 4 * a0 * (D - a0) * (D ** q)
                assert q * gap_sq * fa_w <= 4 * a1 * (D - a1) * (D ** q)
                assert q * gap_sq * fr_w <= (D ** 2) * (D ** q)
                assert q * gap_sq * fa_w <= (D ** 2) * (D ** q)

    # 2. Exact witness for one_strike_false_reject_blowup (alpha = 4/100, m=25, t=4, q=100)
    assert Fraction(100 - 4, 100) ** 100 <= Fraction(1, 2 ** 4)


def test_lean_v2_receipt_passed_core_axioms_only() -> None:
    rec = json.loads((EXP_DIR / "results" / "lean_v2_check_receipt.json").read_text())
    assert rec["outcome"] == "passed"
    assert rec["problems"] == []
    assert len(rec["declarations"]) == 14
    for decl, axioms in rec["axioms"].items():
        assert set(axioms) <= {"propext", "Classical.choice", "Quot.sound"}, f"{decl}: {axioms}"


def test_empirical_dt_receipts_provenance_and_figure() -> None:
    prov = json.loads((EXP_DIR / "results" / "input_provenance.json").read_text())
    assert len(prov["read_only_files"]) == 9
    for entry in prov["read_only_files"]:
        assert entry["bytes"] > 0 and len(entry["sha256"]) == 64

    res = json.loads((EXP_DIR / "results" / "empirical_dt_results.json").read_text())
    # Exact dataset row counts verified
    assert res["d1_cint10"]["cutoffs"]["flag_le_3"]["gpt-6-astra"]["total_rows"] == 603
    assert res["d1_cint10"]["cutoffs"]["flag_le_3"]["claude-opus-5-5"]["total_rows"] == 585
    assert res["d2_ttj28"]["n_items"] == 175
    assert res["d2_ttj28"]["total_human_ratings"] == 445
    assert res["d3_vb200"]["total_rows"] == 1020

    # Key DT verdicts consistent with receipts
    assert res["d1_cint10"]["cutoffs"]["flag_le_3"]["gpt-6-astra"]["dt_a4_verdict"] == "FALSIFIED"
    assert res["d1_cint10"]["cutoffs"]["flag_le_3"]["claude-opus-5-5"]["dt_a4_verdict"] == "FALSIFIED"
    assert res["d1_cint10"]["cutoffs"]["flag_le_3"]["gpt-6-astra"]["dt_a5_verdict"] == "FALSIFIED"
    assert res["d3_vb200"]["dt_a2_refuted_all_sparse_lt_5pct"] is True
    assert res["d3_vb200"]["dt_a2_nonproved_all_dense_ge_40pct"] is True

    # Two-sided auditor strictly cuts valid false-reject rate vs 1-strike on TTJ28 at q=91
    bt_maj = {r["q"]: r for r in res["d2_ttj28"]["live_sublinear_backtest"]["judges"]["majority_2of3"]["by_q"]}
    assert bt_maj[91]["two_sided_false_reject_valid"]["rate"] < bt_maj[91]["one_strike_false_reject_valid"]["rate"]

    fig = EXP_DIR / "figures" / "empirical_dt_and_lean_v2.png"
    assert fig.exists() and fig.stat().st_size > 10_000
