"""Differential tests. Descriptive screens apply to the observed lists only."""
from itertools import combinations
import numpy as np
from scipy.stats import kendalltau, pearsonr, spearmanr, rankdata

from data import JUDGES
from calibrate import flags


def strata(rows, z, key, value):
    idx = [i for i, r in enumerate(rows) if r['bad'] and
           (r['source'] if key == 'source' else r['mean'] <= 1) == value]
    return int(z[idx].sum()), len(idx)


def screen(c, rows):
    out = {k: c[k] for k in ('panel', 'fold', 'rule', 'judge', 't', 'tp', 'low', 'fp', 'high',
                             's', 'a', 'train_gap', 'train_gap_lo', 'train_gap_hi',
                             'gap', 'gap_lo', 'gap_hi', 'gap_valid')}
    z = flags(rows, c['judge'], c['t'])
    failures, complete = [], False
    for key, values in [('source', {'old': 'old', 'new': 'new'}),
                        ('severity', {'le1': True, 'above1': False})]:
        eligible = []
        for label, value in values.items():
            hits, n = strata(rows, z, key, value)
            out[label+'_flags'], out[label+'_n'] = hits, n
            if n >= 10:
                eligible.append(hits/n)
                if hits/n < .20:
                    failures.append(label)
        if len(eligible) == 2:
            complete = True
            if abs(eligible[0]-eligible[1]) >= .30-1e-12:
                failures.append(key+'_spread')
    out['A4'] = ','.join(failures) or ('no breach' if complete else 'NOT_ESTABLISHED')
    out['A5_zero'] = None if not c['high'] else int(c['fp'] == 0)
    out['A5_above_1pct'] = None if not c['high'] else int(c['a'] > .01)
    g = c['gap']
    out['positive'] = None if g is None else int(g > 0)
    out['inside_train'] = None if g is None else int(c['train_gap_lo'] <= g <= c['train_gap_hi'])
    if c['judge'] == 'majority':
        for label, y in [('s', 1), ('a', 0)]:
            group = [r for r in rows if r['bad'] == y]
            if group:
                a, b, d = (flags(group, j, c['t']).mean() for j in JUDGES)
                out[label+'_independent'] = a*b+a*d+b*d-2*a*b*d
    return out


def corr(x, y, f):
    return float(f(x, y).statistic) if len(x) > 1 and np.ptp(x) and np.ptp(y) else None


def correlations(rows, panel, fold):
    human = np.array([r['mean'] for r in rows])
    pred = {j: np.array([r[j] for r in rows]) for j in JUDGES}
    header = dict(panel=panel, fold=fold, tasks=len({r['task'] for r in rows}), files=len(rows))
    for j, k in combinations(JUDGES, 2):
        x, y = pred[j]-human, pred[k]-human
        rho = corr(x, y, pearsonr)
        yield dict(header, first=j, second=k, pearson=rho, spearman=corr(x, y, spearmanr),
                   kendall=corr(x, y, kendalltau), A6_above_10pct=None if rho is None else int(rho > .10))


def agreement(c, rows):
    human = np.array([r['mean'] for r in rows])
    y = np.array([r['bad'] for r in rows])
    pred = np.array([r[c['judge']] for r in rows])
    tp, fp, l, h = (c[x] for x in ('tp', 'fp', 'low', 'high'))
    n = l+h
    acc = (tp+h-fp)/n
    chance = ((tp+fp)*l+(n-tp-fp)*h)/n**2
    auc = (rankdata(-pred)[y == 1].sum()-l*(l+1)/2)/(l*h) if l*h else None
    return dict(panel=c['panel'], fold=c['fold'], rule=c['rule'], n=n, tasks=c['tasks'],
                mean_judge=pred.mean(), mean_human=human.mean(), bias=(pred-human).mean(),
                mae=abs(pred-human).mean(), pearson=corr(pred, human, pearsonr),
                spearman=corr(pred, human, spearmanr), kendall=corr(pred, human, kendalltau),
                accuracy=acc, precision=tp/(tp+fp) if tp+fp else None, recall=c['s'],
                kappa=(acc-chance)/(1-chance) if chance < 1 else None, auc=auc)
