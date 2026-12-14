"""Plot empirical decisions and the distinct completion-certificate gate."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

from release import HERE, read, table


def plot():
    data = read(HERE / "results/audit.json")
    rows = [r for r in table(HERE / "results/curves.csv") if r["split"] == "test"]
    x = np.array([int(r["q"]) for r in rows])
    green, orange, blue, ink = "#00796E", "#B34412", "#30569A", "#142B40"
    plt.rcParams.update({"font.size": 10, "text.color": ink, "axes.labelcolor": ink,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.edgecolor": "#BCCBD4", "grid.color": "#DFE7EB",
                         "axes.axisbelow": True, "xtick.color": ink, "ytick.color": ink})
    fig, axes = plt.subplots(1, 3, figsize=(14.4, 5.0))
    fig.subplots_adjust(left=.058, right=.982, top=.735, bottom=.25, wspace=.29)
    fig.text(.028, .91, "A stable choice takes fewer probes than a certificate",
             fontsize=20, weight="bold")
    fig.text(.029, .84, "Qwen3 Base 14B   /   Four Anarres math environments   /   "
             "10,000 test panels per sample size   /   8, 16 and 24 million training tokens", fontsize=11)
    for ax in axes:
        ax.grid(True)
    for ax, key, ci, color, title in [(axes[0], "successes", "ci95", green, "Regret ≤1 point at all budgets"),
                                      (axes[2], "certified", "cert_ci95", orange, "Winner certified for all completions")]:
        y = np.array([int(r[key])/int(r["n"]) for r in rows])
        lo, hi = np.array([json.loads(r[ci]) for r in rows]).T
        ax.errorbar(x, y, yerr=np.maximum(0, [y-lo, hi-y]), color=color, lw=2, fmt="o-",
                    markersize=4.5, capsize=2.5)
        ax.axhline(.95, color=ink, ls="--", lw=1)
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
        ax.set_title(title, loc="left", fontsize=11.5, weight="bold", pad=12)
        ax.set_xlabel("Prompt groups per environment")
    for ax in axes[:2]:
        ticks = [1, 4, 16, 48, 128, 256]
        ax.set_xscale("log", base=2)
        ax.set_xticks(ticks, labels=ticks)
    axes[0].set_ylim(.5, 1.04)
    axes[0].annotate("48 groups\n98.40%", (48, .984), (15, .72), color=green, weight="bold",
                     arrowprops=dict(arrowstyle="->", color=green))
    axes[0].text(1, .958, "95% target", fontsize=9)
    ax = axes[1]
    ax.set_title("Mean regret in percentage points", loc="left", fontsize=11.5, weight="bold", pad=12)
    ax.plot(x, [float(r["mean_pp"]) for r in rows], "o-", lw=2, color=blue, markersize=4)
    for key, label in [("random", "Random"), ("full", "Full probe and fixed HL")]:
        baseline = data["baselines"][key]["mean_pp"]
        ax.axhline(baseline, color=ink, ls="--", lw=1)
        ax.text(1, baseline+.07, f"{label}  {baseline:.3f}", fontsize=9)
    ax.set_ylim(0, 3.08)
    ax.set_xlabel("Prompt groups per environment")
    ax = axes[2]
    ax.set_xlim(247.5, 256.5)
    ax.set_ylim(-.05, 1.08)
    ax.set_xticks([248, 252, 254, 255, 256])
    ax.text(248, .87, "95% target", fontsize=9)
    ax.annotate("254 groups\n100% of draws", (254, 1), (248.2, .53), color=orange, weight="bold",
                arrowprops=dict(arrowstyle="->", color=orange))
    ax.text(248, .07, "0 through 252", fontsize=9)
    fig.text(.029, .092, "Regret = best observed improvement minus chosen improvement. "
             "Lower is better. Higher success and certification rates are better.", fontsize=10)
    fig.text(.029, .042, "Bars show 95% exact binomial intervals over random panels on one frozen release. "
             "The certificate concerns forecast ranking only. Right panel zooms in near the census.", fontsize=10)
    fig.savefig(HERE / "figures/allocation_audit.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    plot()
