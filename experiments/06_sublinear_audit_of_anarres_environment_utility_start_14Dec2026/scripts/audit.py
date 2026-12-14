"""Finite-population allocation and robust forecast certificates. No RL fitting."""
from itertools import combinations
from math import comb

import numpy as np
from scipy.stats import beta

from release import BUDGETS, CELLS, G, N, require

SEED, TRIALS = 20261214, 10000
GRID = (1, 2, 4, 8, 16, 32, 48, 64, 96, 128, 160, 192, 224, 240, 248, 252, 254, 255, 256)
TARGET, TOLERANCE = .95, 1.0


def coordinates(a, b, t, q):
    """a = sum of mass7, b = sum of mass7 squared, t = sum of tokens."""
    rho = 1e6 * a / (7 * t)
    coverage = a * a / (q * np.maximum(b, 1))
    return rho, coverage


def score(f, rho, coverage):
    """Ranking term shared by all budgets. Callers handle unknown or zero density."""
    r, h = f["standardizers"]["log_joint_signal_density"], f["standardizers"]["signal_coverage"]
    br, bh = f["coefficients"][3:]
    require(br < 0 < bh and r["sd"] > 0 and h["sd"] > 0, "interval signs changed")
    return (br * (np.log(rho) - r["mean"]) / r["sd"]
            + bh * (coverage - h["mean"]) / h["sd"])


def utilities(f, scores):
    b0, bn, bc = f["coefficients"][:3]
    budgets = np.array(BUDGETS)[:, None]
    require(f["budget_reference_tokens"] > 0, "invalid budget transform")
    factor = budgets / (budgets + f["budget_reference_tokens"])
    return 100 * (b0 + bn * f["x_scale_14b"] + factor * (bc + scores))


def ranking(f, a, b, t, q):
    rho, h = coordinates(a, b, t, q)
    return np.where(a > 0, score(f, np.where(a > 0, rho, 1), h), -np.inf)


def choose(scores):
    fallback = np.isneginf(scores).all(axis=-1)
    return np.where(fallback, CELLS.index("HL"), scores.argmax(axis=-1)), fallback


def bounds(f, a, b, t, q):
    """Conservative componentwise rectangle over all unread groups."""
    m = N - q
    ahi, bhi, thi = a + 32 * m, b + 32**2 * m, t + G * 12288 * m
    # Density has a negative coefficient, coverage a positive coefficient.
    rho_lo, rho_hi = 1e6 * a / (7 * thi), 1e6 * ahi / (7 * t)
    h_lo = a**2 / (N * np.maximum(bhi, 1))
    h_hi = np.minimum(1., ahi**2 / (N * np.maximum(b, 1)))
    lo = np.where(a > 0, score(f, np.where(a > 0, rho_hi, 1), h_lo), -np.inf)
    hi = np.where(a > 0, score(f, np.where(a > 0, rho_lo, 1), h_hi), np.inf)
    return lo, hi


def certified(winners, lo, hi):
    # One strict comparison suffices because all budget factors are positive.
    ids = np.arange(len(CELLS))
    best_lo = np.take_along_axis(lo, winners[..., None], axis=-1)[..., 0]
    rival_hi = np.max(np.where(ids == winners[..., None], -np.inf, hi), axis=-1)
    return best_lo > rival_hi + 1e-12


def check_replay(f, groups, report):
    mass, tokens = groups.transpose(2, 0, 1)
    a, b, t = mass.sum(1), (mass**2).sum(1), tokens.sum(1)
    rho, h = coordinates(a, b, t, N)
    scores = ranking(f, a, b, t, N)
    pred = utilities(f, scores)
    checks = []
    for j, c in enumerate(CELLS):
        ref = next(r for r in report["candidate_measurements"] if r["cell"] == c)
        require(int(t[j]) == ref["probe_generated_action_tokens"], "token drift")
        checks.extend([abs(rho[j] - ref["rho_per_million_tokens"]),
                       abs(h[j] - ref["effective_coverage"])])
    require(len(f["predictions"]) == 12, "missing predictions")
    for i, budget in enumerate(BUDGETS):
        for j, c in enumerate(CELLS):
            ref = next(r for r in f["predictions"] if r["cell"] == c
                       and r["generated_action_tokens"] == budget)
            checks.append(abs(pred[i, j] - ref["predicted_utility_pp"]))
    require(np.max(checks) < 1e-6, f"forecast drift: {max(checks)}")
    require(all(CELLS[scores.argmax()] == r["predicted"] for r in report["budget_decisions"]),
            "winner drift")
    return scores, {"max_abs_delta": float(max(checks)), "rho": rho.tolist(), "H": h.tolist(),
                    "tokens": t.tolist(), "forecast_pp": pred.tolist()}


