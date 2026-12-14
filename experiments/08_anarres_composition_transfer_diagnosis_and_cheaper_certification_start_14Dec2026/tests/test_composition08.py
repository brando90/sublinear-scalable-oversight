"""Falsification controls for the composition and scale validation folds."""
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import composition08 as comp

BASE = Path.home() / "anarres-readonly/experiments/mathematics/environment-utility"


def test_ranks_and_gate_boundaries():
    truth = [1., 2., 3., 4., 5.]
    good = comp.metrics(truth, truth)
    assert good["choice"] == "UNIFORM" and good["hit"] == 1
    assert good["regret_pp"] == good["mae_pp"] == good["bias_pp"] == 0
    assert good["spearman"] == pytest.approx(1)
    bad = comp.metrics(truth[::-1], truth)
    assert bad["choice"] == "HH" and bad["hit"] == 0
    assert bad["regret_pp"] == 4 and bad["spearman"] == pytest.approx(-1)
    tied = comp.metrics([3.] * 5, truth)
    assert tied["choice"] == "HH" and tied["spearman"] is None
    assert comp.metrics([1, 2, 3, 4], [1, 4, 2, 4])["hit"] == 1
    assert comp.summarize([good], 1., 2.)["split_pass"]
    assert not comp.summarize([good], 0., 1.)["split_pass"]
    assert not comp.summarize([good], 1., 2.01)["split_pass"]
    assert not comp.summarize([tied, good], 2., 2.)["split_pass"]


def test_unit_ridge_and_difficulty_weights():
    # Single nonconstant training input [-1,1], centered targets [-3,3].
    # Slope 6/(2+1)=2. Test-only variation in constant columns stays masked.
    train = np.array([[0, -1, 0, 0, 0, .5], [0, 1, 0, 0, 0, .5]])
    test = np.array([[0, -1, 22, 0, 0, .25], [1, 1, 3, 0, 0, .75]])
    y = np.array([2., 8.])
    assert comp.fit_predict("pooled", train, y, test[:1]) == pytest.approx(3)
    assert comp.fit_predict("additive", train, y, test) == pytest.approx(5)
    assert comp.fit_predict("difficulty", train, y, test) == pytest.approx(4)
    # The product feature alone gives slope 4/(4+1).
    z = np.array([[0, a, b, 0, 0, 0] for a, b in product((-1, 1), repeat=2)])
    contrast = z[:, 1] * z[:, 2]
    assert comp.fit_predict("interaction", z, contrast, z[:1]) == pytest.approx(.8)


def test_folds_discard_all_held_out_outcomes():
    rng = np.random.default_rng(20261214)
    keys = [(s, c) for s in comp.SCALES for c in comp.candidates(s)]
    x = {k: rng.uniform(size=6) for k in keys}
    y = {k: rng.normal() for k in keys}
    for method, split, target in product(comp.METHODS, comp.SPLITS, keys):
        index = 1 if split == "LOCO" else 0
        withheld = {k for k in keys if k[index] == target[index] or k[1] == comp.UNIFORM}
        guess, train = comp.predict(method, split, target, x, y)
        assert set(train) == set(keys) - withheld
        corrupt = {k: np.nan if k in withheld else v for k, v in y.items()}
        # Poison all other excluded features, preserving only the target's probe inputs.
        keep = {target} if target[1] != comp.UNIFORM else {k for k in keys if k[0] == "14b"}
        safe_x = {k: v for k, v in x.items() if k in train or k in keep}
        assert np.isfinite(guess)
        assert comp.predict(method, split, target, safe_x, corrupt)[0] == guess


@pytest.mark.skipif(not BASE.exists(), reason="needs pinned local Anarres checkout")
def test_release_fold_counts_and_decomposition():
    data = comp.run(BASE)
    assert len(data["summary"]) == len(data["sensitivity"]) == 30
    assert len(data["predictions"]) == 10 * (17 + 17 + 13) + 15
    assert len(data["metrics"]) == 10 * (4 + 4 + 3) + 3
    for row in data["predictions"]:
        assert not (row["budget"] == 24000000 and row["scale"] == "1p7")
        if row["method"] == "frozen_pre14":
            continue
        scales = 3 if row["budget"] == 24000000 else 4
        excluded = 4 if row["split"] == "LOSO" else scales * (row["cell"] != "UNIFORM")
        assert row["train_curves"] == scales * 4 - excluded
    # Hand-check the bracket around eight million tokens for HH at 1.7B.
    seed1 = .203 + (.202 - .203) * (8000000 - 6768569) / (10014961 - 6768569)
    seed2 = .201 + (.218 - .201) * (8000000 - 6169967) / (9161741 - 6169967)
    actual = data["predictions"][0]["observed_pp"]
    assert actual == pytest.approx(100 * ((seed1 + seed2) / 2 - .201))
    for row in data["diagnosis"]:
        assert row["miss_pp"] == pytest.approx(
            row["nonadditivity_pp"] + row["pure_residual_pp"] + row["pooling_pp"])
        assert row["pre14_pp"] < 0 and row["original_pp"] < 0 < row["observed_pp"]
    # Changing 14B pure labels cannot affect a forecast withholding the whole scale.
    for a, b in zip(data["summary"], data["sensitivity"]):
        if a["split"] == "LOSO":
            assert a["uniform_pp"] == b["uniform_pp"]


def test_saved_decision_metrics_from_predictions():
    """Reconstruct every choice and rank from the rounded public evidence."""
    predictions = comp.table(ROOT / "results/predictions.csv")
    metrics = comp.table(ROOT / "results/metrics.csv")
    assert len(metrics) == 113
    for m in metrics:
        ds = [r for r in predictions if all(r[k] == m[k] for k in ("method", "budget", "split", "scale"))]
        y = np.array([float(r["observed_pp"]) for r in ds])
        u = np.array([float(r["predicted_pp"]) for r in ds])
        assert len(ds) == int(m["n"]) and ds[u.argmax()]["cell"] == m["choice"]
        assert ds[y.argmax()]["cell"] == m["best"]
        assert int(m["hit"]) == (y[u.argmax()] == y.max())
        # No ties in this release. Use integer ranks independently of SciPy.
        assert len(set(y)) == len(set(u)) == len(ds)
        rank = np.corrcoef(u.argsort().argsort(), y.argsort().argsort())[0, 1]
        np.testing.assert_allclose(
            [y.max()-y[u.argmax()], (u-y).mean(), np.abs(u-y).mean(), rank],
            [float(m[k]) for k in ("regret_pp", "bias_pp", "mae_pp", "spearman")],
            rtol=0, atol=2e-9)  # CSV serialization at ten significant digits
