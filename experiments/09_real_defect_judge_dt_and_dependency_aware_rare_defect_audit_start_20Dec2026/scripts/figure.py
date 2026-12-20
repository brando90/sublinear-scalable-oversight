"""Render fixed-panel probabilities and costs, using only saved results."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, FuncFormatter
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
blue, teal, orange, ink = '#245799', '#007563', '#b44a1b', '#162b42'
plt.rcParams.update({'text.color': ink, 'axes.labelcolor': ink, 'axes.edgecolor': '#c6ced6',
                     'xtick.color': ink, 'ytick.color': ink, 'axes.axisbelow': True,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'grid.color': '#e0e6e9', 'font.size': 10, 'legend.frameon': False})


def draw():
    studies = json.loads((ROOT/'results/scaling.json').read_text())
    judges = json.loads((ROOT/'results/judges.json').read_text())
    fig, axes = plt.subplots(1, 3, figsize=(14.8, 5.6))
    fig.subplots_adjust(left=.055, bottom=.26, right=.98, top=.75, wspace=.37)
    fig.text(.055, .91, 'What survives a replay with frozen ratings?', weight='bold', fontsize=19)
    fig.text(.055, .845, 'Experiment 09    /    Fixed-panel probabilities and expected reads    /    Local CPU, no new inference', fontsize=11)
    for ax in axes:
        ax.grid(True)
    ax = axes[0]
    ax.set_title('A    Four adjacent files', loc='left', weight='bold', pad=13)
    for i, (k, color, label) in enumerate([('four', blue, 'Ordered'), ('four_shuffled', '#8294a3', 'Shuffled')]):
        values = [studies[x]['one_start'][k] for x in ('ttj', 'participants')]
        bars = ax.bar(np.arange(2)+(i-.5)*.35, values, .33, color=color, label=label)
        ax.bar_label(bars, labels=[f'{p:.1%}' for p in values], padding=3)
    ax.set(xticks=[0, 1], xticklabels=['TTJ28\n41 / 137 low', 'Participants\n20 / 29 low'],
           ylabel='Chance of finding a low file', ylim=(0, 1.13))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.19), ncols=2)
    ax = axes[1]
    ax.set_title('B    Detection at 36 draws', loc='left', weight='bold', pad=13)
    ax.axhline(.95, ls='--', lw=1.4, color='#758491')
    for i, (judge, color, marker) in enumerate([('argon', blue, 'o'), ('opus', teal, 's'), ('astra', orange, '^')]):
        cells = judges[judge]['transfer']['cells']
        ax.scatter(np.arange(5)+(i-1)*.17, [x['detect_30'] for x in cells], s=48,
                   color=color, marker=marker, label=judge.title(), zorder=3)
    ax.text(1.01, .95, '95%', transform=ax.get_yaxis_transform(), fontsize=9, va='center')
    ax.set(xticks=range(5), xticklabels=[f"{i}\n{x['d']}/{x['n']}" for i, x in enumerate(cells)],
           ylim=(-.04, 1.055), xlim=(-.5, 4.5), ylabel='Rejection at 30% low', xlabel='Cutoff test fold and low / eligible files')
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.235), ncols=3, columnspacing=.5, handletextpad=.1)
    ax = axes[2]
    ax.set_title('C    One missing export', loc='left', weight='bold', pad=13)
    data = studies['names']
    for k, color, label in [('single', blue, 'Uniform'), ('group', teal, 'Dependency groups')]:
        ax.loglog(data['sizes'], data['rules'][k]['reads'], lw=2, color=color, marker='o', label=label)
    ax.set(ylabel='Expected reads at 95% detection', xlabel='Copies of 2,582 slots in 356 files',
           xticks=data['sizes'], xticklabels=['1', '2', '4', '8', '16', '32'])
    ax.minorticks_off()
    ax.set_yticks([30000, 100000, 300000, 1000000])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f'{x/1000:g}k'))
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.235), ncols=2, columnspacing=.9)
    fig.text(.055, .035, 'A   One uniform cyclic start.     B   TTJ28, pooled budget, fold-specific cutoff.     C   Counterfactual indexed omission, fixed copies.     Exact conditional calculations, no trial noise.', fontsize=10)
    fig.savefig(ROOT/'figures/audit.png', dpi=145)
    plt.close(fig)


if __name__ == '__main__':
    draw()
