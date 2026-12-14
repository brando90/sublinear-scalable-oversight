"""Deterministic boundary, reference and replay checks for Experiment 07."""
import json
import math
import sys
from fractions import Fraction as F
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import fleets as fl
import scaling as sc


def test_clean_blind_oracle_and_strict_ties():
    assert sc.cutoff(10, F(1, 10), F(3, 10)) == 2
    assert sc.hit_prob(0, 1) == 0 and sc.hit_prob(1, 1) == 1
    assert sc.hit_prob(10, 0) == 0 and sc.hit_budget(.95, 1) == 1
    assert np.isnan(sc.first_feasible(np.array([.1]), np.array([.1]), .95, .05))
    assert sc.first_feasible(np.array([.99, .95, .1]), np.array([.1, .05, 0]), .95, .05) == 2
    assert sc.rates("A") == (F(410, 39360), F(8063, 39360))
    assert math.ceil(20/(sc.rates("A")[1]-sc.ALPHA)**2) == 530


@pytest.mark.parametrize("n", [6, 7, 50, 89, 100, 4532, 10**6])
def test_pointer_and_exact_first_hit(n):
    for hidden in (0, n//2, n-1):
        assert set(np.flatnonzero(sc.pointer_bad(n, hidden))) == {(hidden-j) % n for j in range(4)}
    for width in (1, 4):
        q = int(sc.hit_budget(.95, width/n))
        assert sc.hit_prob(q-1, width/n) < .95 <= sc.hit_prob(q, width/n)
        assert 20*q*width >= 19*n


def test_triplet_mixture_and_deff():
    assert 1 + 2*sc.RHO == F(2550242, 1000000)
    for x in (0, sc.ALPHA, sc.S, 1):
        assert sc.majority(x, 1) == x
        assert sc.majority(x, 0) == 3*x**2*(1-x)+x**3
        both = sc.RHO*x + (1-sc.RHO)*x*x
        assert both-x*x == sc.RHO*x*(1-x)


def test_bootstrap_order_and_streams():
    # For a two-point empirical distribution the first resampled rank is
    # the smaller item with probability 3/4, the maximum with probability 1/4.
    for k, p in [(1, .75), (2, .25)]:
        ranks = sc.bootstrap_ranks(np.array([2, 5]), k, fl.stream(7, k))
        assert abs(np.mean(ranks == 2)-p) < .04
    xs = [fl.stream(i, 100, 0, 0).random(20) for i in range(4)]
    assert len({x.tobytes() for x in xs}) == 4
    assert np.array_equal(xs[1], fl.stream(1, 100, 0, 0).random(20))


def test_fits_and_censoring():
    for power in (0, 1):
        y = 3*np.array(fl.SIZES)**power
        fit = sc.fit(y, np.tile(y, (5, 1)))
        assert fit["beta"] == pytest.approx(power)
        assert fit["c"] == pytest.approx(3.)
        assert fit["first_upper"] == (1000 if power else None)
    assert sc.fit([1, 1, 1, 1, np.nan], np.ones((5, 5)))["gate"] == "NOT_ESTABLISHED"


def receipt(name):
    return json.loads((fl.OUT / name).read_text())


def table(name):
    import csv
    with (fl.OUT / name).open() as f:
        return list(csv.DictReader(f))


def test_input_pins_and_file_sizes():
    p = receipt("input_provenance.json")
    for path, sha in p["sources"].items():
        assert fl.digest((ROOT.parents[1] / path).read_bytes()) == sha
    rows = table("real_sizes.csv")
    assert len(rows) == 51 and rows[-1]["K"] == "4532"
    assert all(r["K"] == r["parsed"] for r in rows)
    assert sorted(int(r["K"]) for r in rows[:-1])[-3:] == [49, 61, 89]
    for row in rows:
        n = int(row["K"])
        assert float(row["model_q10"]) == pytest.approx(1-(1-4/n)**10)
        assert abs(int(row["hits_q10"])/sc.T - float(row["model_q10"])) < .02


def test_dense_population_minimum_by_exact_binomial_sum():
    for rule in ("A", "independent3", "correlated"):
        p0, p1 = sc.rates(rule)
        minimum, _, _ = sc.select(rule, 100)
        for q in range(1, minimum+1):
            cutoff = sc.cutoff(q, p0, p1)
            d, a = [sum(math.comb(q, k)*p**k*(1-p)**(q-k)
                        for k in range(cutoff+1, q+1)) for p in (p1, p0)]
            assert (d >= F(19, 20) and a <= F(1, 20)) == (q == minimum)


def test_budget_replay_including_misses():
    rows = table("budgets.csv")
    assert len(rows) == 2*len(fl.SIZES)*len(sc.RULES)
    fits = receipt("fits.json")
    for rule in sc.RULES:
        values, samples = [], []
        for n in fl.SIZES:
            exact, selected, boot = sc.select(rule, n)
            values.append(selected[0]["q"])
            samples.append(boot)
            for choice in selected:
                r, = [r for r in rows if r["rule"] == rule and int(r["N"]) == n
                      and int(r["target"]) == choice["target"]]
                assert int(r["model_q95"]) == exact
                assert all(str(v) == r[k] for k, v in choice.items())
                assert choice["validation_detection"] >= choice["target"]
                assert choice["validation_alarm"] <= sc.T-choice["target"]
                passed = int(r["test_detection"]) >= 9500 and int(r["test_alarm"]) <= 500
                assert r["passes"] == str(passed)
        fit = sc.fit(values, np.array(samples).T)
        assert fits[rule]["ci"] == pytest.approx(fit["ci"])
        assert fits[rule]["beta"] == pytest.approx(np.polyfit(np.log(fl.SIZES), np.log(values), 1)[0])
    assert sum(r["passes"] == "True" for r in rows if int(r["target"]) == 9500) == 19
    assert all(r["passes"] == "True" for r in rows if int(r["target"]) == 9600)


def test_access_costs_and_noisy_limit():
    fits = receipt("fits.json")
    q = np.array(fits["A"]["values"])
    hub = np.array(fl.SIZES)//4532
    local = np.array(fits["local_reads"]["values"])
    assert fits["cached_reads"]["values"] == pytest.approx(local+hub)
    assert fits["uncached_reads"]["values"] == pytest.approx(local+hub*q)
    assert fits["uncached_reads"]["first_lower"] == 100000
    assert fits["correlated_calls"]["first_upper"] is None
    for row in receipt("noisy_single.json"):
        assert row["model_detection"]-row["model_alarm"] <= row["advantage_bound"] < .9
        assert not row["passes"]


def test_fleet_hashes_and_held_out_replay():
    # Identities and masks depend on the pool length, not the content of cone metadata.
    for row in receipt("fleets.json"):
        n = row["N"]
        mask, replay = fl.fleet(n, np.zeros(5056))
        for key in ("ids_sha256", "mask_sha256", "hidden_slot"):
            assert row[key] == replay[key]
        assert mask.sum() == 3*n//10
        for r in table("budgets.csv"):
            if int(r["N"]) == n:
                test = sc.evaluate(r["rule"], mask, int(r["q"]))
                assert all(str(v) == r[k] for k, v in test.items())


def test_lean_evidence():
    proof = receipt("lean_check.json")
    assert proof["outcome"] == "passed" and len(proof["axioms"]) == 4
    assert all(set(v) <= {"propext", "Quot.sound", "Classical.choice"}
               for v in proof["axioms"].values())


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_small_pointer_saturates(n):
    assert sc.hit_rate(n, 4) == 1
    assert sc.pointer_bad(n, 0).all()
    model, choices, boot = sc.select("pointer", n)
    assert model == 1 and all(c["q"] == 1 for c in choices)
    assert np.all(boot == 1)
    assert sc.evaluate("pointer", np.zeros(n, dtype=bool), 1)["test_detection"] == sc.T


def test_no_smaller_empirical_budget_meets_both_targets():
    """Replay raw Bernoulli decisions, independent of the selection order statistics."""
    for row in table("budgets.csv"):
        rule, n, q = row["rule"], int(row["N"]), int(row["q"])
        seed = (1, n, sc.RULES.index(rule))
        u, v = [fl.stream(*seed, i).random(sc.T) for i in range(2)]
        target = int(row["target"])
        if rule in ("B", "pointer"):
            # One-hit detection is monotone, so checking q-1 rules out all smaller q.
            p = (1 if rule == "B" else 4)/n
            assert (u < sc.hit_prob(q-1, p)).sum() < target
        else:
            d, a = sc.dense_tails(rule)
            # Midpoint tests can lose power. Check all q' strictly below q.
            for pd, pa in zip(d[:q-1], a[:q-1]):
                assert (u < pd).sum() < target or (v < pa).sum() > sc.T-target


def test_file_averages_and_power_law_residuals():
    files = table("real_sizes.csv")[:-1]
    for key, avg in receipt("file_averages.json").items():
        group = [r for r in files if key == "all_files" or 6 <= int(r["K"]) <= 50]
        assert avg["detections"] == sum(int(r["hits_q10"]) for r in group)
        assert avg["trials"] == len(group)*sc.T
        assert avg["normal_ci"][0] < avg["estimate"] < avg["normal_ci"][1]
    fits = receipt("fits.json")
    for row in fits.values():
        predicted = row["c"]*np.array(fl.SIZES)**row["beta"]
        assert np.log(row["values"]/predicted) == pytest.approx(row["log_residuals"])
    assert round(max(np.exp(np.abs(fits["uncached_reads"]["log_residuals"]))), 2) == 2.30
