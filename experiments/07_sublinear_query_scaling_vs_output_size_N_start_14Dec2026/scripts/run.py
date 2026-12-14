"""Experiment 07. Run from the repository root with Python 3."""
import csv
import platform
from importlib.metadata import version
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import scipy

from fleets import SEED, OUT, SIZES, fleet, load_inputs, save
from scaling import (BOOT, RULES, T, Z95, evaluate, fit, noisy_single,
                     pointer_bad, real_sizes, select)


def write_table(name, rows):
    keys = list(dict.fromkeys(key for row in rows for key in row))
    with (OUT / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def analysis(cones):
    records, costs, masks = [], [], {}
    estimates = {rule: [] for rule in RULES}
    for n in SIZES:
        masks[n], info = fleet(n, cones)
        # Materialize and check the exact support on this fleet before using
        # the symmetry-reduced geometric sampler for an arbitrary hidden slot.
        hidden = info["hidden_slot"]
        for width in (1, 4):
            exposed = np.flatnonzero(pointer_bad(n, hidden, width))
            if set(exposed) != {(hidden-j) % n for j in range(width)}:
                raise ValueError("Wrong set of detectable starts")
            info[f"exposed_width_{width}"] = exposed.tolist()
        costs.append(info)
        for rule in RULES:
            model_q, selected, boot = select(rule, n)
            estimates[rule].append(np.r_[selected[0]["q"] or np.nan, boot])
            for row in selected:
                records.append(dict(rule=rule, N=n, model_q95=model_q, **row))

    # Row 0 holds the point estimate, rows 1: the resampled minima.
    data = {rule: np.column_stack(cols) for rule, cols in estimates.items()}
    local = np.array([1 + info["mean_cone"] for info in costs])
    hub = np.array([info["hub"] for info in costs])
    data.update(local_reads=data["A"]*local, uncached_reads=data["A"]*(local+hub),
                cached_reads=data["A"]*local+hub, pointer_checks=data["pointer"]*4,
                correlated_calls=data["correlated"]*3, independent3_calls=data["independent3"]*3)
    fits = {rule: fit(v[0], v[1:]) for rule, v in data.items()}
    lo, hi = fits["B"]["ci"]
    fits["B"]["linear_control"] = "SUPPORTED" if .90 <= lo and hi <= 1.10 else "NOT_SUPPORTED"

    # No feedback from the test split into budgets or fits.
    for row in records:
        if row["q"] is not None:
            row.update(evaluate(row["rule"], masks[row["N"]], row["q"]))
    return costs, records, fits


def file_average(rows):
    """Equal-file averages with trial sampling uncertainty, conditional on the files."""
    p = np.array([row["hits_q10"]/T for row in rows])
    se = np.sqrt(np.sum(p*(1-p)/(T-1)))/len(p)
    return dict(files=len(rows), trials=len(rows)*T, detections=sum(r["hits_q10"] for r in rows),
                model=float(np.mean([r["model_q10"] for r in rows])),
                estimate=float(p.mean()), normal_ci=[p.mean()-Z95*se, p.mean()+Z95*se])


def main():
    print("Started", datetime.now(ZoneInfo("America/Los_Angeles")).isoformat())
    prov, cones, files = load_inputs()
    print("Verified", len(cones), "statements and", len(files), "files for pointer checks")
    costs, records, fits = analysis(cones)
    prov.update(seed=SEED, trials_per_condition_split=T, bootstrap_draws=BOOT,
                python=platform.python_version(), machine=platform.machine(),
                numpy=np.__version__, scipy=scipy.__version__,
                matplotlib=version("matplotlib"), pytest=version("pytest"), paid_api_usd=0)
    save("input_provenance.json", prov)
    save("fleets.json", costs)
    save("fits.json", fits)
    save("noisy_single.json", [noisy_single(n) for n in SIZES])
    write_table("budgets.csv", records)
    sizes = real_sizes(files)
    write_table("real_sizes.csv", sizes)
    save("file_averages.json", {"all_files": file_average(sizes[:-1]),
                               "K_6_50": file_average([r for r in sizes[:-1] if 6 <= r["K"] <= 50])})
    for name, row in fits.items():
        print(name, row["gate"], row.get("beta"), row.get("ci"), row.get("values"))
    print("Finished", datetime.now(ZoneInfo("America/Los_Angeles")).isoformat())


if __name__ == "__main__":
    main()
