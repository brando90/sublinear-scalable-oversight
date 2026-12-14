"""Check exact critical values, paired test power and shared checkpoint costs."""
import json
import sys
from fractions import Fraction
from math import comb, sqrt
from pathlib import Path

import pytest
from scipy.stats import nct, t

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import power08


def test_binomial_minimality_by_integer_counts():
    def tail(n, k, a, b):
        return Fraction(sum(comb(n, j) * a**j * (b-a)**(n-j)
                            for j in range(k, n+1)), b**n)

    row = power08.ranking()
    pairs, wins = row["independent_pairs"], row["minimum_wins"]
    qualified = [(n, k) for n in range(1, pairs+1) for k in range(1, n+1)
                 if tail(n, k, 1, 2) <= Fraction(1, 60)
                 and tail(n, k, 3, 4) >= Fraction(4, 5)]
    assert qualified[0] == (pairs, wins)
    assert row["size"] == pytest.approx(float(tail(pairs, wins, 1, 2)))
    assert row["power"] == pytest.approx(float(tail(pairs, wins, 3, 4)))
    assert row["tokens"] == 2 * pairs * 24_000_000


def test_two_tails_against_noncentral_t():
    n = 14
    cutoff = t.ppf(1 - 1 / 120, n-1)
    expected = nct.sf(cutoff, n-1, sqrt(n)) + nct.cdf(-cutoff, n-1, sqrt(n))
    assert power08.paired_power(n, 2, 2) == pytest.approx(expected, abs=1e-11)
    # Very small negative-tail probabilities should still yield finite power.
    assert 0.91 < power08.paired_power(4, 4, 1.072) < 0.92


def test_plans_use_paired_sample_sd_and_shared_checkpoints():
    data = {"paired_comparisons": [
        {"contrast": c, "budget": b, "seed_estimates_pp": [1, 1 + i * sqrt(2)]}
        for c in power08.ARMS for i, b in enumerate(power08.BUDGETS, 1)]}
    plan = power08.plan(data)
    json.dumps(plan, allow_nan=False)
    for name, m in plan["matched_t"].items():
        assert m["two_seed_sample_sd_pp"] == pytest.approx([1, 2, 3])
        assert len(m["cases"]) == 9
        for case in m["cases"]:
            sigmas = {"two_seeds": [1, 2, 3], "fixed_2": [2]*3, "fixed_4": [4]*3}
            for n, sd, actual in zip(case["blocks"], sigmas[case["sd_source"]], case["power"]):
                effect = case["effect_pp"]
                assert actual >= 0.8
                assert actual == pytest.approx(power08.paired_power(n, effect, sd))
                assert power08.paired_power(n - 1, effect, sd) < 0.8
            assert case["trajectories"] == (2 if name.endswith("HL") else 5) * max(case["blocks"])
            assert case["tokens"] == case["trajectories"] * 24_000_000
    data["paired_comparisons"].pop()
    with pytest.raises(ValueError):
        power08.plan(data)
    with pytest.raises(ValueError):
        power08.blocks(1, 0)
