"""Fixed-budget tests. Selection uses validation ranks, never test outcomes."""
import math
from fractions import Fraction as F

import numpy as np
from scipy.stats import binom

from fleets import SIZES, stream

T = 10_000
BOOT = 2_000
Z95 = 1.959963984540054
RULES = ("A", "B", "pointer", "correlated", "independent3")
ALPHA, S, RHO = F(1, 96), F(27, 41), F(775121, 1000000)
GRID = np.arange(1, 513)


def majority(x, rho):
    return rho*x + (1-rho)*x*x*(3-2*x)


def rates(rule, epsilon=F(3, 10)):
    a, s = ALPHA, S
    if rule in ("correlated", "independent3"):
        rho = RHO if rule == "correlated" else 0
        a, s = majority(a, rho), majority(s, rho)
    return a, a + epsilon*(s-a)


def cutoff(q, p0, p1):
    # Exact rational arithmetic includes equality on the acceptance side.
    return math.floor(int(q)*(p0+p1)/2)


def dense_tails(rule):
    p0, p1 = rates(rule)
    k = [cutoff(q, p0, p1) for q in GRID]
    return binom.sf(k, GRID, float(p1)), binom.sf(k, GRID, float(p0))


def first_feasible(detect, alarm, lower, upper):
    """Search every integer. Power can fall when the integer threshold jumps."""
    ok = (detect >= np.asarray(lower)[..., None]) & (alarm <= np.asarray(upper)[..., None])
    return np.where(ok.any(axis=-1), ok.argmax(axis=-1)+1, np.nan)


def hit_rate(n, width):
    if n < 1 or width < 1:
        raise ValueError("A hit requires a nonempty list and positive width")
    return min(width, n)/n


def hit_prob(q, p):
    if p == 1:
        return float(q > 0)
    return -math.expm1(int(q) * math.log1p(-p))


def hit_budget(prob, p):
    if p == 1:
        return np.ones_like(prob, dtype=int)
    return np.ceil(np.log1p(-np.asarray(prob))/math.log1p(-p)).astype(int)


def bootstrap_ranks(sorted_u, rank, rng):
    """Sample a 1-based order statistic of a nonparametric trial bootstrap.

    The kth order statistic of T continuous uniforms has law Beta(k,T+1-k).
    Mapping through the empirical inverse CDF commutes with sorting, including ties.
    """
    n = len(sorted_u)
    u = rng.beta(rank, n+1-rank, BOOT)
    return sorted_u[np.minimum((n*u).astype(int), n-1)]


def select(rule, n):
    key = (n, RULES.index(rule))
    u, v = [np.sort(stream(1, *key, i).random(T)) for i in range(2)]
    if rule in ("B", "pointer"):
        p = hit_rate(n, 1 if rule == "B" else 4)

        def search(lower, upper):
            return hit_budget(lower, p)

        def tails(q):
            return hit_prob(q, p), 0.0
    else:
        d, a = dense_tails(rule)

        def search(lower, upper):
            return first_feasible(d, a, lower, upper)

        def tails(q):
            return float(d[q-1]), float(a[q-1])

    # At least 9500 rejections under H1, at most 500 under H0.
    # Continuous uniforms have zero tie probability. Use the exact strict
    # convention for finite PRNG output: a draw rejects iff u < tail.
    def empirical(lower, upper):
        return search(np.nextafter(lower, 1.), upper)

    boot = empirical(bootstrap_ranks(u, 9500, stream(2, *key, 0)),
                     bootstrap_ranks(v, 501, stream(2, *key, 1)))
    model = search(.95, .05)
    exact = None if np.isnan(model) else int(model)
    selected = []
    for target in (9500, 9600):
        est = empirical(u[target-1], v[T-target])
        if np.isnan(est):
            selected.append({"target": target, "q": None})
            continue
        q = int(est)
        pd, pa = tails(q)
        selected.append(dict(target=target, q=q, fraction=q/n, model_detection=pd,
                             model_alarm=pa, validation_detection=int(u.searchsorted(pd)),
                             validation_alarm=int(v.searchsorted(pa))))
    return exact, selected, boot


def wilson(k, n=T):
    z = Z95
    p = k/n
    center = (p+z*z/(2*n))/(1+z*z/n)
    delta = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [max(0., center-delta), min(1., center+delta)]


def test_counts(d, a):
    d, a = int(d), int(a)
    return dict(test_detection=d, test_alarm=a, detection_ci=wilson(d),
                alarm_ci=wilson(a), passes=d >= 9500 and a <= 500)


