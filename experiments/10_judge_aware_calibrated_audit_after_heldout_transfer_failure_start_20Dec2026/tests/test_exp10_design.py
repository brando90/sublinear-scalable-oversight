"""Independent grid, guard, gate, finite cost and dependence checks."""
import csv
from fractions import Fraction as F
from itertools import product
import json
from math import comb, floor
from pathlib import Path
import sys

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/'scripts'))
from calibrate import fit_all, fit_rule, weights
from data import get_data, JUDGES
from evaluate import equal_cost, summary

PLANS = json.loads((HERE/'results/plans.json').read_text())


def result(name):
    with (HERE/'results'/name).open() as f:
        return list(csv.DictReader(f))


def flag(r, j, t):
    return (sorted(r[k] for k in JUDGES)[1] if j == 'majority' else r[j]) <= t


def fraction(rows, y, j, t):
    values = [flag(r, j, t) for r in rows if r['bad'] == y]
    return F(sum(values), len(values))


def exact_grid(rows, judge):
    # Exact integer mass at every count until the first feasible budget.
    rates = []
    for t in range(5):
        s, a = (fraction(rows, y, judge, t) for y in (1, 0))
        rates.append(((3*s+7*a)/10, a))
    for q in range(1, 129):
        fits = []
        for t, (p, a) in enumerate(rates):
            miss, alarm = F(0), F(1)
            for i in range(q):
                miss += comb(q, i) * p**i * (1-p)**(q-i)
                alarm -= comb(q, i) * a**i * (1-a)**(q-i)
                if max(miss, alarm) <= F(1, 20):
                    fits.append((q, max(miss, alarm), t, i+1, judge))
        if fits:
            return min(fits)
    raise AssertionError('Expected feasible fit on real training split')


def test_training_only_grid_and_guard():
    data, _ = get_data()
    for f in range(5):
        train = [r for r in data['ttj'] if r['fold'] != f]
        p = PLANS[str(f)]
        assert json.loads(json.dumps(fit_all(train))) == p
        optima = {}
        for j in (*JUDGES, 'majority'):
            q, err, t, k, _ = optima[j] = exact_grid(train, j)
            saved = p['fit_'+j if j in JUDGES else j]
            assert saved['feasible'] and saved['worst'] == pytest.approx(float(err), abs=1e-12)
            assert (saved['q'], saved['t'], saved['k']) == (q, t, k)
        q, _, t, k, j = min(optima[x] for x in JUDGES)
        assert p['winner'] == p['fit_'+j]
        decision = p['selective']
        other = [g for g in range(5) if g != f]
        assert set(map(int, decision['group_gaps'])) == set(other)
        reasons = []
        for g in other:
            sub = [x for x in train if x['fold'] == g]
            gap = fraction(sub, 1, j, t) - fraction(sub, 0, j, t)
            assert decision['group_gaps'][str(g)] == float(gap)
            if gap <= 0:
                reasons.append('group'+str(g))
        # Aggregate by task first, independently of the file-weight matrix.
        blocks = [[x for x in train if x['task'] == k] for k in sorted({x['task'] for x in train})]
        n = len(blocks)
        sample = np.random.default_rng(20261220).multinomial(n, [1/n]*n, size=2000)
        table = [[sum(x['bad'] == y and flag(x, j, t) == v for x in block)
                  for y, v in ((1, True), (1, False), (0, True), (0, False))] for block in blocks]
        tp, fn, fp, tn = (sample @ table).T
        valid = ((tp+fn) > 0) & ((fp+tn) > 0)
        gaps = (tp[valid]/(tp+fn)[valid]) - (fp[valid]/(fp+tn)[valid])
        lo, hi = np.quantile(gaps, [.025, .975])
        assert decision['train_interval'] == pytest.approx([lo, hi, len(gaps)])
        if lo <= .2:
            reasons.append('margin')
        if len(gaps) < 1900:
            reasons.append('sparse')
        assert sorted(reasons) == sorted(decision['reasons'])


def test_boundary_controls():
    train = [dict(task=str(i), fold=i%4, bad=y, **{j: 5*(1-y) for j in JUDGES})
             for i, y in product(range(8), range(2))]
    p = fit_all(train)
    assert p['winner']['q'] == 9 and not p['selective']['reasons']
    w = weights(train)
    assert np.all(w[:, ::2] == w[:, 1::2])
    blind = [dict(r, **{j: 5 for j in JUDGES}) for r in train]
    assert not fit_rule(blind, 'argon')['feasible']
    assert {'margin', 'infeasible'} <= set(fit_all(blind)['selective']['reasons'])
    missing = [r for r in train if r['fold'] or r['bad']]
    assert 'group0' in fit_all(missing)['selective']['reasons']


def test_exact_equal_cost_on_tiny_lists():
    c = dict(low=1, high=2, tp=1, fp=1, gap=.5, s=1., a=.5)
    p = dict(judge='majority', boundary='1/3')
    obs, clean, model = equal_cost(c, p)
    assert obs['census'] == 1 and clean['census'] == 1
    assert obs['replacement'] == pytest.approx(20/27)
    assert clean['replacement'] == pytest.approx(.75)
    assert clean['single_budget_replacement'] is None
    # Integrate over every ordered 3-slot fleet and every sequence of three visits.
    full = sampled = F(0)
    for fleet in product([0, 1], repeat=3):
        w = F(13, 20)**sum(fleet) * F(7, 20)**(3-sum(fleet))
        full += w*(sum(fleet) >= 2)
        for visit in product(range(3), repeat=3):
            sampled += w*(sum(fleet[i] for i in visit) >= 2)/27
    assert model['census'] == pytest.approx(float(full))
    assert model['replacement'] == pytest.approx(float(sampled))
    assert model['single_budget_replacement'] == pytest.approx(.65)


