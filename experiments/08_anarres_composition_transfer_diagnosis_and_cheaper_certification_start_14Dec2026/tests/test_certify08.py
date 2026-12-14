"""Adversarial completions, sequential algebra and read-only replay checks."""
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
import certify08 as c
import run08
from inputs08 import ROOT, audit, release, sha, verify

MODEL = {"coefficients": [0, 0, 0, -.1, .3],
         "standardizers": dict.fromkeys(["log_joint_signal_density", "signal_coverage"],
                                         {"mean": 0, "sd": 1})}


def test_coupling_encloses_extremes_and_census():
    # All 33 possible mass numerators (including unattainable ones), two unread
    # groups, min or max tokens. Hand-compute reference in original integer units.
    extra = np.array(list(product(range(33), (1, c.CAP), range(33), (1, c.CAP))))
    x, u, y, v = extra.T
    for base in (0, 1, 16, 32):
        seen = np.array([[base, 41234]] * 254)
        sums = c.normalize(seen).sum(axis=0)
        l, h = c.coupled(MODEL, sums, np.array(254))
        a = 254*base + x + y
        b = 254*base**2 + x*x + y*y
        tokens = 254*41234 + u + v
        value = audit.ranking(MODEL, a, b, tokens, 256)
        assert np.all((l - 1e-12 <= value) & (value <= h + 1e-12))
        if base:
            full = np.array([a, b, tokens]).T / [32, 1024, c.CAP]
            lo, hi = c.coupled(MODEL, full, np.array(256))
            np.testing.assert_allclose(lo, value, atol=1e-12)
            np.testing.assert_allclose(hi, value, atol=1e-12)


def test_strict_and_empty_intersections_and_first_stop():
    high = np.array([[5, 5, 2, 1], [4, 2, 1, 1], [1, 2, 3, 1]])
    low = np.array([[5, 4, 1, 0], [3, 2, 0, 0], [1, 1, 3, 2]])
    # Third row has an impossible rival box, even though candidate 2 is separated.
    assert c.separate(np.array([0, 0, 2]), low, high).tolist() == [-1, 0, -1]
    idx, winner = run08.first(np.array([[-1, 3, 2], [0, 1, 1], [-1, -1, 1]]))
    assert idx.tolist() == [1, 0, 2] and winner.tolist() == [3, 0, 1]
    assert run08.counts(np.full(5000, -1), 1)["wrong_per_issued"] is None
    assert not run08.counts(np.full(5000, -1), 1)["meets_rates"]
    assert run08.counts(np.array([-1, 1, 1, 3]), 1)["wrong_per_issued"] == 1/3


