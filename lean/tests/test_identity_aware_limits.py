"""Deterministic numerical cross-checks for Lean 4 Module 13 (IdentityAwareLimits.lean)."""
from __future__ import annotations

import math


def test_independent_repeat_union_bound() -> None:
    """Verify independent r-unanimity clears 5% clean gate in O((1/eps) log(1/eps)) calls."""
    D, a0, r, m = 100, 5, 4, 400
    assert 20 * m * (a0 ** r) <= D ** r
    fp = 1.0 - (1.0 - (a0 / D) ** r) ** m
    assert fp <= 0.05
    assert r * m == 1600 < 9776


def test_persistent_fp_floor_and_1strike_collapse() -> None:
    """Verify persistent clean-FP fraction a_p/D cannot be reduced by any repeat count r."""
    D, a_p, a_t = 100, 25, 10
    for r in range(1, 11):
        mix = (a_p * (D ** r) + (D - a_p) * (a_t ** r)) / (D ** (r + 1))
        assert mix >= a_p / D
        assert mix <= 1.0
    # 1-strike collapse at m=20 items
    assert 20 * ((100 - 25) ** 20) < 100 ** 20


def test_persistent_repeat_le_cam_vs_witness_crossover() -> None:
    """Verify r-repeat persistent-FP total call LB scales as Omega(r/eps^2) and loses to witness."""
    N, B, a_eff, s_eff, D, r = 10000, 100, 25, 100, 100, 5
    q_tot_lb = math.floor(3 * r * a_eff * (D - a_eff) * N * N / (4 * B * B * (s_eff - a_eff) ** 2))
    # Witness with c_w=2, m_w=100 -> q_w=500, cost=1,000
    assert 2 * 500 < q_tot_lb
    assert q_tot_lb == 12500