def test_costs_gates_and_missing_cells():
    cells = result('cells.csv')
    paired = result('equal_cost.csv')
    for c in cells:
        stop = int(c['abstain'])
        q = int(c['q'])
        h = int(c['high'])
        n = h + int(c['low'])
        m = 3 if c['judge'] == 'majority' else 1
        assert int(c['draws']) == (1-stop)*q
        assert int(c['mixed_total']) == (n if stop else q*m)
        if h:
            assert int(c['clean_total']) == (h if stop else q*m)
        if h and not stop:
            assert int(c['joint_pass']) == (q*m < h and float(c['alarm']) <= .05 and
                                            min(float(c[k]) for k in ('detect30', 'detect_obs')) >= .95)
        refs = [r for r in paired if all(c[k] == r[k] for k in ('panel', 'rule', 'fold'))]
        assert len(refs) == (0 if stop else 3 if h else 1)
        for r in refs:
            slots = h if r['condition'] == 'clean' else n
            assert int(r['same_panel_reads']) == slots*m
            assert int(r['single_budget_reads']) == slots//m*m
            plan = PLANS[r['fold']][r['rule']]
            assert int(r['census_k']) == floor(slots*F(plan['boundary']))+1
            if r['condition'] != '30':
                count = int(c['fp']) + (int(c['tp']) if r['condition'] == 'obs' else 0)
                assert float(r['census']) == (count >= int(r['census_k']))
    blank = dict(panel='ttj', rule='selective', abstain=1, draws=0, judge_reads=0, mixed_full=10,
                 clean_full=7, mixed_total=10, clean_total=7, mixed_same_full=10, clean_same_full=7)
    abstain = summary([blank]*5)
    assert abstain['verdict'] == 'NOT_ESTABLISHED' and abstain['wrong30'] is None
    good = dict(blank, abstain=0, joint_pass=1, mixed_total=3, clean_total=3, draws=3, judge_reads=3,
                accuracy30=1, accuracy_obs=1, cost_pass=1, alarm=.01, detect30=.97, detect_obs=.99, wrong30=.02, wrong_obs=.01)
    assert summary([blank, good])['verdict'] == 'SUPPORTED'
    assert summary([blank, dict(good, joint_pass=0, cost_pass=0, clean_total=7)])['verdict'] == 'NOT_SUPPORTED'


def test_historical_replay_matches_09():
    prev, = HERE.parent.glob('09_*/results/judges.json')
    old = json.loads(prev.read_text())
    rows = [c for c in result('cells.csv') if c['panel'] == 'ttj' and c['rule'].startswith('historical')]
    assert len(rows) == 15
    for c in rows:
        ref, = [r for r in old[c['judge']]['transfer']['cells'] if r['fold'] == int(c['fold'])]
        assert PLANS[c['fold']][c['rule']]['boundary'] == ref['tau']
        assert int(c['k']) == ref['min_flags']
        for new, key in [('alarm', 'alarm'), ('detect30', 'detect_30'), ('detect_obs', 'detect_actual')]:
            assert abs(float(c[new])-ref[key]) <= 1e-12
        assert int(c['accuracy30']) == (ref['status'] == 'SUPPORTED')


def test_summary_and_report():
    cells = result('cells.csv')
    table = [line for line in (HERE/'results.md').read_text().splitlines()
             if line.startswith(('| Historical ', '| Calibrated ', '| Training winner |', '| Selective winner |'))]
    ttj = [r for r in result('summary.csv') if r['panel'] == 'ttj']
    assert len(ttj) == len(table) == 9
    for line, r in zip(table, ttj):
        active = [c for c in cells if c['panel'] == 'ttj' and c['rule'] == r['rule'] and not int(c['abstain'])]
        def accuracy(c, mixture):
            return (float(c['detect'+mixture]) >= .95 and float(c['alarm']) <= .05 and
                    float(c['wrong'+mixture]) <= .05)
        both = sum(accuracy(c, '30') and accuracy(c, '_obs') for c in active)
        assert int(r['accuracy_both_pass']) == both
        assert int(r['passed']) == sum(accuracy(c, '30') and accuracy(c, '_obs') and
                                       int(c['judge_reads']) < int(c['high']) for c in active)
        for kind in ('mixed', 'clean'):
            assert int(r[kind+'_total']) == int(r[kind+'_human']) + int(r[kind+'_judge'])
        def percent(key):
            return f"{100*sum(float(c[key]) for c in active)/len(active):.2f}"
        fields = [f'{both}/{len(active)}', percent('detect30')+' / '+percent('detect_obs'),
                  percent('alarm'), percent('wrong30')+' / '+percent('wrong_obs'), r['draws'],
                  r['mixed_total']+' / '+r['clean_total']]
        assert [s.strip() for s in line.split('|')[2:-1]] == fields
