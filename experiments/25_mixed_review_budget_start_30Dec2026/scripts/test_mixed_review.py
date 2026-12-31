"""Guard exact acceptance, especially when the supported group is exhausted."""
import importlib.util
from pathlib import Path

import pytest


def module(name):
    spec = importlib.util.spec_from_file_location("mixed_"+name, Path(__file__).with_name(name+".py"))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


solve = module("budget")
check = module("verify_numbers")


def test_frontier_keeps_last_point_on_plateau():
    # Counterexample found by checking a proposed dual against all affordable pairs.
    assert solve.frontier(50, 8, 5, 79) == [(42, 7), (39, 8)]
    faulty = dict(H=8, K=1, c=5, mixed=80, fixed=80,
                  quotas=[[40, 8, "1"]], adversary=[[0, "14/15"], [1, "1/15"]])
    with pytest.raises(AssertionError):
        check.verify(faulty)
    corrected = solve.optimize(50, 8, 1, 5)
    check.verify(corrected)
    assert corrected["mixed"] == 79


def test_both_orientations():
    assert check.explicit() == (3696, 165688)


def test_strict_dual_at_threshold():
    # At the exact budget the dual must not be accepted as a proof of impossibility.
    result = solve.optimize(50, 8, 1, 1)
    check.verify(result)
    result["mixed"] += 1
    result["fixed"] += 1
    with pytest.raises(AssertionError):
        check.verify(result)


def test_small_integer_certificate_in_lean_example():
    """Same preset K=5 cell, with shorter weights than the LP returned."""
    from fractions import Fraction

    row = dict(H=8, K=5, c=10, fixed=50, mixed=48,
               quotas=[[28, 2, "6/17"], [18, 3, "10/17"], [8, 4, "1/17"]],
               adversary=[[2, "1/3"], [3, "1/6"], [4, "1/3"], [5, "1/6"]])
    assert check.verify(row) == (Fraction(1247, 24990), Fraction(2123, 41328))
