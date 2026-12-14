"""Prefix-only decision rules. An abstention has label -1. No true winners enter."""
import numpy as np
from scipy.stats import t

from inputs08 import audit, release

N, CAP = release.N, release.G * 12288
I, J = np.triu_indices(4, 1)
LOOKS = (32, 64, 96, 128, 160, 192, 208, 224, 232, 240, 244, 248, 252, 254, 256)
DESIGNS = ("independent", "paired", "quartiles")
EPS = 1e-12


def orders(rng, size, design, ranks):
    """Indices by panel, round, stratum, environment. A round covers all strata."""
    if design == "independent":
        cube = np.broadcast_to(np.arange(N), (size, 4, N))
        return rng.permuted(cube, axis=-1).transpose(0, 2, 1)[:, :, None, :]
    release.require(design in DESIGNS, "unknown sampling scheme")
    strata = 4 if design == "quartiles" else 1
    cube = np.broadcast_to(np.arange(N).reshape(strata, -1), (size, strata, N//strata))
    perm = rng.permuted(cube, axis=-1).transpose(0, 2, 1)
    return ranks.T[perm]


def normalize(groups):
    x = groups[..., 0] / 32
    return np.stack((x, x*x, groups[..., 1] / CAP), axis=-1)


def rectangular(model, low, high):
    """Enclose scores over boxes of normalized population means, last axis x, x², tokens."""
    a, b, t0 = np.moveaxis(low, -1, 0)
    c, d, t1 = np.moveaxis(high, -1, 0)
    factor = 1e6 * 32 / (7 * CAP)
    valid = (a > 0) & (b > 0) & (t0 > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        lo = audit.score(model, factor*c/t0, a*a/d)
        hi = audit.score(model, factor*a/t1, np.minimum(1., c*c/b))
    return np.where(valid, lo, -np.inf), np.where(valid, hi, np.inf)


def coupled(model, observed, q, boxes=None, bins=16):
    """Missing x in [0,1] has sum u and sum of squares in [u²/m, u].

    observed is a sum, q broadcasts over panels/looks/cells. Empty intersections
    cannot license a certificate, including when all bins for a rival are empty.
    """
    m = (N - q) / N
    base = observed / N
    lo = np.full(observed.shape[:-1], np.inf)
    hi = -lo
    for k in range(bins):
        a, b = k/bins, (k+1)/bins
        lower = base + m[..., None] * [a, a*a, 0]
        upper = base + m[..., None] * [b, b, 1]
        if boxes is not None:
            lower = np.maximum(lower, boxes[0])
            upper = np.minimum(upper, boxes[1])
        feasible = np.all(lower <= upper, axis=-1)
        left, right = rectangular(model, lower, upper)
        lo = np.minimum(lo, np.where(feasible, left, np.inf))
        hi = np.maximum(hi, np.where(feasible, right, -np.inf))
    return lo, hi


def streams(x, paired):
    """All bounded means and, where matched, shifted paired differences."""
    if not paired:
        return x
    return np.concatenate([x, (1 + x[..., I, :] - x[..., J, :])/2], axis=-2)


def sequence(z, looks):
    """Invert the exponential process simultaneously for both signs of every mean.

    z has axes panel, round, stratum, stream, coordinate. Within a round the
    strata are independent. Each has the same number of remaining ranks d.
    """
    _, n, strata, count, dims = z.shape
    lam = .5
    psi = -np.log1p(-lam) - lam
    d = np.arange(n, 0, -1, dtype=float)
    prev = z.cumsum(axis=1) - z
    h = prev / np.maximum(1, n-d)[None, :, None, None, None]
    h[:, 0] = .5
    # Sum (X + S/d) - (n/d) * sum of stratum means at each step.
    centers = z.sum(axis=2) + prev.sum(axis=2)/d[None, :, None, None]
    variance = ((z-h)**2).sum(axis=2)
    idx = looks//strata - 1
    scale = (strata * (n/d).cumsum())[idx, None, None]
    radius = (np.log(2*count*dims/.05) + psi*variance.cumsum(axis=1)[:, idx])/lam
    center = centers.cumsum(axis=1)[:, idx]
    # Widen for arithmetic roundoff. Resolve the census separately from exact totals.
    low = np.maximum(0., (center-radius)/scale - EPS)
    high = np.minimum(1., (center+radius)/scale + EPS)
    return low, high


def project(low, high):
    """Tighten marginal means using mu_i = mu_j + (mu_i - mu_j)."""
    left, right = low[..., :4, :].copy(), high[..., :4, :].copy()
    for p in range(4, low.shape[-2]):
        i, j = I[p-4], J[p-4]
        a, b = 2*low[..., p, :] - 1, 2*high[..., p, :] - 1
        left[..., i, :] = np.maximum(left[..., i, :], low[..., j, :] + a)
        right[..., i, :] = np.minimum(right[..., i, :], high[..., j, :] + b)
        left[..., j, :] = np.maximum(left[..., j, :], low[..., i, :] - b)
        right[..., j, :] = np.minimum(right[..., j, :], high[..., i, :] - a)
    return left, right


def separate(winner, lo, hi):
    ok = (lo <= hi).all(axis=-1) & audit.certified(winner, lo, hi)
    return np.where(ok, winner, -1)


def sequential_pick(choice, bounds, empty, looks, census):
    """After an inconsistent intersection, refuse further early decisions."""
    lo, hi = bounds
    bad = empty | (lo > hi).any(axis=-1)
    result = separate(choice, lo, hi)
    result[np.logical_or.accumulate(bad, axis=1)] = -1
    result[:, looks == N] = census[:, looks == N]
    return result


def gradient(model, means):
    a, b, tokens = np.moveaxis(means, -1, 0)
    std = model["standardizers"]
    r = model["coefficients"][3] / std["log_joint_signal_density"]["sd"]
    h = model["coefficients"][4] / std["signal_coverage"]["sd"]
    return np.stack((r/a + 2*h*a/b, -h*(a/b)**2, -r/tokens), axis=-1)


def delta(model, sample, scores, winner, paired):
    """Approximate fixed-look, two-sided six-pair intervals, in ranking units."""
    _, draws, strata, _, _ = sample.shape
    means = sample.mean(axis=(1, 2))
    valid = (means > 0).all(axis=(1, 2))
    g = gradient(model, np.where(means > 0, means, 1.))
    influence = (sample * g[:, None, None]).sum(axis=-1)
    if paired:
        var = (influence[..., I] - influence[..., J]).var(axis=1, ddof=1)
    else:
        marg = influence.var(axis=1, ddof=1)
        var = marg[..., I] + marg[..., J]
    se = np.sqrt((1 - draws*strata/N)*var.sum(axis=1)/(draws*strata**2))
    radius = se*t.ppf(1-.05/12, draws-1)
    with np.errstate(invalid="ignore"):
        gaps = scores[:, I] - scores[:, J]
    ok = np.where(winner[:, None] == I, gaps > radius + EPS,
                  np.where(winner[:, None] == J, -gaps > radius + EPS, True))
    return np.where(valid & (se > 0).all(axis=1) & ok.all(axis=1), winner, -1), gaps, se


def decisions(model, panel, looks, paired):
    """Vectorized replay. All actions use only the corresponding prefix."""
    strata = panel.shape[2]
    looks = np.asarray(looks, dtype=np.int64)  # widen compact archive indices before arithmetic
    release.require(np.all(looks % strata == 0), "incomplete stratum round")
    idx = looks//strata - 1
    x = normalize(panel)
    sums = x.sum(axis=2).cumsum(axis=1)[:, idx]
    a, b, tokens = np.moveaxis(sums, -1, 0) * np.array([32, 1024, CAP])[:, None, None, None]
    tokens = np.rint(tokens)
    q = looks[None, :, None]
    scores = audit.ranking(model, a, b, tokens, q)
    choice, _ = audit.choose(scores)
    rect = separate(choice, *audit.bounds(model, a, b, tokens, q))
    joint = separate(choice, *coupled(model, sums, q))
    z = streams(x, paired)
    low, high = sequence(z, looks)
    boxes = coupled(model, sums, q, project(low, high))
    seq = sequential_pick(choice, boxes, (low > high).any(axis=(-2, -1)), looks, rect)
    pos = list(looks).index(128)
    approx, gaps, se = delta(model, x[:, :128//strata], scores[:, pos], choice[:, pos], paired)
    # Only diagnostic, evaluated AFTER decisions. No feedback to any rule.
    truth = z.mean(axis=(1, 2))[:, None]
    outside = ((truth < low) | (truth > high)).any(axis=(1, 2, 3))
    return dict(rectangle=rect, coupled=joint, sequence=seq, plugin=choice, delta=approx,
                gaps=gaps, se=se, tokens=tokens.sum(axis=-1), outside=outside)
