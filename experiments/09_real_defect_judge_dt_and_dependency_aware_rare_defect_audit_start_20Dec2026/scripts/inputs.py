"""Frozen inputs for Experiment 09. Never write to upstream directories."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import json
import os
import platform
import re
import runpy

import matplotlib
import numpy as np
import scipy

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / 'results'
VB = Path(os.environ.get('VERIBENCH_DATASET', Path.home() / 'veribench/veribench_dataset'))
JUDGES = ('argon', 'opus', 'astra')


def prior(pattern):
    path, = HERE.parent.glob(pattern)
    return path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def write(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')


def verify():
    ref = prior('02_*/results/input_provenance.json')
    files = {}
    for r in json.loads(ref.read_text())['read_only_files']:
        p = Path(r['path'])
        require(sha(p) == r['sha256'], f'Source mismatch: {p.name}')
        files[p.name] = p
    participants = sorted((VB / 'human_labels').glob('participant*.tsv'))
    require(len(files) == 9 and len(participants) == 5, 'Incomplete inputs')
    prev = json.loads(prior('07_*/results/input_provenance.json').read_text())
    actual, _, _ = runpy.run_path(str(prior('07_*/scripts/fleets.py')))['load_inputs']()
    require(all(prev[k] == v for k, v in actual.items()), 'Experiment 07 mismatch')
    info = dict(seed=20261220, paid_api_usd=0, cpu=platform.machine(),
                python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                matplotlib=matplotlib.__version__, protocol=sha(HERE / 'PROTOCOL.md'),
                exp02_manifest=sha(ref), exp07_manifest=sha(prior('07_*/results/input_provenance.json')),
                ordered_units=actual['ordered_units_sha256'],
                files={p.name: sha(p) for p in [*files.values(), *participants]})
    old = OUT / 'inputs.json'
    if old.exists():
        for key in ('protocol', 'exp02_manifest', 'exp07_manifest', 'files', 'ordered_units'):
            require(info[key] == json.loads(old.read_text())[key], f'Changed {key}')
    return info, files, participants


def graph(path, parser):
    """Recover incidence using 03's lexical grammar and validate against 03."""
    parse = parser['parse_lean_spec_graph']
    ident = parser['IDENT_RE']
    blocks = []
    active = None
    for line in parser['strip_lean_comments'](path.read_text(errors='replace')).splitlines():
        match = parser['DECL_START_RE'].match(line)
        if match:
            active = []
            blocks.append((*match.groups(), active))
        elif re.match(r'^(?:namespace|end|section|example|#eval|#check|open|variable|attribute|instance)\b', line):
            active = None
        if active is not None:
            active.append(line)
    defs, sigs = defaultdict(set), []
    for kind, name, lines in blocks:
        text = '\n'.join(lines)
        if kind in ('theorem', 'lemma'):
            sigs.append((name, parser['split_theorem_signature'](text)[0]))
        else:
            defs[name].update(ident.findall(text))
    out = []
    for name, sig in sigs:
        cone = set(ident.findall(sig)) & defs.keys()
        todo = list(cone)
        while todo:
            more = (defs[todo.pop()] & defs.keys()) - cone
            todo.extend(more)
            cone.update(more)
        out.append((name, cone))
    orig = parse(path)
    require([(n, len(c)) for n, c in out] ==
            [(r['theorem'], r['cone_size']) for r in orig['theorems']], path.name)
    require(max(fans(out).values(), default=0) == orig['max_hub_fan_in'], path.name)
    return out


def fans(specs):
    return Counter(d for _, cone in specs for d in cone)


def name_slots(gold, candidate):
    """Lexical requirement table. An unmatched occurrence has no reverse pointer."""
    left = Counter(n for n, _ in candidate)
    degree = fans(gold)
    for i, (name, cone) in enumerate(gold):
        gap = left[name] == 0
        if not gap:
            left[name] -= 1
        group = min(cone, key=lambda d: (-degree[d], d)) if cone else i
        yield dict(bad=int(gap), group=group, cone=cone, cost=2+len(cone), weight=1)


