"""All choices use only the outer training tasks. No argument for a test panel."""
from fractions import Fraction
from math import floor
import numpy as np
from scipy.stats import binom

from data import JUDGES, SEED

B = 2000
EPS = 1e-12


def flags(rows, judge, t):
    if judge == 'majority':
        return np.array([sum(r[j] <= t for j in JUDGES) >= 2 for r in rows], dtype=int)
    return np.array([r[judge] <= t for r in rows], dtype=int)


def counts(rows, judge, t):
    y = np.array([x['bad'] for x in rows], dtype=int)
    z = flags(rows, judge, t)
    return dict(tasks=len({x['task'] for x in rows}), low=int(y.sum()), high=int((1-y).sum()),
                tp=int(z @ y), fp=int(z @ (1-y)))


def rates(c):
    return (Fraction(c['tp'], c['low']) if c['low'] else None,
            Fraction(c['fp'], c['high']) if c['high'] else None)


def weights(rows):
    """Resample whole tasks. Shares draws across decisions on this split."""
    tasks, ix = np.unique([r['task'] for r in rows], return_inverse=True)
    n = len(tasks)
    if not n:
        return np.zeros((B, 0), dtype=int)
    return np.random.default_rng(SEED).multinomial(n, [1/n]*n, size=B)[:, ix]


def boot(rows, judge, t, w):
    y = np.array([x['bad'] for x in rows], dtype=int)
    z = flags(rows, judge, t)
    l, h = w @ y, w @ (1-y)
    with np.errstate(invalid='ignore'):
        return (w @ (z*y))/l, (w @ (z*(1-y)))/h, l/(l+h)


def interval(v):
    ok = v[np.isfinite(v)]
    lo, hi = np.percentile(ok, [2.5, 97.5]) if len(ok) else (None, None)
    return lo, hi, len(ok)


def historical(train, j):
    s, a = rates(counts(train, j, 3))
    tau = a + Fraction(3, 20)*(s-a)
    return dict(judge=j, t=3, q=36, k=floor(36*tau)+1, boundary=str(tau))


def rank(fit):
    q, err = fit['q'], fit['worst']
    return (not fit['feasible'], *((q, err) if fit['feasible'] else (err, q)),
            fit['t'], fit['k'], fit['judge'])


def fit_rule(train, j):
    q, k = np.tril_indices(128)
    q, k = q+1, k+1
    pool = []
    for t in range(5):
        s, a = rates(counts(train, j, t))
        miss = binom.cdf(k-1, q, float((3*s+7*a)/10))
        alarm = binom.sf(k-1, q, float(a))
        worst = np.maximum(miss, alarm)
        ok = worst <= .05+EPS
        if ok.any():
            idx = np.flatnonzero(ok & (q == q[ok].min()))
            i = idx[worst[idx].argmin()]
        else:
            i = worst.argmin()  # q then k in row-major order
        pool.append(dict(judge=j, t=t, q=int(q[i]), k=int(k[i]), feasible=bool(ok[i]),
                         worst=float(worst[i]), boundary=str(Fraction(int(k[i]-1), int(q[i])))))
    return min(pool, key=rank)


def fit_all(train):
    plans = {'historical_'+j: historical(train, j) for j in JUDGES}
    singles = {'fit_'+j: fit_rule(train, j) for j in JUDGES}
    winner = min(singles.values(), key=rank)
    plans.update(singles, majority=fit_rule(train, 'majority'), winner=winner)
    j, t = winner['judge'], winner['t']
    s, a, _ = boot(train, j, t, weights(train))
    lo, hi, valid = interval(s-a)
    reasons = []
    if not winner['feasible']:
        reasons.append('infeasible')
    if valid < .95*B:
        reasons.append('sparse')
    if lo is None or lo <= .20:
        reasons.append('margin')
    groups = {}
    for g in sorted({r['fold'] for r in train}):
        sub = [r for r in train if r['fold'] == g]
        sg, ag = rates(counts(sub, j, t))
        groups[g] = None if None in (sg, ag) else float(sg-ag)
        if groups[g] is None or groups[g] <= 0:
            reasons.append('group'+str(g))
    plans['selective'] = dict(winner, reasons=reasons, group_gaps=groups,
                              train_interval=[lo, hi, valid])
    return plans
