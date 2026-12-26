"""Deterministic numerical verification of InformationLowerBound.lean theorems."""
from __future__ import annotations

import itertools
import numpy as np


def pmf(a: int, D: int, bits: tuple[int, ...]) -> int:
    v = 1
    for b in bits:
        v *= a if b == 1 else (D - a)
    return v


def comp_pmf(a: int, D: int, bits: tuple[int, ...]) -> int:
    v = 1
    for b in bits:
        v *= (D - a) if b == 1 else a
    return v


def test_le_cam_and_chi2_exact_small_q() -> None:
    rng = np.random.default_rng(20261225)
    for _ in range(120):
        D = int(rng.integers(5, 25))
        a0 = int(rng.integers(1, D))
        a1 = int(rng.integers(0, D + 1))
        q = int(rng.integers(1, 6))
        M = a0 * (D - a0)
        all_bits = list(itertools.product([0, 1], repeat=q))

        s_pmf = sum(pmf(a0, D, b) for b in all_bits)
        assert s_pmf == D ** q

        l1 = sum(abs(pmf(a1, D, b) - pmf(a0, D, b)) for b in all_bits)
        chi2_int = sum(comp_pmf(a0, D, b) * (pmf(a1, D, b) - pmf(a0, D, b)) ** 2 for b in all_bits)
        expected_chi2 = (D ** q) * ((M + (a1 - a0) ** 2) ** q - M ** q)
        assert chi2_int == expected_chi2
        assert (M ** q) * (l1 ** 2) <= (D ** (2 * q)) * ((M + (a1 - a0) ** 2) ** q - M ** q)

        # Random arbitrary decision rule T : {0,1}^q -> {0,1}
        T = {b: int(rng.integers(0, 2)) for b in all_bits}
        fp = sum(pmf(a0, D, b) for b in all_bits if T[b] == 1)
        fn = sum(pmf(a1, D, b) for b in all_bits if T[b] == 0)
        assert 2 * (fp + fn) + l1 >= 2 * (D ** q)


def test_bernoulli_upper_int() -> None:
    rng = np.random.default_rng(20261226)
    for _ in range(500):
        M = int(rng.integers(10, 1000))
        q = int(rng.integers(0, 20))
        max_delta = (M - 1) // max(1, q)
        delta = int(rng.integers(0, max(1, max_delta + 1)))
        if q * delta < M:
            assert ((M + delta) ** q) * (M - q * delta) <= M ** (q + 1)


def test_noisy_it_lower_bound_and_unconditional_separation() -> None:
    # At alpha = 0.05, s = 0.80, eps = 0.01 (N=100, B=1, D=100):
    # 3 * a0 * (D - a0) * N^2 = 3 * 5 * 95 * 10000 = 14,250,000
    # 4 * B^2 * (s - a0)^2 = 4 * 1 * 5625 = 22,500
    # => q > 14,250,000 / 22,500 = 633.33 => q >= 634 for ANY decision rule T!
    lhs = 3 * 5 * 95 * (100 ** 2)
    rhs_coef = 4 * (1 ** 2) * ((80 - 5) ** 2)
    assert lhs // rhs_coef == 633
    assert 633 * rhs_coef < lhs < 634 * rhs_coef

    # Unconditional separation witness at N=1000, B=1, a0=5, s=80, D=100, c_w=5, C1=3, s_w=95, q_w=3157:
    assert 3157 * 1 * 95 <= 3 * 1000 * 100
    assert 4 * 5 * 3 * 100 * 1 * ((80 - 5) ** 2) <= 3 * 1000 * 5 * 95 * 95
    # Implies for any 95%/5% noisy rule T, q_noisy > 5 * 3157 = 15,785
    min_q_noisy = (3 * 5 * 95 * (1000 ** 2)) // (4 * (1 ** 2) * ((80 - 5) ** 2)) + 1
    assert 5 * 3157 < min_q_noisy
