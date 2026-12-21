"""Frozen-policy evaluation on one test fold. No parameter search."""
from fractions import Fraction
from math import floor
from statistics import mean

import numpy as np
from scipy.stats import binom

from calibrate import EPS, counts, rates, boot, interval


def measured(out, name, point, draws):
    out[name] = float(point) if point is not None else None
    for key, val in zip(('_lo', '_hi', '_valid'), interval(draws)):
        out[name+key] = val


def summarize_rates(rows, plan, w):
    c = counts(rows, plan['judge'], plan['t'])
    s, a = rates(c)
    bs, ba, mix = boot(rows, plan['judge'], plan['t'], w)
    measured(c, 's', s, bs)
    measured(c, 'a', a, ba)
    measured(c, 'gap', None if None in (s, a) else s-a, bs-ba)
    return c, (bs, ba, mix)


def equal_cost(c, plan):
    """Observed and clean are literal lists. Integrate over frozen 30% lists."""
    tau = Fraction(plan['boundary'])
    m = 3 if plan['judge'] == 'majority' else 1
    out = []
    for condition in ('obs', 'clean', '30'):
        n = c['high'] + (c['low'] if condition != 'clean' else 0)
        if not n or (condition == '30' and c['gap'] is None):
            continue
        full_k = floor(tau*n)+1
        if condition == '30':
            hits = np.arange(n+1)
            mass = binom.pmf(hits, n, .3*c['s'] + .7*c['a'])
        else:
            hits = np.array([c['fp'] + (c['tp'] if condition == 'obs' else 0)])
            mass = np.ones(1)
        census = float(mass @ (hits >= full_k))

        def sample(q):
            if q == 0:
                return None
            return float(mass @ binom.sf(floor(tau*q), q, hits/n))

        out.append(dict(condition=condition, slots=n, same_panel_reads=n*m,
                        census_k=full_k, census=census, replacement=sample(n),
                        single_budget_draws=n//m, single_budget_reads=m*(n//m),
                        single_budget_replacement=sample(n//m)))
    return out


def evaluate(panel, fold, rule, plan, train, test, wt, we):
    identity = dict(panel=panel, fold=fold, rule=rule, judge=plan['judge'], t=plan['t'],
                    q=plan['q'], k=plan['k'], abstain=int(bool(plan.get('reasons'))))
    fitted, _ = summarize_rates(train, plan, wt)
    c, (bs, ba, bm) = summarize_rates(test, plan, we)
    out = dict(identity, **{'train_'+k: v for k, v in fitted.items()}, **c)
    abstain = out['abstain']
    n, h = c['low']+c['high'], c['high']
    q, k = plan['q'], plan['k']
    m = 3 if plan['judge'] == 'majority' else 1
    reads = 0 if abstain else q*m
    out.update(draws=0 if abstain else q, judge_reads=reads, mixed_full=n, clean_full=h,
               mixed_total=n if abstain else reads, clean_total=(h if abstain else reads) if h else None,
               mixed_same_full=n*m, clean_same_full=h*m)
    s, a = c['s'], c['a']

    def tail(p):
        return binom.sf(k-1, q, p)

    # An observed mixture with no highs can still be replayed on the low list.
    obs = (c['tp']+c['fp'])/n if n and c['low'] else None
    obs_b = np.where(bm == 1, bs, np.where(bm == 0, np.nan, bm*bs+(1-bm)*ba))
    both = c['gap'] is not None
    p30 = .3*s+.7*a if both else None
    for key, prob, sims in [('alarm', a, ba), ('detect30', p30, .3*bs+.7*ba),
                            ('detect_obs', obs, obs_b)]:
        if abstain or prob is None:
            measured(out, key, None, np.array([]))
        else:
            measured(out, key, tail(prob), tail(sims))
    for suffix, sims in [('30', .3*bs+.7*ba), ('_obs', obs_b)]:
        d, f = out['detect'+suffix], out['alarm']
        val = draws = None
        if d is not None and f is not None:
            val, draws = (f+1-d)/2, (tail(ba)+1-tail(sims))/2
        measured(out, 'wrong'+suffix, val, draws if draws is not None else np.array([]))
        out['accuracy'+suffix] = None if val is None else int(
            f <= .05+EPS and d >= .95-EPS and val <= .05+EPS)
    out['cost_pass'] = None if abstain or not h else int(reads < min(n, h))
    checks = [out[key] for key in ('accuracy30', 'accuracy_obs', 'cost_pass')]
    out['joint_pass'] = 0 if 0 in checks else None if None in checks else 1
    comparisons = [] if abstain else [dict(identity, **r) for r in equal_cost(c, plan)]
    return out, comparisons


def summary(rows):
    active = [c for c in rows if not c['abstain']]
    tested = [c for c in active if c['joint_pass'] is not None]
    out = dict(panel=rows[0]['panel'], rule=rows[0]['rule'], folds=len(rows),
               abstained=len(rows)-len(active), decisions=len(active), evaluated=len(tested),
               passed=sum(c['joint_pass'] for c in tested), draws=sum(c['draws'] for c in rows),
               judge_reads=sum(c['judge_reads'] for c in rows))
    paired = [r for r in active if r['accuracy30'] is not None and r['accuracy_obs'] is not None]
    out.update(accuracy30_pass=sum(r['accuracy30'] for r in paired),
               accuracy_obs_pass=sum(r['accuracy_obs'] for r in paired),
               accuracy_both_pass=sum(r['accuracy30'] and r['accuracy_obs'] for r in paired),
               cost_pass=sum(r['cost_pass'] for r in paired))
    for key in ('alarm', 'detect30', 'wrong30', 'detect_obs', 'wrong_obs'):
        values = [c[key] for c in active if c[key] is not None]
        out[key+'_n'] = len(values)
        out[key] = mean(values) if values else None
        if key.startswith('wrong'):
            out[key+'_mass'] = sum(values)/len(rows) if len(values) == len(active) else None
    for kind in ('mixed', 'clean'):
        available = [r for r in rows if r[kind+'_full']]
        out[kind+'_folds'] = len(available)
        out[kind+'_human'] = sum(r[kind+'_full'] for r in available if r['abstain'])
        out[kind+'_judge'] = sum(r['judge_reads'] for r in available)
        for tag in ('total', 'full', 'same_full'):
            key = kind+'_'+tag
            out[key] = sum(r[key] for r in available)
    failed = any(c['joint_pass'] == 0 for c in active)
    for kind in ('mixed', 'clean'):
        if active and out[kind+'_folds'] == len(rows):
            failed |= out[kind+'_total'] >= out[kind+'_full']
    missing = len(tested) != len(active) or not active or out['clean_folds'] != len(rows)
    out['verdict'] = 'NOT_SUPPORTED' if failed else 'NOT_ESTABLISHED' if missing else 'SUPPORTED'
    return out
