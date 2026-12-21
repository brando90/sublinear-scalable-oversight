"""Supplementary conditional intervals for descriptive averages over outer folds."""
import numpy as np
from scipy.stats import binom

from data import SEED
from calibrate import B, boot, interval


def macro_intervals(rows, plans, summaries):
    # One shared task resample per fold and replicate across policies.
    # Independent streams across test folds. Do not refit on a resample.
    rng = np.random.default_rng(SEED)
    draws = {}
    for fold in range(5):
        block = [r for r in rows if r['fold'] == fold]
        tasks, idx = np.unique([r['task'] for r in block], return_inverse=True)
        n = len(tasks)
        w = rng.multinomial(n, [1/n]*n, size=B)[:, idx]
        for name, p in plans[fold].items():
            if p.get('reasons'):
                continue
            s, a, mix = boot(block, p['judge'], p['t'], w)
            tail = lambda rate: binom.sf(p['k']-1, p['q'], rate)
            alarm = tail(a)
            d30 = tail(.3*s+.7*a)
            obs = tail(np.where(mix == 1, s, mix*s+(1-mix)*a))
            draws.setdefault(name, []).append(
                [alarm, d30, obs, (1+alarm-d30)/2, (1+alarm-obs)/2])
    out = []
    for r in summaries:
        if r['panel'] != 'ttj' or not r['decisions']:
            continue
        avg = np.mean(draws[r['rule']], axis=0)  # omit entire replicate if any rate undefined
        for metric, samples in zip(['alarm', 'detect30', 'detect_obs', 'wrong30', 'wrong_obs'], avg):
            lo, hi, valid = interval(samples)
            out.append(dict(rule=r['rule'], decisions=r['decisions'], metric=metric, point=r[metric],
                            lo=lo, hi=hi, valid=valid))
    return out
