"""Boundary, leakage, provenance and independent arithmetic checks."""
import csv
import json
import math
import runpy
import sys
from fractions import Fraction as F
from itertools import combinations, product
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import audit as au
from scripts import inputs as inp
from scripts import judges as j
from scripts import controls as ct


def read(name):
    return json.loads((ROOT/'results'/name).read_text())


def test_thresholds():
    assert [inp.rating(v) for v in ([0], [2, 3], [3], [4], [4, 5], [5])] == [1, 1, None, None, 0, 0]
    for v in ([], [6], [-1]):
        with pytest.raises(ValueError):
            inp.rating(v)


def test_participant_missing_and_separators(tmp_path):
    p = tmp_path/'tiny.tsv'
    p.write_text('header\na.lean\ta__agent0.lean 1\nb.lean\tb__agent0.lean\t\nc.lean\tc__agent1.lean\t3\n')
    rows, counts = inp.participant_rows([p], {'a__agent0': {}})
    assert len(rows) == rows[0]['bad'] == 1
    assert counts['missing'] == counts['unmatched'] == counts['space_separator'] == 1


def test_graph_excludes_proofs_and_comments(tmp_path):
    p = tmp_path/'X.lean'
    p.write_text('def a := 1\ndef b := a\ndef z := 3\n/- z -/\ntheorem c : b = 1 := by exact z\n')
    parser = runpy.run_path(str(inp.prior('03_*/scripts/run_exp03_spec_dependency_dt.py')))
    assert inp.graph(p, parser) == [('c', {'a', 'b'})]


def test_multiset_matching_grouping_and_shared_cost():
    gold = [('a', {'d', 'e'}), ('a', {'d'}), ('b', set()), ('c', set())]
    rows = [dict(r, item='f') for r in inp.name_slots(gold, [('a', set()), ('renamed', set())])]
    assert [r['bad'] for r in rows] == [0, 1, 1, 1]
    starts, costs, mx = au.grouped_cost(rows)
    assert (starts.sum(), costs.sum(), mx) == (3, 7+3+3, 2)
    assert au.grouped_cost(rows+[dict(rows[0], item='g')])[0].sum() == 4


def test_geometric_minimality_and_lean_floor():
    assert np.isnan(au.budget(0))
    for n in range(1, 60):
        for k in range(1, n+1):
            q = int(au.budget(k/n))
            assert 20*(n-k)**q <= n**q
            assert 20*(n-k)**(q-1) > n**(q-1)
        # N slots in n groups, R charged reads. Check the conditional theorem at equality and above.
        for slots in [n, n+17]:
            for reads in [2*slots, 2*slots+n]:
                assert 38*slots*n <= 20*int(au.budget(1/n))*reads


def test_group_detection_and_unique_owner():
    for owners in product(range(3), repeat=4):
        for lost in range(4):
            flags = {h for h in range(3) if any(i == lost and h == owners[i] for i in range(4))}
            assert flags == {owners[lost]}
        for bad in product([False, True], repeat=4):
            checked = {owners[i] for i in range(4) if bad[i]}
            assert bool(checked) == any(bad)


def test_cyclic_vs_permutation():
    for n in range(4, 10):
        for d in range(n+1):
            hits = []
            for indexes in combinations(range(n), d):
                mask = np.isin(np.arange(n), indexes)
                expected = [any(mask[(i+k) % n] for k in range(4)) for i in range(n)]
                assert au.cyclic(mask).tolist() == expected
                hits.append(sum(expected)/n)
            assert np.mean(hits) == pytest.approx(1-math.comb(n-d, 4)/math.comb(n, 4))


def test_weighted_mixture_and_absent_targets():
    q = au.weighted_budget(np.array([6, 6, 6]), np.array([1, 2, 3]),
                           np.array([[1, 0, 1], [0, 1, 0], [0, 0, 0]]))
    for i, levels in enumerate([[1, 3], [2]]):
        def miss(t):
            return sum((1-F(w, 6))**t for w in levels)/len(levels)
        assert miss(int(q[i])) <= F(1, 20) < miss(int(q[i])-1)
    assert np.isnan(q[2])