def evaluate(rule, mask, q):
    """Independent test trials. Equal budgets use the same test draws."""
    n = len(mask)
    key = (3, n, RULES.index(rule), q)
    if rule in ("B", "pointer"):
        p = hit_rate(n, 1 if rule == "B" else 4)
        return test_counts(np.sum(stream(*key).geometric(p, T) <= q), 0)
    counts = []
    k = cutoff(q, *rates(rule))
    for clean in (0, 1):
        rng = stream(*key, clean)
        slots = rng.integers(n, size=(T, q))
        x = np.where(mask[slots] & (clean == 0), float(S), float(ALPHA))
        flags = rng.random(x.shape) < x
        if rule != "A":
            share = rng.random(x.shape) < (float(RHO) if rule == "correlated" else 0.)
            others = rng.binomial(2, x)
            flags = np.where(share, flags, flags + others >= 2)
        counts.append((flags.sum(axis=1) > k).sum())
    return test_counts(*counts)


def noisy_single(n):
    """Flags only. At q=N a fresh Binomial count avoids allocating N*T flags."""
    a, p = rates("A", F(1, n))
    k = cutoff(n, a, p)
    chi = float((p-a)**2/(a*(1-a)))
    out = dict(N=n, q=n, reject_above=k, model_detection=float(binom.sf(k, n, float(p))),
               model_alarm=float(binom.sf(k, n, float(a))),
               advantage_bound=.5*math.sqrt(math.expm1(n*math.log1p(chi))))
    for part, name in enumerate(("validation", "test")):
        counts = [int((stream(4, n, part, j).binomial(n, float(x), T) > k).sum())
                  for j, x in enumerate((p, a))]
        out[name] = counts
        if name == "test":
            out.update(test_counts(*counts))
    return out


def pointer_bad(n, hidden, width=4):
    """Drop a slot, compact the emitted list, then invert its requirement IDs."""
    if not 0 <= hidden < n or width < 1:
        raise ValueError("Invalid omission or check width")
    back = np.arange(n)
    back = back[back != hidden]
    forward = np.full(n, -1)
    forward[back] = np.arange(n-1)
    missing = forward < 0
    present = ~missing
    missing[present] = back[forward[present]] != np.flatnonzero(present)
    return np.logical_or.reduce([np.roll(missing, -i) for i in range(width)])


def real_sizes(files):
    rows = []
    for i, (path, k, clean) in enumerate(files + [("all_gold", 4532, 4532)]):
        rng = stream(5, i)
        dropped = int(rng.integers(k))
        bad = pointer_bad(k, dropped)
        if bad.sum() != min(4, k):
            raise ValueError("Cyclic check failed")
        slots = rng.integers(k, size=(T, 10))
        hits = int(bad[slots].any(axis=1).sum())
        rows.append(dict(file=path, K=k, parsed=clean, hidden=dropped,
                         q_B=int(hit_budget(.95, 1/k)), q_pointer=int(hit_budget(.95, hit_rate(k, 4))),
                         model_q10=hit_prob(10, hit_rate(k, 4)), hits_q10=hits,
                         lo=wilson(hits)[0], hi=wilson(hits)[1]))
    return rows


def fit(values, bootstrap):
    """OLS on log costs at fixed N. Resample trials, never the five sizes."""
    y = np.array(values, dtype=float)
    if not np.all(np.isfinite(y)) or not np.all(np.isfinite(bootstrap)):
        return {"gate": "NOT_ESTABLISHED", "censored": True}
    x = np.log(SIZES)
    w = (x-x.mean()) / ((x-x.mean())**2).sum()
    logy = np.log(y)
    beta = float(logy @ w)
    logc = float(logy.mean()-x.mean()*beta)
    b = np.log(bootstrap)
    slopes = b @ w
    lo, hi = np.percentile(slopes, [2.5, 97.5]).tolist()
    gate = "SUPPORTED" if hi < .5 else "NOT_SUPPORTED" if lo >= .5 else "NOT_ESTABLISHED"
    local = np.diff(b, axis=1)/np.diff(x)
    limits = np.percentile(local, [2.5, 97.5], axis=0)
    first = [next((n for n, bound in zip(SIZES[1:], row) if bound >= .5), None)
             for row in limits]
    return dict(values=y.tolist(), c=math.exp(logc), beta=beta, ci=[lo, hi], gate=gate,
                log_residuals=(logy-logc-beta*x).tolist(),
                local_beta=(np.diff(logy)/np.diff(x)).tolist(), local_ci=limits.T.tolist(),
                first_upper=first[1], first_lower=first[0])
