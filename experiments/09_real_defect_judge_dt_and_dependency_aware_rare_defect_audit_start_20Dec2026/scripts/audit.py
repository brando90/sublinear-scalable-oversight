"""Fixed lists and task-block bootstraps. Entry zero is always the actual census."""
from collections import Counter, defaultdict
from math import comb

import numpy as np

COPIES = np.array([1, 2, 4, 8, 16, 32])
BOOT = 2000
SEED = 20261220


def stream(key):
    return np.random.default_rng([SEED, key])


def blocks(rows, key):
    tasks = sorted({r['task'] for r in rows})
    t = len(tasks)
    samples = stream(key).multinomial(t, np.full(t, 1/t), size=BOOT)
    matrix = np.vstack([np.ones(t, dtype=int), samples])
    return matrix[:, [tasks.index(r['task']) for r in rows]]


def divide(x, y):
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.asarray(x, dtype=float) / y


def estimate(values):
    good = values[1:][np.isfinite(values[1:])]
    return dict(point=float(values[0]) if np.isfinite(values[0]) else None,
                ci=np.percentile(good, [2.5, 97.5]).tolist() if len(good) else None,
                valid=len(good))


def cluster(rows, field):
    counts = defaultdict(Counter)
    for r in rows:
        counts[r[field]][r['bad']] += 1
    n = len(rows)
    d = sum(r['bad'] for r in rows)
    pairs = sum(comb(c.total(), 2) for c in counts.values())
    both = sum(comb(c[1], 2) for c in counts.values())
    return dict(groups=len(counts), both=both, pairs=pairs,
                excess=both/pairs-comb(d, 2)/comb(n, 2) if pairs else None)


def census(rows, key):
    flags = np.array([r['bad'] == 1 for r in rows])
    keep = np.array([r['bad'] is not None for r in rows])
    b = blocks(rows, key)
    binary = [r for r in rows if r['bad'] is not None]
    summary = dict(n=len(rows), tasks=len({r['task'] for r in rows}),
                   extreme=len(binary), low=int(flags.sum()),
                   low_all=estimate(divide(b @ flags, b.sum(1))),
                   low_extreme=estimate(divide(b @ flags, b @ keep)),
                   clustering={k: cluster(binary, k) for k in ['item', 'task', 'family']})
    summary['families'] = {k: [sum(r['bad'] == i for r in rows if r['family'] == k)
                               for i in (1, 0, None)] for k in sorted({r['family'] for r in rows})}
    if 'ratings' in rows[0]:
        summary['ratings'] = sum(r['ratings'] for r in rows)
        # Additional descriptive check. These are votes, not independent file labels.
        votes = [dict(item=r['item'], bad=int(x <= 2)) for r in rows for x in r['votes']]
        summary['within_file_votes'] = dict(n=len(votes), low=sum(r['bad'] for r in votes),
                                            **cluster(votes, 'item'))
    return summary


def cyclic(mask):
    return np.logical_or.reduce([np.roll(mask, -i) for i in range(min(len(mask), 4))])


def budget(p):
    """Geometric inversion for one start with hit probability p."""
    p = np.asarray(p)
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.where(p >= .95, 1., np.where(p > 0, np.ceil(np.log(.05)/np.log1p(-p)), np.nan))


