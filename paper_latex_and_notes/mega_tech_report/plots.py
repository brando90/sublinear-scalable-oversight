"""Draw the three report figures using the frozen tables from 07 and 08."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

here = Path(__file__).resolve().parent
charts = here / "charts"
charts.mkdir(exist_ok=True)
study = {n: next((here.parents[1] / "experiments").glob(f"0{n}_*")) / "results" for n in (7, 8)}
teal, rust, blue, ink = "#006F68", "#A64423", "#406293", "#172F43"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.spines.bottom": False,
                     "xtick.color": ink, "ytick.color": ink, "text.color": ink,
                     "axes.labelcolor": ink, "pdf.fonttype": 42, "axes.axisbelow": True})


def table(n, name):
    with (study[n] / name).open() as handle:
        return list(csv.DictReader(handle))


def canvas(height):
    fig, ax = plt.subplots(figsize=(6.5, height), layout="constrained")
    ax.grid(True)
    ax.grid(linewidth=.55, color="#D4DFE3")
    ax.tick_params(which="both", length=0)
    return fig, ax


def save(fig, name):
    fig.savefig(charts / f"{name}.pdf", metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def omissions():
    rows = table(7, "real_sizes.csv")
    assert rows[-1]["file"] == "all_gold" and len(rows) == 51
    k = np.array([int(r["K"]) for r in rows])
    rates = np.array([int(r["hits_q10"]) / 10000 for r in rows])
    x = np.geomspace(min(k), max(k), 500)
    fig, ax = canvas(1.68)
    ax.set_xscale("log")
    ax.plot(x, 1 - (1 - 4 / x)**10, color=blue, lw=1.6)
    ax.scatter(k[:-1], rates[:-1], s=17, facecolor="white", edgecolor=teal, zorder=4)
    ax.scatter(k[-1], rates[-1], color=rust, marker="D", s=23, zorder=4)
    ax.set_xticks([6, 20, 50, 100, 500, 1000, 4532], ["6", "20", "50", "100", "500", "1,000", "4,532"])
    ax.set_yticks([0, .5, 1], ["0%", "50%", "100%"])
    ax.set(xlabel="List length (statements, log scale)", ylabel="Detection", ylim=(-.09, 1.11))
    ax.text(96, .85, "Individual files", color=teal, weight="bold")
    ax.text(4500, .26, "Pooled list", ha="right", color=rust, weight="bold")
    save(fig, "omissions")


def reads():
    fits = json.loads((study[7] / "fits.json").read_text())
    sizes = sorted({int(r["N"]) for r in table(7, "budgets.csv")})
    fig, ax = canvas(2.28)
    ax.set(xscale="log", yscale="log", ylabel="Expected reads", xlabel="Output size (statements)",
           xlim=(76, 1450000), ylim=(115, 15000))
    ax.set_xticks(sizes, [f"{n:,}" for n in sizes])
    ax.set_yticks([200, 500, 1000, 2000, 5000, 10000], ["200", "500", "1,000", "2,000", "5,000", "10,000"])
    for key, label, color, style in (("uncached", "Repeated hub", rust, "o-"),
                                      ("cached", "Cached hub", blue, "s--"),
                                      ("local", "Local only", teal, "^:")):
        ax.plot(sizes, fits[key + "_reads"]["values"], style, color=color, lw=2, ms=5, label=label)
    ax.legend(loc="upper left", frameon=False, labelcolor="linecolor")
    save(fig, "reads")


def blend():
    rows = [r for r in table(8, "summary.csv") if int(r["budget"]) == 24000000]
    observed = float(next(r["observed_pp"] for r in table(8, "diagnosis.csv") if int(r["budget"]) == 24000000))
    fig, ax = canvas(1.96)
    methods = ["pooled", "additive", "interaction", "difficulty", "cost"]
    for split, label, color, marker in (("LOCO", "Composition held out", blue, "s"),
                                        ("LOSO", "Scale held out", rust, "o")):
        vals = [float(next(r["uniform_pp"] for r in rows if r["method"] == m and r["split"] == split))
                for m in methods]
        ax.scatter(vals, range(5), color=color, marker=marker, s=29, label=label, zorder=4)
    ax.axvline(0, color=ink, lw=.85)
    ax.axvline(observed, color=teal, lw=1.6)
    ax.text(observed-.13, 3.95, f"Observed +{observed:.2f}", ha="right", color=teal, weight="bold")
    ax.set_yticks(range(5), ["Pooled signal", "Additive", "Interaction", "Difficulty", "Cost and admission"])
    ax.set(xlim=(-3, 5), ylim=(4.45, -.45), xlabel="Change in success rate (percentage points)")
    ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(.94, 1.02), labelcolor="linecolor")
    save(fig, "blend")


if __name__ == "__main__":
    omissions()
    reads()
    blend()
