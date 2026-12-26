"""Deterministic exact integer/rational verification of ChernoffAndWitness.lean."""
import math
import random


def binom_sum_int(a: int, D: int, q: int, f) -> int:
    return sum(math.comb(q, k) * (a ** k) * ((D - a) ** (q - k)) * f(k) for k in range(q + 1))


def hyper_miss_num(N: int, B: int, q: int) -> int:
    res = 1
    for i in range(q):
        res *= max(0, N - B - i)
    return res


def hyper_den(N: int, q: int) -> int:
    res = 1
    for i in range(q):
        res *= (N - i)
    return res


def test_chernoff_mgf_and_tails_1000_seeded():
    rng = random.Random(20261225)
    for _ in range(400):
        D = rng.randint(2, 25)
        a = rng.randint(0, D)
        u = rng.randint(1, 5)
        q = rng.randint(0, 12)
        t = rng.randint(0, q)
        assert binom_sum_int(a, D, q, lambda k: u ** k) == (u * a + (D - a)) ** q
        assert binom_sum_int(a, D, q, lambda k: u ** (q - k)) == (a + u * (D - a)) ** q
        upper = binom_sum_int(a, D, q, lambda k: 1 if k >= t else 0)
        assert (u ** t) * upper <= (u * a + (D - a)) ** q
        lower = binom_sum_int(a, D, q, lambda k: 1 if k <= t else 0)
        assert (u ** (q - t)) * lower <= (a + u * (D - a)) ** q


def test_majority_block_amplification():
    for R in range(0, 26):
        maj = binom_sum_int(1, 4, R, lambda k: 1 if 2 * k >= R else 0)
        assert (2 ** R) * maj <= 7 ** R


def test_hypergeometric_dominance_and_certainty_300_seeded():
    rng = random.Random(20261225 + 1)
    for _ in range(300):
        N = rng.randint(1, 30)
        B = rng.randint(0, N)
        q = rng.randint(0, N)
        assert hyper_miss_num(N, B, q) * (N ** q) <= ((N - B) ** q) * hyper_den(N, q)
        if q > N - B:
            assert hyper_miss_num(N, B, q) == 0


def test_witness_zero_fp_and_margin_transfer_300_seeded():
    rng = random.Random(20261225 + 2)
    for _ in range(300):
        D = rng.randint(4, 30)
        a0_p = rng.randint(0, D - 3)
        a0 = rng.randint(a0_p, D - 2)
        a1 = rng.randint(a0 + 1, D - 1)
        a1_p = rng.randint(a1, D)
        q = rng.randint(1, 15)
        assert binom_sum_int(0, D, q, lambda k: 1 if k >= 1 else 0) == 0
        lhs0 = q * (a1 - a0) ** 2 * binom_sum_int(a0_p, D, q, lambda k: 1 if 2 * D * k > q * (a0 + a1) else 0)
        lhs1 = q * (a1 - a0) ** 2 * binom_sum_int(a1_p, D, q, lambda k: 1 if 2 * D * k <= q * (a0 + a1) else 0)
        rhs = (D ** 2) * (D ** q)
        assert lhs0 <= rhs
        assert lhs1 <= rhs