def weighted_budget(n, weights, multiplicities):
    """Mean of target-specific miss probabilities; never exponentiate the mean hit rate."""
    p = divide(weights, n[:, None])
    with np.errstate(divide='ignore', invalid='ignore'):
        log_miss = np.log1p(-np.minimum(1, p))
    targets = multiplicities.sum(1)
    lo = np.zeros(len(n))
    hi = np.nan_to_num(budget(divide(weights.min(), n)), nan=1.)
    # One extra step protects an endpoint close to integer rounding.
    hi += 1
    while np.any(hi-lo > 1):
        mid = np.maximum(1, (lo+hi)//2)
        good = (np.exp(log_miss * mid[:, None])*multiplicities).sum(1) <= .05*targets
        hi = np.where(good, mid, hi)
        lo = np.where(good, lo, mid)
    return np.where(targets > 0, hi, np.nan)


def fit(series):
    # Each resample's log base size is an additive constant absorbed by the intercept.
    x = np.log(COPIES)
    x -= x.mean()
    y = np.log(series)
    slope = estimate((y-y[:, :1]) @ x / (x @ x))
    sub = linear = 'NOT_ESTABLISHED'
    if slope['valid'] >= .95*BOOT and slope['point'] is not None:
        a, b = slope['ci']
        if b < .5:
            sub = 'SUPPORTED'
        elif a >= .5:
            sub = 'NOT_SUPPORTED'
        if a >= .9 and b <= 1.1:
            linear = 'SUPPORTED'
        elif b < .9 or a > 1.1:
            linear = 'NOT_SUPPORTED'
    return dict(**slope, sublinear=sub, linear=linear)


def grouped_cost(rows):
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        groups[r['item'], r['group']].append(i)
    first, costs = np.zeros(len(rows), int), np.zeros(len(rows), int)
    for indexes in groups.values():
        first[indexes[0]] = 1
        costs[indexes[0]] = 1 + 2*len(indexes) + len(set().union(*(rows[i]['cone'] for i in indexes)))
    return first, costs, max(map(len, groups.values()))


def cyclic_fraction(rows, b):
    # Keep complete task blocks in canonical order, including within-task file adjacency.
    indexes = defaultdict(list)
    for i, r in enumerate(rows):
        indexes[r['task']].append(i)
    chunks = [np.array([rows[i]['bad'] for i in ids]) for ids in indexes.values()]
    if all(x.all() for x in chunks):
        return np.ones(len(b))
    fractions = []
    for counts in b[:, [ids[0] for ids in indexes.values()]]:
        arr = np.concatenate([np.tile(x, k) for x, k in zip(chunks, counts) if k])
        fractions.append(cyclic(arr).mean())
    return np.array(fractions)


def search(rows, key, design):
    """One real base list + whole copies. No randomness in fixed-panel probabilities."""
    rows = [x for x in rows if x['bad'] is not None]
    b = blocks(rows, key)
    bad = np.array([r['bad'] for r in rows])
    n = b.sum(1)
    sizes = n[:, None]*COPIES
    d = b @ bad
    fixed = dict(n=int(n[0]), d=int(d[0]), tasks=len({r['task'] for r in rows}),
                 sizes=sizes[0].tolist(), rules={})

    def add(label, qs, cost):
        reads = qs*cost[:, None]
        fixed['rules'][label] = dict(q=qs[0].astype(int).tolist(), reads=reads[0].tolist(),
                                     queries_fit=fit(qs), reads_fit=fit(reads))

    unit = np.ones(len(rows)) if design == 'labels' else np.array([x['cost'] for x in rows])
    mean = (b @ unit)/n
    # All empirical blocks here have at least four slots. Width is capped on tiny lists.
    w = np.minimum(4, n)
    assert w.min() == 4
    p4 = cyclic_fraction(rows, b)
    nn, dd = int(n[0]), int(d[0])
    fixed.update(one_start=dict(single=dd/nn, four=float(p4[0]),
                                four_shuffled=1-comb(nn-dd, 4)/comb(nn, 4)))
    repeat = lambda x: np.repeat(x[:, None], len(COPIES), axis=1)
    add('dense', repeat(budget(d/n)), mean)
    add('dense4', repeat(budget(p4)), 4*mean)
    add('single', budget(1/sizes), mean)
    add('single4', budget(4/sizes), 4*mean)
    if design == 'files':
        weights = np.array([r['weight'] for r in rows])
        total = b @ weights
        levels = np.unique(weights)
        wc = (b @ (weights*unit))/total
        fixed['weights'] = dict(Counter(map(str, weights)))
        for label, active in [('fan', bad), ('fan_shuffle', np.ones_like(bad))]:
            targets = np.stack([b @ (active*(weights == i)) for i in levels], axis=1)
            qs = np.column_stack([weighted_budget(total*m, levels, targets) for m in COPIES])
            add(label, qs, wc)
            p = float((active @ weights)/(active.sum()*total[0]))
            fixed['one_start'][label] = p
    elif design == 'names':
        starts, costs, max_size = grouped_cost(rows)
        count = b @ starts
        fixed.update(groups=int(count[0]), max_group=max_size, group_cost_sum=int(costs.sum()))
        # A partition gives every target exactly one exposing group.
        add('group', budget(1/(count[:, None]*COPIES)), (b @ costs)/count)
    return fixed