def test_task_blocks_and_gates():
    b = au.blocks([{'task': t} for t in ('a', 'a', 'b')], 1)
    assert (b[:, 0] == b[:, 1]).all() and (b[:, 1]+b[:, 2] == 2).all()
    grid = np.tile(au.COPIES.astype(float), (2001, 1))
    assert au.fit(grid)['linear'] == 'SUPPORTED'
    assert au.fit(grid**0)['sublinear'] == 'SUPPORTED'
    grid[-110:] = np.nan
    assert au.fit(grid)['linear'] == 'NOT_ESTABLISHED'


def test_strict_cutoff_and_no_test_fit():
    assert j.reject(4, F(1, 2), F(1, 2)) == pytest.approx(5/16)
    train = [dict(task='a', bad=0, flag=0), dict(task='a', bad=1, flag=1)]
    test = [dict(x, task='b') for x in train]
    first = j.replay(train, test, 'flag')
    test[1]['flag'] = 0
    second = j.replay(train, test, 'flag')
    assert first['tau'] == second['tau'] == '3/20'
    assert first['detect_30'] > second['detect_30'] == 0
    assert j.replay(train, test[:1], 'flag')['status'] == 'NOT_ESTABLISHED'
    with pytest.raises(ValueError):
        j.folds([dict(task='a', item=str(i), fold=i) for i in range(5)], 'flag')


def test_frozen_folds_and_replay():
    saved = read('judges.json')
    for judge in inp.JUDGES:
        cells = saved[judge]['transfer']['cells']
        assert sum(x['n'] for x in cells) == 137
        assert sum(x['d'] for x in cells) == 41
        assert sum(x['tasks'] for x in cells) == 46
        assert all(x['train_tasks'] + x['tasks'] == 46 for x in cells)
        for r in cells:
            a, s = r['flags']
            p = F(7, 10)*F(a, r['n']-r['d']) + F(3, 10)*F(s, r['d'])
            exact = sum(math.comb(36, k)*p**k*(1-p)**(36-k) for k in range(r['min_flags'], 37))
            assert float(exact) == pytest.approx(r['detect_30'])
        assert cells[1]['flags'][1] == 0 and cells[1]['d'] == 4


def test_receipt_consistency():
    info, curves = read('inputs.json'), read('scaling.json')
    assert info['protocol'] == inp.sha(ROOT/'PROTOCOL.md')
    assert info['ordered_units'] == json.loads(inp.prior('07_*/results/input_provenance.json').read_text())['ordered_units_sha256']
    with (ROOT/'results/name_counts.csv').open() as f:
        ledger = list(csv.DictReader(f))
    assert len(ledger) == info['pairing']['paired']
    assert sum(int(x['gaps']) for x in ledger) == curves['names']['d']
    assert sum(max(int(x['gold'])-int(x['emitted']), 0) for x in ledger) == info['pairing']['shortfall']
    assert curves['names']['group_cost_sum'] >= 2*curves['names']['n']
    for v in curves.values():
        for k, r in v['rules'].items():
            slope = np.polyfit(np.log(v['sizes']), np.log(r['q']), 1)[0]
            assert r['queries_fit']['point'] == pytest.approx(slope)
            if k not in ('fan', 'fan_shuffle'):
                for n, q in zip(v['sizes'], r['q']):
                    p = {'dense': v['d']/v['n'], 'dense4': v['one_start']['four'],
                         'single': 1/n, 'single4': 4/n, 'group': v['n']/(n*v.get('groups', 1))}[k]
                    assert (1-p)**q <= .05 < (1-p)**(q-1)
            assert np.ptp(np.array(r['reads'])/r['q']) < 1e-10
            assert r['reads_fit']['point'] == pytest.approx(r['queries_fit']['point'])


