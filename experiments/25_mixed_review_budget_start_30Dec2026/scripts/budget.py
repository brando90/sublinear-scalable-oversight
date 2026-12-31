"""Produce rational certificates for minimax sampling with two access costs."""
from fractions import Fraction as Q
from functools import lru_cache
import json
from math import comb
from pathlib import Path
import time

import numpy as np
from scipy.optimize import linprog

HERE = Path(__file__).resolve().parents[1]
LIMIT = Q(1, 20)


def splits(n, h, k):
    return list(range(max(0, k-(n-h)), min(h, k)+1))


def frontier(n, h, c, budget):
    """Maximal affordable pairs in ascending direct count, no dominated ties."""
    s = n-h
    return [(min(s, budget-c*r), r) for r in range(min(h, budget//c)+1)
            if r == h or budget-c*(r+1) < s]


@lru_cache(None)
def one(n, bad, take):
    return Q(comb(n-take, bad), comb(n, bad))


def miss(n, h, k, pair, b):
    s, r = pair
    return one(n-h, k-b, s)*one(h, b, r)


def matrix(n, h, k, c, budget):
    actions = frontier(n, h, c, budget)
    attacks = splits(n, h, k)
    a = [[miss(n, h, k, pair, b) for b in attacks] for pair in actions]
    return actions, attacks, a


def pure(n, h, k, c):
    def feasible(budget):
        return any(all(miss(n, h, k, pair, b) <= LIMIT for b in splits(n, h, k))
                   for pair in frontier(n, h, c, budget))
    lo, hi = 0, n-h+c*h
    while hi-lo > 1:
        mid = (lo+hi)//2
        if feasible(mid):
            hi = mid
        else:
            lo = mid
    assert feasible(hi) and not feasible(hi-1)
    return hi


def solve_exact(rows, width):
    """Solve a full-rank consistent active set including the simplex equality."""
    pivots = {}
    for equation in rows:
        v = list(equation)
        for i, row in pivots.items():
            v = [x-v[i]*y for x, y in zip(v, row)]
        i = next((i for i in range(width) if v[i]), None)
        if i is None:
            if v[-1]:
                return None
            continue
        v = [x/v[i] for x in v]
        for j, row in pivots.items():
            pivots[j] = [x-row[i]*y for x, y in zip(row, v)]
        pivots[i] = v
        if len(pivots) == width:
            return [pivots[i][-1] for i in range(width)]
    return None


def rational_weights(a, approx, upper):
    # a has one row per move of the player seeking the certificate.
    def accept(w):
        if not w or min(w) < 0 or sum(w) != 1:
            return False
        vals = [sum(x*y for x, y in zip(w, col) if x) for col in zip(*a)]
        return max(vals) <= LIMIT if upper else min(vals) > LIMIT

    for d in (10000, 10**9):
        w = [Q(float(max(x, 0))).limit_denominator(d) for x in approx]
        total = sum(w)
        if total and accept([x/total for x in w]):
            return [x/total for x in w]
    # At a tight boundary, recover the exact vertex rather than tolerating error.
    ids = [i for i, x in enumerate(approx) if x > 1e-11]
    if not ids:
        return None
    cols = list(zip(*(a[i] for i in ids)))
    v = [sum(float(y)*approx[i] for i, y in zip(ids, col)) for col in cols]
    order = sorted(range(len(v)), key=lambda j: -v[j] if upper else v[j])
    eqs = [[Q(1)]*len(ids)+[Q(0), Q(1)]]
    eqs += [list(cols[j])+[Q(-1), Q(0)] for j in order]
    sol = solve_exact(eqs, len(ids)+1)
    if sol:
        w = [Q(0)]*len(a)
        for i, x in zip(ids, sol):
            w[i] = x
        if accept(w):
            return w
    return None


def certify(n, h, k, c, budget):
    actions, attacks, a = matrix(n, h, k, c, budget)
    for act, row in zip(actions, a):
        if max(row) <= LIMIT:
            return True, [[*act, "1"]]
    for b, col in zip(attacks, zip(*a)):
        if min(col) > LIMIT:
            return False, [[b, "1"]]
    # LP is only a proposal. Both decisions below require exact arithmetic.
    m = len(actions)
    for algo in ("highs-ds", "highs-ipm"):
        result = linprog([0]*m+[1], A_ub=np.c_[np.array(a, float).T, -np.ones(len(attacks))],
                         b_ub=np.zeros(len(attacks)), A_eq=[[1]*m+[0]], b_eq=[1],
                         bounds=[(0, None)]*m+[(None, None)], method=algo,
                         options={"primal_feasibility_tolerance": 1e-10,
                                  "dual_feasibility_tolerance": 1e-10})
        if not result.success:
            continue
        weights = rational_weights(a, result.x[:-1], True)
        if weights:
            return True, [[*act, str(w)] for act, w in zip(actions, weights) if w]
        weights = rational_weights(list(zip(*a)), -result.ineqlin.marginals, False)
        if weights:
            return False, [[b, str(w)] for b, w in zip(attacks, weights) if w]
    raise ArithmeticError((n, h, k, c, budget))


def optimize(n, h, k, c):
    fixed = pure(n, h, k, c)
    lo, hi = 0, fixed
    while hi-lo > 1:
        mid = (lo+hi)//2
        if certify(n, h, k, c, mid)[0]:
            hi = mid
        else:
            lo = mid
    passed, up = certify(n, h, k, c, hi)
    failed, down = certify(n, h, k, c, hi-1)
    assert passed and not failed
    return dict(H=h, K=k, c=c, fixed=fixed, mixed=hi, quotas=up, adversary=down)


def scenarios():
    panel, = HERE.parent.glob("24_*/results/summary.json")
    data = json.loads(panel.read_text())
    assert data["n"] == 50 and data["counts"]["supplied"] == 42
    return sorted({8, 50-data["counts"]["certified"]})


if __name__ == "__main__":
    start = time.monotonic()
    rows = [optimize(50, h, k, c) for h in scenarios() for c in [1, 5, 10] for k in range(1, 51)]
    (HERE/"results").mkdir(exist_ok=True)
    (HERE/"results"/"certificates.jsonl").write_text("".join(json.dumps(r)+"\n" for r in rows))
    print(len(rows), "certificates in", round(time.monotonic()-start, 3), "s")