def graphs():
    parser = runpy.run_path(str(prior('03_*/scripts/run_exp03_spec_dependency_dt.py')))
    gold = defaultdict(list)
    for p in sorted((VB / 'lean_src/veribench').rglob('*.lean')):
        gold[p.stem].append(p)
    agents, slots, ledger = {}, [], []
    counts = Counter()
    for p in sorted((VB / 'generated_agents').rglob('*.lean')):
        item, task = p.stem, p.stem.rsplit('__agent', 1)[0]
        require(item not in agents, 'Ambiguous generated filename')
        specs = graph(p, parser)
        refs = gold[task]
        family = refs[0].relative_to(VB / 'lean_src/veribench').parts[0] if len(refs) == 1 else 'unresolved'
        agents[item] = dict(task=task, family=family, weight=1+max(fans(specs).values(), default=0),
                            cost=1+sum(1+len(c) for _, c in specs),
                            large=any(len(c) >= 3 for _, c in specs))
        if len(refs) != 1:
            counts['ambiguous' if refs else 'unmatched'] += 1
            continue
        expected = graph(refs[0], parser)
        counts['paired'] += 1
        counts['empty_gold'] += int(not expected)
        table = list(name_slots(expected, specs))
        slots.extend(dict(x, item=item, task=task, family=family) for x in table)
        ledger.append(dict(item=item, family=family, gold=len(expected), emitted=len(specs),
                           gaps=sum(x['bad'] for x in table), shortfall=max(0, len(expected)-len(specs))))
    counts.update(candidates=len(agents), shortfall=sum(x['shortfall'] for x in ledger))
    return agents, slots, ledger, dict(counts)


def rating(scores):
    require(scores and all(0 <= x <= 5 for x in scores), 'Invalid score')
    return 1 if 2*sum(scores) <= 5*len(scores) else 0 if 2*sum(scores) >= 9*len(scores) else None


def participant_rows(paths, agents):
    scores = defaultdict(list)
    counts = Counter()
    for p in paths:
        seen = set()
        for line in p.read_text().splitlines()[1:]:
            fields = line.split()  # two rows use spaces before the numeric field
            require(len(fields) in (2, 3), 'Unexpected TSV row')
            item = Path(fields[1]).stem
            gold, task = Path(fields[0]).stem, item.rsplit('__agent', 1)[0]
            counts['gold_prefix_mismatch'] += int(gold != task)
            require(item not in seen and re.sub(r'^\d+_', '', task) == re.sub(r'^\d+_', '', gold),
                    f'Duplicate or inconsistent candidate: {item}')
            seen.add(item)
            counts['rows'] += 1
            if len(fields) == 2:
                counts['missing'] += 1
            elif item not in agents:
                counts['unmatched'] += 1
            else:
                counts['space_separator'] += int(len(line.split('\t')) < 3)
                scores[item].append(int(fields[2]))
    return [dict(agents[k], item=k, bad=rating(v), ratings=len(v), votes=v) for k, v in scores.items()], dict(counts)


def frozen(files, agents):
    rows = {}
    for name, p in files.items():
        if name.startswith('human_ratings_'):
            with p.open() as f:
                for r in csv.DictReader(f):
                    k = r['item']
                    scores = list(map(int, r['ratings_sorted_0to5_rater_identity_removed'].split()))
                    require(len(scores) == int(r['n_ratings']) and k not in rows, 'TTJ28 ratings')
                    require(k not in agents or r['task'] == agents[k]['task'], 'Task mismatch')
                    row = dict(agents.get(k, {}))
                    row.update(item=k, family=r['set'], task=r['task'], fold=int(r['cv5_fold']),
                               bad=rating(scores), ratings=len(scores), votes=scores)
                    rows[k] = row
    for judge in JUDGES:
        p, = [v for k, v in files.items() if k.startswith('h4_') and judge in k]
        seen = set()
        for line in p.read_text().splitlines():
            x = json.loads(line)
            k = x['id']
            score = x['parsed']['final_score_0_5']
            require(x['status'] == 'ok' and k not in seen and 0 <= score <= 5, 'Invalid verdict')
            rows[k][judge] = int(score <= 3)
            seen.add(k)
        require(seen == set(rows), 'Incomplete verdict panel')
    folds = defaultdict(set)
    for r in rows.values():
        folds[r['task']].add(r['fold'])
    fallback = any(len(s) != 1 for s in folds.values())
    if fallback:
        for r in rows.values():
            r['fold'] = sorted(folds).index(r['task']) % 5
    require(len(rows) == 175 and sum(r['ratings'] for r in rows.values()) == 445, 'TTJ28 panel')
    return list(rows.values()), 'task_round_robin' if fallback else 'cv5_fold'


def load():
    info, files, participants = verify()
    agents, slots, ledger, info['pairing'] = graphs()
    panel, info['fold'] = frozen(files, agents)
    people, info['participant_parse'] = participant_rows(participants, agents)
    calibration = sorted((VB / 'human_labels/calibration/generated_agents').rglob('*.lean'))
    info['calibration_byte_matches'] = sum(p.read_bytes() == (VB / 'generated_agents' / p.name).read_bytes()
                                           for p in calibration)
    info['matched_files'] = sum('cost' in x for x in panel)
    info['intersecting_panel_ids'] = len({x['item'] for x in people} & {x['item'] for x in panel})
    with (OUT / 'name_counts.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(ledger[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(ledger)
    write('inputs.json', info)
    return {k: sorted(v, key=lambda x: (x['family'], x['task'], x['item']))
            for k, v in [('ttj', panel), ('participants', people), ('names', slots)]}