def interval(k, n):
    """One-sided lower gate and central two-sided exact binomial interval."""
    lower = 0. if k == 0 else float(beta.ppf(.05, k, n - k + 1))
    left = 0. if k == 0 else float(beta.ppf(.025, k, n - k + 1))
    right = 1. if k == n else float(beta.ppf(.975, k + 1, n - k))
    return lower, left, right


def evaluate(winners, full, obs):
    """Observations enter only after choice. Budgets share a single decision."""
    regret = (obs.max(axis=1, keepdims=True) - obs)[:, winners].T
    worst = regret.max(axis=1)
    mean = regret.mean(axis=1)
    return {"n": len(winners), "successes": int((worst <= TOLERANCE).sum()),
            "match": int((winners == full).sum()),
            "best_hits": (regret == 0).sum(axis=0).tolist(),
            "counts": np.bincount(winners, minlength=4).tolist(),
            "regret_pp": regret.mean(axis=0).tolist(), "mean_pp": float(mean.mean()),
            "sd_panel_mean_pp": float(mean.std()), "mean_max_pp": float(worst.mean())}


def curve(f, groups, full, obs, seed, trials=TRIALS):
    """Prefixes of independent uniform permutations, in bounded-memory batches."""
    rng = np.random.Generator(np.random.PCG64(seed))
    total = groups[:, :, 1].sum()
    records = []
    for start in range(0, trials, 250):
        size = min(trials - start, 250)
        orders = rng.permuted(np.broadcast_to(np.arange(N), (size, 4, N)), axis=-1)
        x, t = groups[np.arange(4)[None, :, None], orders].transpose(3, 0, 2, 1)
        a, b, tokens = [z.cumsum(axis=1)[:, np.array(GRID)-1, :] for z in (x, x**2, t)]
        q = np.asarray(GRID)[None, :, None]
        winners, fallback = choose(ranking(f, a, b, tokens, q))
        cert = certified(winners, *bounds(f, a, b, tokens, q))
        require(not np.any(cert & (winners != full)), "unsound certificate")
        records.append(np.stack([winners, fallback, cert, tokens.sum(axis=-1)], axis=-1))
    rows = []
    for q, panel in zip(GRID, np.concatenate(records).transpose(1, 2, 0)):
        winners, fallback, cert, cost = panel
        row = evaluate(winners, full, obs)
        low, left, right = interval(row["successes"], trials)
        cert_low, cert_left, cert_right = interval(int(cert.sum()), trials)
        rows.append(dict(q=q, **row, lower=low, ci95=[left, right],
                         fallback=int(fallback.sum()), certified=int(cert.sum()),
                         cert_lower=cert_low, cert_ci95=[cert_left, cert_right],
                         tokens_mean=float(cost.mean()), cost=float(cost.mean()/total),
                         cost_range95=np.quantile(cost / total, [.025, .975]).tolist()))
    return rows


def select(validation, field):
    return next((r["q"] for r in validation if r[field] >= TARGET), None)


def gate(q, test, field):
    if q is None:
        return {"q": None, "supported": False}
    low = next(r[field] for r in test if r["q"] == q)
    return {"q": q, "test_lower": low, "supported": q <= 64 and low >= TARGET}


def environments(scores, costs, obs):
    """Full cell scores are separable. A subset consults only its own coordinates."""
    bad = int(((obs.max(axis=1, keepdims=True) - obs).max(axis=0) > TOLERANCE).sum())
    rows, cases = [], []
    for k in range(1, 5):
        winners, prices = [], []
        for subset in combinations(range(4), k):
            winner = max(subset, key=lambda j: scores[j])
            winners.append(winner)
            prices.append(int(sum(costs[j] for j in subset)))
            cases.append({"cells": [CELLS[j] for j in subset], "choice": CELLS[winner],
                          "tokens": prices[-1]})
        row = evaluate(np.array(winners), scores.argmax(), obs)
        require(row["n"] - row["successes"] >= comb(bad, k), "failure bound violated")
        rows.append(dict(k=k, **row, cost=float(np.mean(prices)/sum(costs)),
                         failure_lower=comb(bad, k)/comb(4, k)))
    return {"bad": bad, "rows": rows, "subsets": cases}
