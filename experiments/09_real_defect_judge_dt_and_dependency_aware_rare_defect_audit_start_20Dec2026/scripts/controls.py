"""Post-review descriptive controls. None changes the registered decisions."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from math import comb, prod, floor

from scripts.inputs import JUDGES, require
from scripts.judges import rate, reject


def choose(train, judge):
    """Use only other tasks, including for choosing the budget. 07's integer grid."""
    a, s = [rate(train, judge, i) for i in [0, 1]]
    if None in (a, s) or s <= a:
        return None
    tau = a+F(3, 20)*(s-a)
    for q in range(1, 513):
        if reject(q, tau, a) <= .05 and reject(q, tau, a+F(3, 10)*(s-a)) >= .95:
            return q, tau
    return None


def train_budget(rows, judge):
    out = []
    for i in range(5):
        train = [r for r in rows if r['fold'] != i]
        test = [r for r in rows if r['fold'] == i]
        require(not {x['task'] for x in test} & {x['task'] for x in train}, 'Task overlap')
        picked = choose(train, judge)
        a, s = [rate(test, judge, k) for k in (0, 1)]
        if picked is None or None in (a, s):
            out.append(dict(fold=i, status='NOT_ESTABLISHED'))
            continue
        q, tau = picked
        detect = reject(q, tau, a+F(3, 10)*(s-a))
        alarm = reject(q, tau, a)
        out.append(dict(fold=i, q=q, cutoff=floor(q*tau)+1, detection=detect, alarm=alarm,
                        status='SUPPORTED' if detect >= .95 and alarm <= .05 else 'NOT_SUPPORTED'))
    return out


def placement(rows):
    """Expected task-pair and window counts under permutation WITHIN source/family."""
    n = len(rows)
    size = Counter(r['family'] for r in rows)
    bad = Counter(r['family'] for r in rows if r['bad'])
    tasks = defaultdict(list)
    hit = 0
    for start, r in enumerate(rows):
        tasks[r['task']].append(r)
        window = Counter(rows[(start+i) % n]['family'] for i in range(4))
        hit += 1-prod(F(comb(size[k]-bad[k], m), comb(size[k], m)) for k, m in window.items())
    pairs = both = expected = 0
    for items in tasks.values():
        k = items[0]['family']
        require(all(r['family'] == k for r in items), 'Task spans strata')
        if len(items) > 1:
            pairs += comb(len(items), 2)
            both += comb(sum(r['bad'] for r in items), 2)
            expected += comb(len(items), 2)*F(comb(bad[k], 2), comb(size[k], 2))
    return dict(pairs=pairs, both=both, expected_both=float(expected),
                task_excess=float((both-expected)/pairs), expected_window=float(hit/n))


def controls(panels):
    eligible = {k: [r for r in v if r['bad'] is not None] for k, v in panels.items()}
    return dict(train_only={j: train_budget(eligible['ttj'], j) for j in JUDGES},
                stratified={k: placement(eligible[k]) for k in ['ttj', 'participants']},
                exact_family_only=placement([x for x in eligible['participants'] if x['family'] != 'unresolved']),
                full_pass={k: dict(n=len(v), matched=sum('cost' in x for x in v),
                                   reads=sum(x.get('cost', 0) for x in v)) for k, v in eligible.items()})
