"""Rebuild report figures from the published CSV files."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parents[1]
INK, BLUE, TEAL, RUST, GREY = "#142E49", "#365AA0", "#00766D", "#B34414", "#6B7483"
plt.rcParams.update({"font.size": 10.5, "axes.titleweight": "bold", "text.color": INK,
                     "axes.labelcolor": INK, "axes.edgecolor": "#B5C3D0", "axes.axisbelow": True,
                     "axes.spines.top": False, "axes.spines.right": False, "grid.color": "#DFE7ED",
                     "xtick.color": INK, "ytick.color": INK, "legend.frameon": False})


def rows(name, **filters):
    with (HERE / "results" / (name + ".csv")).open() as f:
        return [r for r in csv.DictReader(f) if all(r[k] == v for k, v in filters.items())]


def values(records, key):
    return np.array([float(r[key]) for r in records])


def layout(title, subtitle, widths=(1, 1)):
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": widths})
    fig.subplots_adjust(left=.066, right=.974, top=.74, bottom=.24, wspace=.27)
    fig.text(.04, .906, title, fontsize=20, weight="bold")
    fig.text(.041, .843, subtitle, fontsize=11)
    for ax in axes:
        ax.grid(True)
    return fig, axes


def save(fig, name, line1, line2):
    fig.text(.04, .095, line1, size=10)
    fig.text(.04, .048, line2, size=10)
    fig.savefig(HERE / "figures" / (name + ".png"), dpi=150)
    plt.close(fig)


def blend():
    fig, (left, right) = layout("The uniform blend gained more than any model predicted",
        "Anarres math  /  Qwen3 Base 14B  /  one composition, two training seeds, 1,000 evaluation prompts  /  frozen CPU replay")
    diag = rows("diagnosis")
    x = values(diag, "budget")/1e6
    for ax in (left, right):
        ax.axhline(0, color=GREY, lw=1)
        ax.set_xticks(x)
        ax.set_xlabel("Millions of generated training tokens")
    left.set_title("Improvement in single-attempt pass rate", loc="left", pad=12)
    left.set_ylabel("Percentage points")
    left.plot(x, values(diag, "observed_pp"), "o-", color=TEAL, lw=2.7, label="Observed blend")
    left.plot(x, values(diag, "pure_mean_pp"), "s--", color=BLUE, lw=2, label="Observed pure mean")
    left.plot(x, values(diag, "original_pp"), "D-", color=RUST, lw=2, label="Frozen blend forecast")
    left.set(xlim=(6, 26), ylim=(-3.1, 5.8))
    left.legend(loc="upper left", fontsize=9.5)
    for t, y in zip(x, values(diag, "observed_pp")):
        left.text(t, y+.3, f"+{y:.2f}", ha="center", color=TEAL, weight="bold")
    right.set_title("Contributions to the forecast miss", loc="left", pad=12)
    right.set_ylabel("Percentage points")
    for offset, field, color, label in [(-1, "pooling_pp", RUST, "Pooling features"),
                                        (0, "pure_residual_pp", BLUE, "Pure forecast error"),
                                        (1, "nonadditivity_pp", TEAL, "Blend above pure mean")]:
        y = values(diag, field)
        bars = right.bar(x+offset*1.9, y, 1.72, label=label, color=color)
        right.bar_label(bars, fmt="%.2f", padding=3, size=9)
    right.set_ylim(-.62, 5.35)
    right.legend(loc="upper left", fontsize=9.5)
    save(fig, "blend", "Higher improvement is better. The three signed contributions sum to observed blend minus the four-scale frozen forecast.",
         "One shared trajectory per seed across budgets. The decomposition is descriptive. Training uncertainty for the forecast errors is unavailable.")


def probes():
    fig, (left, right) = layout("Only near-census samples cleared the certification target",
        "Anarres math  /  Qwen3 Base 14B  /  four environments  /  5,000 test permutations per design  /  common forecast at all three budgets",
        widths=(1.24, 1))
    left.set_title("Certified by this many prompts per cell", loc="left", pad=12)
    left.axhline(.95, color=GREY, ls="--", lw=1)
    for rule, name, marker, color in [("rectangle", "Original bounds", "o", GREY),
                                       ("coupled", "Coupled bounds", "s", BLUE),
                                       ("sequence", "Anytime 95% bounds", "^", TEAL)]:
        records = [r for r in rows("certification", split="test", design="independent", rule=rule)
                   if int(r["q"]) >= 224]
        x = values(records, "q")
        y = values(records, "correct") / values(records, "n")
        err = [y-values(records, "correct_lo95"), values(records, "correct_hi95")-y]
        left.errorbar(x, y, yerr=err, fmt=marker+"-", lw=2, color=color, capsize=2, label=name)
    left.set(xlim=(223, 257), ylim=(-.04, 1.07), xticks=[224, 232, 240, 244, 248, 254],
             xlabel="Prompts per cell, independent sampling")
    left.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    left.legend(loc="center left", fontsize=9.5)
    left.text(224.1, .89, "95% target", color=GREY, fontsize=9.5)
    right.set_title("At 128 prompts, approximate rule only", loc="left", pad=12)
    records = rows("certification", split="test", rule="delta")
    y = np.arange(3)[::-1]
    x = values(records, "correct") / values(records, "n")
    err = [x-values(records, "correct_lo95"), values(records, "correct_hi95")-x]
    right.errorbar(x, y, xerr=err, fmt="o", lw=2, ms=7, color=RUST, capsize=4)
    right.set(xlim=(.989, 1.0003), ylim=(-.6, 2.65), yticks=y,
              yticklabels=["Independent", "Matched", "Quartiles"], xlabel="Correct declarations per panel")
    right.xaxis.set_major_formatter(PercentFormatter(1, decimals=1))
    for yi, xi, row in zip(y, x, records):
        right.text(xi, yi+.22, f"{int(row['correct']):,} / 5,000", ha="center", color=RUST, weight="bold")
    save(fig, "certification", "Higher correct declaration rates are better. Bars give 95% exact intervals over draws on fixed records. The two panels use different scales.",
         "All guaranteed rules abstained at 128. The fixed-look approximation has no finite-sample guarantee. CPU replay tested the forecast winner only.")


if __name__ == "__main__":
    blend()
    probes()
