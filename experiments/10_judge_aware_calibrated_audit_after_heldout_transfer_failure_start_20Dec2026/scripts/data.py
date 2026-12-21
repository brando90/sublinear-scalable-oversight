"""Immutable inputs. Reuse 09's parser, never its load() writer or its derived flags."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import platform
import runpy
import sys

import matplotlib
import numpy as np
import scipy

HOME = Path(__file__).resolve().parents[1]
OUT = HOME / 'results'
PREV, = HOME.parent.glob('09_*/results/inputs.json')
MANIFEST, = HOME.parent.glob('02_*/results/input_provenance.json')
JUDGES = ('argon', 'opus', 'astra')
SEED = 20261220


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def require(test, context):
    if not test:
        raise ValueError(context)


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + '\n')


def get_data():
    require(digest(PREV) == 'a2771aaf72d9fa8c8cdbbb92a47301395bb10bd6878eb4b504ded115ecb54441',
            '09 receipt changed')
    prior = json.loads(PREV.read_text())
    require(digest(MANIFEST) == prior['exp02_manifest'], '02 manifest changed')
    paths = [Path(x['path']) for x in json.loads(MANIFEST.read_text())['read_only_files']]
    parser = PREV.parents[1] / 'scripts/inputs.py'
    inputs = runpy.run_path(str(parser))
    vb = inputs['VB']
    tsv = sorted((vb / 'human_labels').glob('participant*.tsv'))
    hashes = {p.name: digest(p) for p in paths + tsv}
    require(len(paths) == 9 and len(tsv) == 5 and hashes == prior['files'], 'Input drift')
    panel = {}
    for p in paths:
        if p.name.startswith('human_ratings_'):
            with p.open() as f:
                for r in csv.DictReader(f):
                    votes = list(map(int, r['ratings_sorted_0to5_rater_identity_removed'].split()))
                    key = r['item']
                    require(key not in panel and len(votes) == int(r['n_ratings']), key)
                    panel[key] = dict(task=r['task'], item=key, source=r['set'],
                                      fold=int(r['cv5_fold']), votes=votes, bad=inputs['rating'](votes))
    for j in JUDGES:
        p, = [p for p in paths if p.name.startswith('h4_') and j in p.name]
        seen = set()
        for line in p.read_text().splitlines():
            r = json.loads(line)
            key, y = r['id'], r['parsed']['final_score_0_5']
            require(r['status'] == 'ok' and key not in seen and y in range(6), key)
            panel[key][j] = int(y)
            seen.add(key)
        require(seen == panel.keys(), 'Incomplete ' + j)
    agents = {}
    for p in (vb / 'generated_agents').rglob('*.lean'):
        require(p.stem not in agents, 'Ambiguous candidate')
        agents[p.stem] = dict(task=p.stem.rsplit('__agent', 1)[0])
    people, counts = inputs['participant_rows'](tsv, agents)
    require(counts == prior['participant_parse'] and len(people) == prior['intersecting_panel_ids'],
            'Participant join changed')
    for x in people:
        r = panel[x['item']]
        require(x['task'] == r['task'], 'Cross-panel task mismatch')
        x.update(fold=r['fold'], source=r['source'], **{j: r[j] for j in JUDGES})
    require(len({(r['task'], r['fold']) for r in panel.values()}) ==
            len({r['task'] for r in panel.values()}) == 50, 'Overlapping tasks')
    info = dict(seed=SEED, paid_api_usd=0, cpu=platform.machine(), python=sys.version.split()[0],
                scipy=scipy.__version__, numpy=np.__version__, matplotlib=matplotlib.__version__,
                protocol=digest(HOME / 'PROTOCOL.md'), receipt09=digest(PREV),
                manifest02=digest(MANIFEST), parser09=digest(parser), files=hashes,
                participant_parse=counts)
    panels = {}
    for name, rows in [('ttj', list(panel.values())), ('participants', people)]:
        for r in rows:
            r['mean'] = sum(r['votes']) / len(r['votes'])
        use = sorted([r for r in rows if r['bad'] is not None], key=lambda r: r['item'])
        panels[name] = use
        info[name] = dict(files=len(rows), ratings=sum(len(r['votes']) for r in rows),
                          eligible=len(use), tasks=len({r['task'] for r in use}),
                          low=sum(r['bad'] for r in use))
    require(info['ttj'] == dict(files=175, ratings=445, eligible=137, tasks=46, low=41),
            'Panel changed')
    return panels, info
