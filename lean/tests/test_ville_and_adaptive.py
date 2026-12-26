"""Deterministic numerical cross-checks for Lean 4 Module 12 (VilleAndAdaptive.lean)."""
from __future__ import annotations

import itertools
import math
import random


def test_ville_maximal_exact_tree_enumeration() -> None:
    """Brute-force all 2^q paths (q=8) to verify stoppedRejectMass == anytimePathMass and Ville's bound."""
    D = 100
    a0 = 4
    a_hi = 5
    S = 100
    mT, mF = 180, 95
    assert a_hi * mT + (D - a_hi) * mF <= D * S

    q = 8
    lam = 40 * (S ** q)

    def scaled_wealth(hist: list[bool]) -> int:
        w = 1
        for b in hist:
            w *= mT if b else mF
        return w * (S ** (q - len(hist)))

    def ever_crossed(xs: list[bool]) -> bool:
        hist: list[bool] = []
        if scaled_wealth(hist) >= lam:
            return True
        for b in xs:
            hist = [b] + hist
            if scaled_wealth(hist) >= lam:
                return True
        return False

    def pmf(xs: list[bool]) -> int:
        p = 1
        for b in xs:
            p *= a0 if b else (D - a0)
        return p

    def stopped_mass(h: int, hist: list[bool]) -> int:
        if h == 0:
            return 1 if scaled_wealth(hist) >= lam else 0
        if scaled_wealth(hist) >= lam:
            return D ** h
        return a0 * stopped_mass(h - 1, [True] + hist) + (D - a0) * stopped_mass(h - 1, [False] + hist)

    path_mass = sum(pmf(list(xs)) for xs in itertools.product([True, False], repeat=q) if ever_crossed(list(xs)))
    tree_mass = stopped_mass(q, [])
    assert path_mass == tree_mass
    assert 40 * path_mass <= D ** q


def test_shift_drift_and_multiprobe_separation() -> None:
    """Verify shift drift reversal, multi-probe witness miss contraction, and unverified OR FPR blowup."""
    # Shift drift
    D, a_hi, a0_shift, mT, mF, S = 100, 5, 15, 290, 90, 100
    assert a_hi * mT + (D - a_hi) * mF == D * S
    assert a0_shift * mT + (D - a0_shift) * mF > D * S

    # Multi-probe witness amplification vs unverified OR blowup
    rng = random.Random(20261226)
    for _ in range(50):
        K = rng.randint(1, 5)
        s = rng.randint(1, 99)
        a0 = rng.randint(1, 99)
        miss_prev = (100 - s) ** (K - 1)
        miss_next = (100 - s) ** K
        assert miss_next < 100 * miss_prev
        fp_prev = 100 ** (K - 1) - (100 - a0) ** (K - 1)
        fp_next = 100 ** K - (100 - a0) ** K
        assert 100 * fp_prev < fp_next

    # Concrete witness check
    assert (100 - 20) ** 3 == 512000
    assert 100 ** 3 - (100 - 5) ** 3 == 142625


def test_identity_aware_repeat_vs_witness_crossover() -> None:
    """Verify witness auditing beats both r-repeat per-item census and i.i.d. Le Cam lower bound."""
    N, B, a0, s, D, c_w, s_w, m, r = 10000, 100, 5, 30, 100, 2, 100, 100, 1
    assert D * N <= m * s_w * B
    assert c_w * (5 * m) < r * N
    assert 20 * c_w * m * B * B * (s - a0) ** 2 <= 3 * a0 * (D - a0) * N * N
    # Exact witness miss <= 2^-5 < 0.05
    assert (D * N - s_w * B) ** (5 * m) * (2 ** 5) <= (D * N) ** (5 * m)
    q_lecam_lb = math.floor(3 * a0 * (D - a0) * N * N / (4 * B * B * (s - a0) ** 2))
    assert c_w * (5 * m) < q_lecam_lb
