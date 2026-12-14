"""Draw the validation fits without consulting the held-out trials."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

from fleets import HERE, OUT, SIZES


def plot():
    fits = json.loads((OUT / "fits.json").read_text())
    ink, gray = "#132c43", "#425c70"
    green, orange, blue, violet = "#007966", "#bf4a18", "#2168b1", "#7747a2"
    plt.rcParams.update({"text.color": ink, "axes.labelcolor": gray,
                         "xtick.color": gray, "ytick.color": gray, "font.size": 10})
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.9))
    fig.subplots_adjust(left=.058, right=.982, top=.76, bottom=.255, wspace=.27)
    fig.text(.03, .917, "One hidden defect keeps search cost proportional to output size",
             weight="bold", fontsize=19)
    fig.text(.03, .855, "Validation estimates from synthetic fleets of VeriBench statements"
             "    /    95% detection target    /    5% false-alarm ceiling", color=gray, fontsize=12)
    panels = [
        ("One hidden defect", "Random starts per audit", (20, 2e8),
         [("B", "Perfect detection", blue, "o"), ("pointer", "Four-way pointer", orange, "s")]),
        ("30% defective", "Sampled positions per audit", (22, 60),
         [("A", "One judge", green, "o"), ("correlated", "Correlated triplet", violet, "s"),
          ("independent3", "Independent triplet", blue, "^")]),
        ("30% defective • dependency cost", "Expected reads per audit", (60, 1.5e5),
         [("uncached_reads", "Hub read each time", orange, "s"),
          ("cached_reads", "Hub read once", violet, "^"), ("local_reads", "Local only", green, "o")])]
    x = np.geomspace(SIZES[0], SIZES[-1])
    for ax, (title, ylabel, limits, series) in zip(axes, panels):
        ax.set_title(title, weight="bold", fontsize=12, loc="left", pad=12)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(SIZES)
        ax.set_xlim(55, 1.9e6)
        ax.set_ylim(*limits)
        ax.set_xlabel("Output size N (statements)", labelpad=6)
        ax.set_ylabel(ylabel)
        ax.set_axisbelow(True)
        ax.grid(True)
        ax.grid(color="#dae3ea", linewidth=.8)
        ax.spines[["top", "right"]].set_visible(False)
        for edge in ("bottom", "left"):
            ax.spines[edge].set_color("#9caeb9")
        handles = []
        for key, name, color, marker in series:
            f = fits[key]
            exponent = f["beta"] if abs(f["beta"]) >= .0005 else 0.
            ax.plot(x, f["c"]*x**f["beta"], "--", color=color, lw=1.6)
            ax.scatter(SIZES, f["values"], marker=marker, s=38, edgecolor=color,
                       facecolor="white", linewidth=1.6, zorder=4)
            handles.append(Line2D([], [], color=color, linestyle="--", marker=marker,
                                  markerfacecolor="white", label=f"{name}   β = {exponent:.3f}"))
        ax.legend(handles=handles, fontsize=9, loc="upper left", framealpha=.96,
                  edgecolor="none", handlelength=2, borderpad=.4)
    axes[1].set_yticks([24, 27, 30, 35, 40, 50, 60], labels=[24, 27, 30, 35, 40, 50, 60])
    axes[1].minorticks_off()
    axes[2].axvspan(1e4, 1e5, color=orange, alpha=.06)
    hub = fits["uncached_reads"]
    worst = np.exp(np.abs(hub["log_residuals"])).max()
    slopes = hub["local_beta"]
    fig.text(.03, .111, f"Uncached reads    /    Worst global fit error {worst:.2f}×"
             f"    /    Local β = {slopes[-2]:.3f} from 10,000 to 100,000 and {slopes[-1]:.3f} from 100,000 to one million.",
             color=orange, weight="bold", fontsize=11)
    fig.text(.03, .068, "Markers show validation minima or their expected read costs. Dashed lines fit c Nᵝ on log axes. "
             "Each triplet costs three calls. Each pointer start checks four entries.", fontsize=10)
    fig.text(.03, .025, "10,000 trials per condition and size, seed 20261214. The shaded decade is the first with "
             "a local uncached slope above 0.5. Hub growth is assumed. See results for 95% intervals.", color=gray)
    fig.savefig(HERE / "figures/scaling.png", dpi=155, facecolor="white")


if __name__ == "__main__":
    plot()
