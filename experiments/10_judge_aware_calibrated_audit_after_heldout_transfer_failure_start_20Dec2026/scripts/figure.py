"""Plot frozen, pre-abstention winners, labeling the actual decision."""
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from data import HOME, OUT


def main():
    with (OUT/'cells.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['rule'] == 'selective' and r['panel'] == 'ttj']
    y = np.arange(len(rows))
    navy, blue, brick = '#142F46', '#087D82', '#BE482B'
    plt.rcParams.update({'text.color': navy, 'axes.labelcolor': navy, 'xtick.color': navy,
                         'ytick.color': navy, 'font.size': 11, 'axes.spines.top': False,
                         'axes.spines.right': False, 'axes.spines.left': False,
                         'axes.edgecolor': '#B6C8CE', 'grid.color': '#DFE6E8'})
    fig, (gap, cost) = plt.subplots(1, 2, figsize=(12.4, 6.1), width_ratios=[1.1, 1])
    fig.subplots_adjust(left=.18, right=.975, bottom=.235, top=.745, wspace=.23)
    fig.text(.032, .921, 'The training rule proceeded on the one fold with a reversed signal',
             fontsize=17, weight='bold')
    fig.text(.032, .86, 'Selected judge before abstention   /   Trustworthy Theorem Judges 28   /   137 files across 46 tasks',
             fontsize=11)
    for ax in (gap, cost):
        ax.set_axisbelow(True)
        ax.grid(True)
        ax.set_ylim(4.5, -.5)
        ax.tick_params(length=0, pad=6)
        ax.set_yticks(y)
    gap.set_yticklabels([f"Fold {r['fold']}   {r['judge'].title()}   {r['low']}/{r['high']}" for r in rows])
    gap.axvline(0, lw=1, color=navy)
    for key, shift, color, label in [('train_gap', -.12, blue, 'Train'), ('gap', .12, brick, 'Test')]:
        for i, r in enumerate(rows):
            gap.plot([float(r[key+'_lo']), float(r[key+'_hi'])], [i+shift]*2, lw=2.4, color=color)
        gap.scatter([float(r[key]) for r in rows], y+shift, color=color,
                    edgecolors='white', s=70, label=label, zorder=3)
    gap.legend(frameon=False, loc='lower left', bbox_to_anchor=(0, 1.005), ncol=2, borderaxespad=0)
    gap.set(xlim=(-.23, 1.05), xlabel='Low minus high flag rate')
    cost.set_yticklabels(['Human' if int(r['abstain']) else 'Judge' for r in rows])
    for i, r in enumerate(rows):
        for key, shift, color in [('mixed', -.18, navy), ('clean', .18, blue)]:
            total = int(r[key+'_total'])
            full = int(r[key+'_full'])
            cost.barh(i+shift, total, height=.30, color=color,
                      label=('Mixed' if key == 'mixed' else 'High only') if i == 0 else None)
            cost.plot([full]*2, [i+shift-.15, i+shift+.15], color=brick, lw=2.9,
                      label='Full pass' if i == 0 and key == 'mixed' else None)
            cost.text(1, i+shift, str(total), color='white', va='center', fontsize=9)
    cost.set(xlim=(0,35), xlabel='Whole-file reads, including fallback')
    handles, labels = cost.get_legend_handles_labels()
    order = [labels.index(k) for k in ['Mixed', 'High only', 'Full pass']]
    cost.legend([handles[i] for i in order], [labels[i] for i in order], frameon=False,
                loc='lower left', bbox_to_anchor=(0, 1.005), ncol=3, borderaxespad=0, columnspacing=1)
    fig.text(.032, .083, 'Rows show low / high test files. Lines show pointwise 95% intervals from 2,000 task resamples per split.', fontsize=10)
    fig.text(.032, .04, 'Larger gaps and fewer reads are better. A full human review is charged on abstention. Frozen scores, local Python replay.', fontsize=10)
    fig.savefig(HOME/'figures/transfer.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    main()