def test_sequence_against_conditional_increment_sum():
    # Sum the scalar conditional residual at the true mean, then move to each
    # boundary. This checks the inversion including unequal stratum means.
    rng = np.random.default_rng(20261214)
    for strata in (1, 4):
        n = 256 // strata
        z = rng.random((n, strata)) * .4 + np.linspace(.05, .55, strata)
        looks = np.array([64, 128, 192, 252])
        lo, hi = c.sequence(z[None, :, :, None, None], looks)
        for k, q in enumerate(looks):
            dev, penalty, coef = 0., 0., 0.
            for i in range(q//strata):
                for j in range(strata):
                    h = z[:i, j].mean() if i else .5
                    dev += z[i, j] - z[i:, j].mean()
                    penalty += (z[i, j]-h)**2
                    coef += n/(n-i)
            width = (np.log(40)+(np.log(2)-.5)*penalty)/.5
            expected = z.mean() + (dev + np.array([-width, width])) / coef
            np.testing.assert_allclose([lo.ravel()[k], hi.ravel()[k]], np.clip(expected, 0, 1),
                                       atol=2e-12, rtol=0)
    u = np.linspace(-1, 1, 10001)
    assert (np.log1p(u/2) >= u/2 - (np.log(2)-.5)*u*u - 1e-15).all()


def test_projection_includes_truth_and_uses_paired_differences():
    x = np.random.default_rng(20261214).random((20, 4, 3))
    target = c.streams(x, True)
    low, high = c.project(target, target)
    np.testing.assert_allclose(low, x, atol=1e-15)
    np.testing.assert_allclose(high, x, atol=1e-15)
    # First cell known, other cell marginals unconstrained. Exact differences suffice.
    l, h = target.copy(), target.copy()
    l[:, 1:4] = 0.
    h[:, 1:4] = 1.
    lo, hi = c.project(l, h)
    np.testing.assert_allclose(lo, x, atol=1e-15)
    np.testing.assert_allclose(hi, x, atol=1e-15)


def test_matching_and_gradient():
    rng = np.random.default_rng(20261214)
    ranks = np.stack([rng.permutation(256) for _ in range(4)])
    for design in c.DESIGNS:
        orders = c.orders(rng, 3, design, ranks)
        assert np.all(np.sort(orders.reshape(3, -1, 4), axis=1) == np.arange(256)[:, None])
        if design != "independent":
            indices = np.argsort(ranks, axis=1)[np.arange(4), orders]
            assert (indices == indices[..., :1]).all()
            if design == "quartiles":
                assert (indices//64 == np.arange(4)[:, None]).all()
    def value(point):
        a, b, t = point
        return audit.score(MODEL, 1e6 * 32 * a / (7 * c.CAP * t), a*a/b)
    x = np.array([.35, .22, .75])
    direct = [(value(x+step) - value(x-step))/2e-6 for step in np.eye(3)*1e-6]
    np.testing.assert_allclose(c.gradient(MODEL, x), direct, atol=1e-9)


@pytest.mark.skipif(not ROOT.exists(), reason="needs pinned Anarres checkout")
def test_prefix_invariance_and_seed_replay():
    model, groups, ranks, receipt = verify(ROOT)
    assert receipt["protocol_sha256"] == sha(HERE / "PROTOCOL.md")
    saved = release.read(HERE / "results/inputs.json")
    assert all(receipt[k] == saved[k] for k in receipt)
    seeds = np.random.SeedSequence(run08.SEED).spawn(14)
    with np.load(HERE / "results/panels.npz", allow_pickle=False) as ledger:
        for i, design in enumerate(c.DESIGNS):
            rng = np.random.default_rng(seeds[9 + 2*i])
            panel = groups[np.arange(4), c.orders(rng, 6, design, ranks)]
            strata = panel.shape[2]
            prefix = f"{design}_test_"
            looks = ledger[prefix+"looks"]
            replay = c.decisions(model, panel, looks, i != 0)
            for key, arr in replay.items():
                np.testing.assert_allclose(arr, ledger[prefix+key][:6], atol=1e-12, rtol=0)
            # Force a new continuation, keeping all first-half records identical.
            panel[:, 128//strata:] = [[32, 1], [0, 1], [16, 1000], [8, c.CAP]]
            changed = c.decisions(model, panel, looks, i != 0)
            for key in (*run08.RULES, "plugin", "tokens"):
                np.testing.assert_array_equal(changed[key][:, looks <= 128], replay[key][:, looks <= 128])
            for key in ("delta", "gaps", "se"):
                np.testing.assert_array_equal(changed[key], replay[key])


def test_all_archived_panel_counts():
    rows = release.table(HERE / "results/certification.csv")
    assert len(rows) == 2 * (3*(15+15+14) + 6)
    with np.load(HERE / "results/panels.npz", allow_pickle=False) as ledger:
        for row in rows:
            key = row["design"]+"_"+row["split"]+"_"
            looks, rule = ledger[key+"looks"], row["rule"]
            pos = list(looks).index(int(row["q"]))
            labels = ledger[key+rule]
            if rule in run08.RULES:
                idx, first = run08.first(labels)
                labels = np.where(idx <= pos, first, -1)
            elif rule == "plugin":
                labels = labels[:, pos]
            assert len(labels) == int(row["n"]) == 5000
            # HL is the original full forecast winner, independently replayed above.
            assert (labels == 1).sum() == int(row["correct"])
            assert (labels == -1).sum() == int(row["abstain"])
            assert ((labels != 1) & (labels != -1)).sum() == int(row["wrong"])


def test_posthoc_log_bound_and_feasible_completion():
    from fractions import Fraction
    from math import log
    import witness08
    for a in range(11, 41):
        bound = witness08.log_lower(Fraction(a, 10))
        assert isinstance(bound, Fraction)
        assert 0 < float(bound) <= log(a/10) + 1e-15
    group = [dict(sample_index=i, truncated=False, num_tokens=128, math_correct=i < 4)
             for i in range(8)]
    assert release.group(group) == (32, 1024)
    result = release.read(HERE / "results/obstruction.json")
    assert Fraction(result["lower_HH_minus_changed_HL"]) > Fraction(1, 200)
    if ROOT.exists():
        groups, _ = release.load_groups(ROOT / release.MATH)
        assert result == witness08.obstruction(ROOT / release.MATH, groups)


def test_empty_intersection_abstains_until_census():
    looks = np.array([128, 240, 256])
    choice = np.ones((3, 3), dtype=int)
    lo = np.broadcast_to([0., 1., 0., 0.], (3, 3, 4)).copy()
    hi = lo.copy()
    lo[0, 0, 2] = np.inf
    hi[0, 0, 2] = -np.inf
    empty = np.zeros((3, 3), bool)
    empty[1, 0] = True
    result = c.sequential_pick(choice, (lo, hi), empty, looks, choice)
    assert result.tolist() == [[-1, -1, 1], [-1, -1, 1], [1, 1, 1]]


def test_saved_stopping_costs():
    with np.load(HERE / "results/panels.npz", allow_pickle=False) as ledger:
        for r in release.table(HERE / "results/stopping.csv"):
            key = r["design"]+"_"+r["split"]+"_"
            choices = ledger[key+r["rule"]]
            assert (choices[:, -1] == 1).all()
            idx = np.argmax(choices >= 0, axis=1)
            q = ledger[key+"looks"][idx]
            tokens = ledger[key+"tokens"]
            assert (tokens[:, -1] == 73886662).all()
            cost = tokens[np.arange(len(idx)), idx] / 73886662
            np.testing.assert_allclose(
                [q.mean(), q.std(ddof=1), cost.mean(), *np.percentile(cost, [2.5, 97.5])],
                [float(r[k]) for k in ("mean_q", "sd_q", "token_share", "p025", "p975")],
                rtol=0, atol=2e-8)
