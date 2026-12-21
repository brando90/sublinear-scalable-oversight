"""Experiment 10. Fit from training tasks before any test scoring."""
from data import JUDGES, OUT, get_data, require, write_csv, write_json
from calibrate import fit_all, weights
from evaluate import evaluate, summary
from uncertainty import macro_intervals
from diagnostics import screen, correlations, agreement


def run():
    panels, info = get_data()
    write_json(OUT/'inputs.json', info)
    training = {f: [r for r in panels['ttj'] if r['fold'] != f] for f in range(5)}
    frozen = {f: fit_all(train) for f, train in training.items()}
    write_json(OUT/'plans.json', frozen)
    cells, controls, screens, pairs, scores = [], [], [], [], []
    for f, plans in frozen.items():
        train = training[f]
        wt = weights(train)
        for panel, rows in panels.items():
            test = [r for r in rows if r['fold'] == f]
            for key in ('item', 'task'):
                require({r[key] for r in train}.isdisjoint(r[key] for r in test), 'Overlap '+key)
            we = weights(test)
            pairs.extend(correlations(test, panel, f))
            for rule, plan in plans.items():
                c, refs = evaluate(panel, f, rule, plan, train, test, wt, we)
                cells.append(c)
                controls.extend(refs)
                if rule not in ('winner', 'selective'):
                    screens.append(screen(c, test))
                    if plan['judge'] in JUDGES:
                        scores.append(agreement(c, test))
    for r in controls:
        win, = [x for x in controls if x['panel'] == r['panel'] and x['fold'] == r['fold']
                and x['condition'] == r['condition'] and x['rule'] == 'winner']
        r['winner_census'] = win['census']
    summaries = [summary([c for c in cells if c['panel'] == p and c['rule'] == rule])
                 for p in panels for rule in frozen[0]]
    macro = macro_intervals(panels['ttj'], frozen, summaries)
    for name, output in [('macro_intervals', macro), ('cells', cells), ('equal_cost', controls), ('assumptions', screens),
                         ('residuals', pairs), ('agreement', scores), ('summary', summaries)]:
        # Some fields only apply to the three-judge panel.
        keys = dict.fromkeys(k for r in output for k in r)
        write_csv(OUT/(name+'.csv'), [dict(keys, **r) for r in output])
        print(name, len(output))
    selected = [r for r in cells if r['panel'] == 'ttj' and r['rule'] == 'selective']
    truth = {(bad, stop): [r['fold'] for r in selected if (r['gap'] <= 0) == bad
                           and r['abstain'] == stop] for bad in (True, False) for stop in (1, 0)}
    caught, missed, deferred, kept = truth.values()
    verdict = ('NOT_SUPPORTED' if missed or (deferred and not kept) else
               'NOT_ESTABLISHED' if not caught or not kept else 'SUPPORTED')
    targeting = dict(caught=caught, missed=missed, deferred_positive=deferred,
                     decided_positive=kept, verdict=verdict)
    write_json(OUT/'targeting.json', targeting)
    print('Selective targeting', targeting)


if __name__ == '__main__':
    run()
