"""Independent source-to-rejection check. No replay imports or saved flag inputs."""
import csv
import hashlib
import json
import os
from collections import defaultdict
from fractions import Fraction
from itertools import product
from math import comb
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
JUDGES = ('argon', 'opus', 'astra')
RULES = [f'{mode}_{j}' for mode in ('historical', 'fit') for j in JUDGES]
RULES += ['majority', 'winner', 'selective']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extremes(votes):
    labels = {}
    for item, scores in votes.items():
        assert scores and all(0 <= s <= 5 for s in scores)
        mean = Fraction(sum(scores), len(scores))
        if mean <= Fraction(5, 2) or mean >= Fraction(9, 2):
            labels[item] = mean <= Fraction(5, 2)
    return labels


def raw_panels():
    receipt, = HERE.parent.glob('09_*/results/inputs.json')
    assert digest(receipt) == 'a2771aaf72d9fa8c8cdbbb92a47301395bb10bd6878eb4b504ded115ecb54441'
    frozen = json.loads(receipt.read_text())
    manifest, = HERE.parent.glob('02_*/results/input_provenance.json')
    assert digest(manifest) == frozen['exp02_manifest']
    vb = Path(os.getenv('VERIBENCH_DATASET', Path.home() / 'veribench/veribench_dataset'))
    paths = [Path(r['path']) for r in json.loads(manifest.read_text())['read_only_files']]
    participants = list((vb / 'human_labels').glob('participant*.tsv'))
    assert {p.name: digest(p) for p in paths + participants} == frozen['files']

    tasks, folds, human = {}, {}, {}
    for path in paths:
        if path.name.startswith('human_ratings_'):
            with path.open() as f:
                for row in csv.DictReader(f):
                    item = row['item']
                    assert item not in human
                    tasks[item] = row['task']
                    folds[item] = int(row['cv5_fold'])
                    human[item] = list(map(int, row['ratings_sorted_0to5_rater_identity_removed'].split()))
                    assert len(human[item]) == int(row['n_ratings'])
    assert len(human) == 175 and set(folds.values()) == set(range(5))
    assert len(set(zip(tasks.values(), folds.values()))) == len(set(tasks.values()))

    scores = {}
    for judge in JUDGES:
        stream, = [p for p in paths if p.name.startswith('h4_') and judge in p.name]
        scores[judge] = {}
        for line in stream.read_text().splitlines():
            verdict = json.loads(line)
            item = verdict['id']
            assert verdict['status'] == 'ok' and item not in scores[judge]
            score = verdict['parsed']['final_score_0_5']
            assert score in range(6)
            scores[judge][item] = score
        assert scores[judge].keys() == human.keys()
    scores['majority'] = {i: sorted(scores[j][i] for j in JUDGES)[1] for i in human}

    generated = {p.stem for p in (vb / 'generated_agents').rglob('*.lean')}
    secondary = defaultdict(list)
    for path in participants:
        for row in path.read_text().splitlines()[1:]:
            _, candidate, *rating = row.split()
            item = Path(candidate).stem
            if rating and item in generated:
                assert tasks[item] == item.rsplit('__agent', 1)[0]
                secondary[item].append(int(rating[0]))
    assert len(secondary) == 75 and sum(map(len, secondary.values())) == 342
    return tasks, folds, scores, {'ttj': extremes(human), 'participants': extremes(secondary)}


def tail(q, k, p):
    """Sum the integer probability masses, rounding only in the final division."""
    x, n = p.numerator, p.denominator
    return sum(comb(q, i) * x**i * (n-x)**(q-i) for i in range(k, q+1)) / n**q


def recount(labels, tasks, flags):
    low = {i for i, y in labels.items() if y}
    high = labels.keys() - low
    return dict(tasks=len({tasks[i] for i in labels}), low=len(low), high=len(high),
                tp=len(low & flags), fp=len(high & flags))


def test_raw_counts_and_rejection():
    tasks, folds, scores, panels = raw_panels()
    with (HERE / 'results/cells.csv').open() as f:
        rows = list(csv.DictReader(f))
    by_key = {(r['panel'], int(r['fold']), r['rule']): r for r in rows}
    assert len(rows) == len(by_key)
    assert set(by_key) == set(product(panels, range(5), RULES))
    for key, row in by_key.items():
        panel, fold, rule = key
        train = {i: y for i, y in panels['ttj'].items() if folds[i] != fold}
        test = {i: y for i, y in panels[panel].items() if folds[i] == fold}
        assert train.keys().isdisjoint(test)
        assert {tasks[i] for i in train}.isdisjoint(tasks[i] for i in test)
        judge = row['judge']
        t, q, k, stop = (int(row[c]) for c in ('t', 'q', 'k', 'abstain'))
        assert 0 <= t <= 4 and 1 <= k <= q <= 128 and stop in (0, 1)
        assert not stop or rule == 'selective'
        if rule in ('winner', 'selective'):
            assert judge in JUDGES
        else:
            assert judge == rule.split('_')[-1]
        fixed = by_key['ttj', fold, 'winner' if rule == 'selective' else rule]
        for col in ('judge', 't', 'q', 'k'):
            assert row[col] == fixed[col], (key, col)
        assert row['abstain'] == by_key['ttj', fold, rule]['abstain']

        flags = {i for i, score in scores[judge].items() if score <= t}
        training, held = recount(train, tasks, flags), recount(test, tasks, flags)
        for prefix, counts in [('train_', training), ('', held)]:
            for col, value in counts.items():
                assert int(row[prefix+col]) == value, (key, prefix+col)
        if rule.startswith('historical_'):
            s = Fraction(training['tp'], training['low'])
            a = Fraction(training['fp'], training['high'])
            assert (t, q, k) == (3, 36, int(36 * (a + Fraction(3, 20) * (s-a))) + 1)

        low, high, tp, fp = (held[c] for c in ('low', 'high', 'tp', 'fp'))
        expected = dict.fromkeys(('alarm', 'detect_obs', 'detect30', 'wrong30', 'wrong_obs'))
        if not stop:
            if high:
                a = Fraction(fp, high)
                expected['alarm'] = tail(q, k, a)
            if low:
                expected['detect_obs'] = tail(q, k, Fraction(tp+fp, len(test)))
            if low and high:
                expected['detect30'] = tail(q, k, (3 * Fraction(tp, low) + 7*a) / 10)
                for mix in ('30', '_obs'):
                    expected['wrong'+mix] = (1 - expected['detect'+mix] + expected['alarm']) / 2
        for col, value in expected.items():
            if value is None:
                assert row[col] == '', (key, col)
            else:
                assert float(row[col]) == pytest.approx(value, abs=1e-12), (key, col)
