"""Exact controls and an end-to-end comparison with the pinned release."""
import json
import sys
from fractions import Fraction
from itertools import combinations, product
from math import comb
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from audit import (GRID, SEED, bounds, certified, choose, coordinates, curve, environments,
                   evaluate, gate, interval, ranking, select)
from release import CELLS, G, MATH, N, group, load_forecast, read, table
from run import run, save, scenarios

RESULT = read(ROOT / "results/audit.json")
TEST_ROOT = Path.home() / "anarres-readonly"
# Synthetic coefficients with the same monotonicity as the frozen model.
MODEL = {"coefficients": [0, 0, 0, -1, 1],
         "standardizers": dict.fromkeys(["log_joint_signal_density", "signal_coverage"],
                                        {"mean": 0, "sd": 1})}


def responses(successes, truncated=()):
    return [{"sample_index": i, "truncated": i in truncated, "math_correct": i < successes,
             "num_tokens": 10} for i in range(G)]


def test_leave_one_out():
    # Four ones, four zeros. Each differs by 4/7. Truncated rows still affect peers.
    assert group(responses(4)) == (32, 80)
    assert group(responses(4, [2])) == (28, 80)
    assert group(responses(0)) == group(responses(8)) == (0, 80)
    with pytest.raises(ValueError):
        group(responses(4)[:-1])
    for s, flags in product(range(G+1), product([False, True], repeat=G)):
        rows = responses(s, [i for i, flag in enumerate(flags) if flag])
        expected = sum(abs(int(row["math_correct"]) -
                           Fraction(sum(other["math_correct"] for other in rows if other is not row), 7))
                       for row in rows if not row["truncated"])
        assert group(rows)[0] == 7 * expected


def test_coordinates_cost_and_ties():
    rho, h = coordinates(np.array([7, 0]), np.array([49, 0]), np.array([100, 50]), 2)
    assert rho.tolist() == [10000, 0] and h.tolist() == [.5, 0]
    scores = np.array([[-np.inf]*4, [2., 2., 1., 1.], [-np.inf, 0., 2., 1.]])
    winners, fallback = choose(scores)
    assert winners.tolist() == [1, 0, 2] and fallback.tolist() == [True, False, False]
    assert certified(winners, scores, scores).tolist() == [False, False, True]


def test_interval_contains_adversarial_completions():
    # Include every possible extra mass7 and both token extremes for one unread group.
    for q, a, b, t in [(255, 0, 0, 255), (255, 1, 1, 500), (255, 32*255, 1024*255, 98304*255)]:
        lo, hi = bounds(MODEL, np.array(a), np.array(b), np.array(t), q)
        for x, tokens in product(range(33), [1, G * 12288]):
            value = ranking(MODEL, np.array(a+x), np.array(b+x*x), np.array(t+tokens), N)
            assert lo - 1e-12 <= value <= hi + 1e-12
    with pytest.raises(ValueError):
        bounds({**MODEL, "coefficients": [0, 0, 0, 1, 1]}, 1, 1, 1, N)


def test_counting_and_lower_bound():
    for n in range(1, 9):
        for b in range(n+1):
            for k in range(n+1):
                samples = list(combinations(range(n), k))
                assert len(samples) == comb(n, k)
                assert sum(all(j < b for j in s) for s in samples) == comb(b, k)
    obs = np.array(RESULT["observed_pp"])
    rows = environments(np.array([2, 4, 1, 0]), np.ones(4), obs)["rows"]
    assert [r["successes"] for r in rows] == [1, 3, 3, 1]
    assert all(1 - r["successes"]/r["n"] == r["failure_lower"] for r in rows)
    # A scoring rule preferring a bad cell need not attain the bound.
    assert environments(np.array([4, 2, 1, 0]), np.ones(4), obs)["rows"][-1]["successes"] == 0


def test_regret_requires_all_budgets():
    obs = np.array([[2, 1, 0, 0], [2, 1, 1, 0], [1, 1, 1, 0]])
    r = evaluate(np.arange(4), 0, obs)
    assert r["successes"] == 2
    assert r["regret_pp"] == [1.25, 1, .25]
    assert r["mean_max_pp"] == 1.25