def test_lean_declarations():
    receipt = read('lean_check.json')
    assert receipt['outcome'] == 'passed' and len(receipt['axioms']) == 11
    assert set().union(*receipt['axioms'].values()) <= {'propext', 'Quot.sound', 'Classical.choice'}
    code = (ROOT.parents[1]/'lean/SublinearOversight/RealDefectAudit.lean').read_text()
    assert 'sorry' not in code and 'admit' not in code
    for name in receipt['axioms']:
        assert name.rsplit('.', 1)[1] in code


def test_concentration_conditioning_and_copy_boundaries():
    rows = [dict(family=f, bad=int(f == 1), task=f) for f in [1, 1, 0, 0, 0, 0]]
    c = au.cluster(rows, 'task')
    assert c['pairs'] == 7 and c['both'] == 1
    assert c['excess'] == pytest.approx(1/7-1/15)
    assert ct.placement(rows)['task_excess'] == 0
    mask = [r['bad'] for r in rows]
    assert au.cyclic(np.tile(mask, 3)).mean() == ct.placement(rows)['expected_window']


def test_error_contrast_sign_and_denominators():
    rows = [dict(bad=y, flag=f, large=big, family='old' if big else 'new')
            for y, f, big in [(1, 0, True), (1, 1, True), (1, 1, False),
                              (0, 1, False), (0, 0, True)]]
    d = j.diagnostic(rows, 'flag', np.ones((2, 5), dtype=int))
    assert d['tp_fn_fp_tn'] == [2, 1, 1, 1]
    for field in ['family', 'large']:
        assert d[field+'_miss']['difference']['point'] == .5
        assert d[field+'_false_alarm']['difference']['point'] == -1


def test_training_search_uses_only_training_rates():
    data = read('judges.json')
    saved = read('controls.json')
    for judge in inp.JUDGES:
        for r, check in zip(data[judge]['transfer']['cells'], saved['train_only'][judge]):
            a = F(r['train_flags'][0], r['train_n']-r['train_low'])
            s = F(r['train_flags'][1], r['train_low'])
            def passes(q):
                return j.reject(q, F(r['tau']), a) <= .05 and j.reject(q, F(r['tau']), a+F(3, 10)*(s-a)) >= .95
            assert passes(check['q']) and not any(passes(q) for q in range(1, check['q']))


def test_recount_raw_verdicts_and_alignment():
    # Optional on external clones. The actual run has all nine local files.
    manifest = json.loads(inp.prior('02_*/results/input_provenance.json').read_text())
    paths = [Path(r['path']) for r in manifest['read_only_files']]
    if not all(p.exists() for p in paths) or not inp.VB.is_dir():
        pytest.skip('Requires pinned external inputs')
    inp.verify()
    agents, slots, ledger, pairs = inp.graphs()
    assert pairs == read('inputs.json')['pairing']
    assert sum(r['bad'] for r in slots) == len(slots) == 2582
    assert {x['family'] for x in ledger if x['item'].startswith('binary_search__')} == {'cs_set'}
    people = {}
    for p in paths:
        if p.name.startswith('human_ratings_'):
            with p.open() as f:
                for r in csv.DictReader(f):
                    scores = list(map(int, r['ratings_sorted_0to5_rater_identity_removed'].split()))
                    people[r['item']] = (int(r['cv5_fold']), sum(scores)/len(scores), r['set'])
    assert set(agents) & people.keys() == {k for k, v in people.items() if v[2] == 'old'}
    for p in paths:
        if p.suffix != '.jsonl':
            continue
        judge = p.name.split('_')[2]
        verdicts = {x['id']: x['parsed']['final_score_0_5'] for x in map(json.loads, p.read_text().splitlines())}
        assert verdicts.keys() == people.keys()
        for cell in read('judges.json')[judge]['transfer']['cells']:
            hits = [v[1] for k, v in people.items() if v[0] == cell['fold'] and verdicts[k] <= 3]
            assert cell['flags'] == [sum(m >= 4.5 for m in hits), sum(m <= 2.5 for m in hits)]
