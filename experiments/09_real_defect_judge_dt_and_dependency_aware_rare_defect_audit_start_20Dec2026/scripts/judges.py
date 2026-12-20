"""Empirical binary verdicts on TTJ28. Draw randomness only, no stochastic relabeling."""
from fractions import Fraction as F
from math import floor

import numpy as np
from scipy.stats import binom

from scripts.audit import blocks, divide, estimate
from scripts.inputs import JUDGES, require


def rate(rows, judge, bad):
    flags = [r[judge] for r in rows if r['bad'] == bad]
    return F(sum(flags), len(flags)) if flags else None


def reject(q, cutoff, p):
    return float(binom.sf(floor(q*cutoff), q, float(p)))


def replay(train, test, judge):
    a, s = [rate(train, judge, i) for i in (0, 1)]
    clean, low = [rate(test, judge, i) for i in (0, 1)]
    cell = dict(train_n=len(train), train_tasks=len({r['task'] for r in train}),
                n=len(test), tasks=len({r['task'] for r in test}), d=sum(r['bad'] for r in test),
                train_low=sum(r['bad'] for r in train),
                train_flags=[sum(r[judge] for r in train if r['bad'] == i) for i in [0, 1]],
                flags=[sum(r[judge] for r in test if r['bad'] == i) for i in [0, 1]])
    if None in (a, s, clean, low):
        return dict(cell, status='NOT_ESTABLISHED')
    tau = a+F(3, 20)*(s-a)
    actual = F(sum(r[judge] for r in test), len(test))
    detect = reject(36, tau, clean + F(3, 10)*(low-clean))
    alarm = reject(36, tau, clean)
    return dict(cell, min_flags=floor(36*tau)+1, tau=str(tau), alarm=alarm,
                detect_actual=reject(36, tau, actual), detect_30=detect,
                status='SUPPORTED' if detect >= .95 and alarm <= .05 else 'NOT_SUPPORTED')


def folds(rows, judge):
    cells = []
    for fold in range(5):
        train = [x for x in rows if x['fold'] != fold]
        test = [x for x in rows if x['fold'] == fold]
        for k in ('task', 'item'):
            require(not {x[k] for x in test} & {x[k] for x in train}, 'Fold contamination')
        cells.append(dict(fold=fold, **replay(train, test, judge)))
    outcomes = {r['status'] for r in cells}
    return dict(cells=cells, status=next(s for s in
                ('NOT_SUPPORTED', 'NOT_ESTABLISHED', 'SUPPORTED') if s in outcomes))


def diagnostic(rows, judge, b):
    bad, flag = (np.array([x[k] for x in rows]) for k in ('bad', judge))
    cells = np.array([b @ ((bad == y) & (flag == f)) for y in (1, 0) for f in (1, 0)])
    tp, fn, fp, tn = cells
    n = cells.sum(0)
    chance = ((tp+fn)*(tp+fp)+(tn+fn)*(tn+fp))/n**2
    acc = (tp+tn)/n
    phi = divide(tp*tn-fp*fn, np.sqrt((tp+fn)*(tp+fp)*(tn+fn)*(tn+fp)))
    metrics = dict(tp_fn_fp_tn=cells[:, 0].tolist(), sensitivity=estimate(divide(tp, tp+fn)),
                   fpr=estimate(divide(fp, fp+tn)), precision=estimate(divide(tp, tp+fp)),
                   accuracy=estimate(acc), kappa=estimate(divide(acc-chance, 1-chance)),
                   pearson_spearman_kendall_binary=estimate(phi))
    for field, groups in [('family', ['old', 'new']), ('large', [True, False])]:
        for y, label in [(1, 'miss'), (0, 'false_alarm')]:
            rates, counts = [], []
            for group in groups:
                selected = np.array([r.get(field) == group and r['bad'] == y for r in rows])
                errors = b @ (selected & (bad != flag))
                totals = b @ selected
                rates.append(divide(errors, totals))
                counts.append([int(errors[0]), int(totals[0])])
            metrics[f'{field}_{label}'] = dict(counts=counts, difference=estimate(rates[0]-rates[1]))
    return metrics


def run_judges(panel):
    rows = [x for x in panel if x['bad'] is not None]
    b = blocks(rows, 42)
    out = {j: dict(diagnostic=diagnostic(rows, j, b), transfer=folds(rows, j)) for j in JUDGES}
    require((rate(rows, 'argon', 0), rate(rows, 'argon', 1)) == (F(1, 96), F(27, 41)), 'Argon counts')
    base = replay(rows, rows, 'argon')
    clean = [r for r in rows if r['bad'] == 0]
    defects = [r for r in rows if r['bad'] == 1]
    n = 1+len(clean)
    a, s = F(1, 96), F(27, 41)
    tau = a+(s-a)/(2*n)
    # A fixed low file either always flags or never flags. Integrate after computing tails.
    flagged = sum(r['argon'] for r in clean)
    hit = [reject(n, tau, F(flagged+x['argon'], n)) for x in defects]
    out['argon']['descriptive'] = dict(q36=base, qN=dict(
        n=n, min_flags=floor(n*tau)+1, tau=str(tau), alarm=reject(n, tau, a),
        reject_single=float(np.mean(hit)), true_flag_contact=float(s)*(1-(1-1/n)**n),
        targets=len(hit), rejection_if_unflagged=reject(n, tau, F(flagged, n)),
        rejection_if_flagged=reject(n, tau, F(flagged+1, n))))
    return out
