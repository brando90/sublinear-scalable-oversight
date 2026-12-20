"""Recompute all numeric results on the frozen populations."""
from scripts.audit import census, search
from scripts.inputs import load, write
from scripts.judges import run_judges
from scripts.controls import controls


def main():
    panels = load()
    summaries = {k: census(v, z) for z, (k, v) in enumerate(panels.items())}
    write('density.json', summaries)
    write('judges.json', run_judges(panels['ttj']))
    write("controls.json", controls(panels))
    curves = {}
    for i, (key, rows) in enumerate(panels.items()):
        print(key, summaries[key]['low'], 'low of', summaries[key]['extreme'], 'extremes')
        if key == 'names':
            curves[key] = search(rows, 10+i, 'names')
        else:
            curves[key] = search(rows, 10+i, 'labels')
            aligned = [r for r in rows if 'cost' in r]
            curves[key+'_graph'] = search(aligned, 20+i, 'files')
    write('scaling.json', curves)
    for k, table in curves.items():
        for label, rule in table['rules'].items():
            print(k, label, rule['q'], rule['queries_fit']['sublinear'])


if __name__ == '__main__':
    main()