def test_gate_has_no_test_selection():
    low, left, right = interval(100, 100)
    assert low == pytest.approx(.05**.01) and left == pytest.approx(.025**.01) and right == 1
    assert interval(0, 10)[0] == 0
    val = [{"q": 16, "lower": .949}, {"q": 32, "lower": .95}]
    q = select(val, "lower")
    assert q == 32
    assert not gate(q, [{"q": 16, "lower": .99}, {"q": 32, "lower": .93}], "lower")["supported"]
    assert not gate(None, [], "lower")["supported"]


def test_observations_cannot_change_choices():
    pairs = np.array([[int(r["mass_times_seven"]), int(r["generated_action_tokens"])]
                      for r in table(ROOT / "results/groups.csv")]).reshape(4, N, 2)
    obs = np.array(RESULT["observed_pp"])
    mass, tokens = pairs.transpose(2, 0, 1)
    full = ranking(MODEL, mass.sum(1), (mass**2).sum(1), tokens.sum(1), N).argmax()
    a, b = [curve(MODEL, pairs, full, data, SEED, trials=75) for data in (obs, -obs)]
    assert [r["q"] for r in a] == list(GRID)
    assert [r["counts"] for r in a] == [r["counts"] for r in b]
    assert a[0]["mean_pp"] != b[0]["mean_pp"]


def test_receipts_and_derived_costs():
    rows = table(ROOT / "results/curves.csv")
    assert len(rows) == 2 * len(GRID)
    for row in rows:
        assert sum(json.loads(row["counts"])) == int(row["n"])
        assert int(row["certified"]) <= int(row["match"])
        assert int(row["successes"]) == int(row["match"])
        if int(row["q"]) == 256:
            assert float(row["cost"]) == 1 and int(row["match"]) == 10000
            assert float(row["mean_pp"]) == pytest.approx(RESULT["baselines"]["full"]["mean_pp"])
    case = scenarios(48)
    assert (case["equivalent_calls"] - 3) / 2.55 < 192 <= case["equivalent_calls"] / 2.55
    assert case["min_q_for_95pct"] == {"ideal": 244, "astra": None, "blind": None}
    assert all(r["forecast_utility_pp"] < 0 < r["observed_utility_pp"]
               for r in RESULT["release"]["composition_transfer"])
    assert [r["retained"] for r in RESULT["vero"]["rows"]] == [0, 1, 2, 1]


@pytest.mark.skipif(not TEST_ROOT.exists(), reason="pinned Anarres checkout unavailable")
def test_release_replay_is_identical(tmp_path):
    assert load_forecast(TEST_ROOT / MATH)["uses_14b_rl_or_heldout_evaluation"] is False
    data, streams, groups = run(TEST_ROOT)
    save(tmp_path, data, streams, groups)
    for filename in ("audit.json", "curves.csv", "groups.csv"):
        assert (tmp_path / filename).read_bytes() == (ROOT / "results" / filename).read_bytes()
    assert data["gates"]["H1"]["q"] == 48 and data["gates"]["H2"]["q"] == 254
    assert data["baselines"]["full"] == data["baselines"]["fixed_HL"]
    assert CELLS[data["baselines"]["full"]["counts"].index(1)] == "HL"


def test_scale_overlap_is_separate_from_evaluation_overlap():
    split = RESULT["posthoc_split_checks"]
    assert split["exact_overlap"] == 0 and split["evaluation_ids"] == 1000
    assert split["8b_14b_shared"] == split["train_scales_14b_shared"] == 350
    assert sum(split["reuse_by_14b_cell"].values()) == 350
    assert split["near_duplicates"]["0.7"] == 14
    assert split["restricted_14b_endpoint_best"] == "HL"


def test_mixture_refit_is_distinct():
    posthoc = RESULT["mixture_check"]["posthoc_pre14b_forecast_pp"]
    frozen = [r["forecast_utility_pp"] for r in RESULT["release"]["composition_transfer"]]
    assert len(posthoc) == len(frozen) == 3
    assert all(a < b < 0 for a, b in zip(posthoc, frozen))


def test_vero_support_and_readiness_are_separate():
    vero = RESULT["vero"]
    assert vero["totals"]["specification_groups"] == 694
    assert vero["attempt_outcomes"] == {"integrity_failure": 1, "scored": 31}
    assert vero["support"]["passes_support_gate"] and vero["readiness"]["passes_readiness_gate"]
    assert [r["posthoc_support"] for r in vero["rows"]] == [0, 5, 4, 1]
    assert [r["posthoc_readiness"] for r in vero["rows"]] == [0, 1, 2, 1]
