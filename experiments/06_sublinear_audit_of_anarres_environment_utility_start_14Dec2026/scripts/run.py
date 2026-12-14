"""Reproduce the audit on the pinned read-only Anarres checkout."""
import argparse
import csv
import json
import platform
from itertools import combinations
from math import ceil
from pathlib import Path

import numpy as np
import scipy

from audit import (GRID, SEED, TARGET, TRIALS, check_replay, curve, environments,
                   evaluate, gate, score, select, utilities)
from release import (ANALYSIS, BUDGETS, CELLS, G, HERE, MATH, MEASUREMENT, N, load_forecast,
                     load_groups, local_receipt, observed, read, require, verify)


def vero_conditions(modes, subset, analysis):
    """Reapply the upstream thresholds to one subset as a post-review diagnostic."""
    criteria, ready = analysis["admission_summary"], analysis["readiness_gate"]
    rows = [mode[name] for name in subset for mode in modes.values()]
    mixed = {name: sum(m[name]["mixed_specification_groups"] for m in modes.values())
             for name in subset}
    covered = sum(any(m[name]["strict_successes"] for m in modes.values()) for name in subset)
    rate = sum(r["strict_successes"] for r in rows) / sum(r["strict_trials"] for r in rows)
    support = (covered >= criteria["minimum_repositories_with_nonzero_verified_coverage"]
               and sum(mixed.values()) >= criteria["minimum_mixed_specification_groups"]
               and criteria["minimum_pooled_strict_success"] <= rate <= criteria["maximum_pooled_strict_success"])
    retained = all(sum(m[name]["mixed_specification_groups"] > 0 for name in subset)
                   >= ready["minimum_repositories_with_mixed_groups_in_each_mode"]
                   for m in modes.values())
    remaining = sum(mixed.values()) - max(mixed.values())
    passed = ((support or not ready["requires_admission_summary"]) and retained and
              remaining >= ready["minimum_mixed_specification_groups_after_leaving_out_any_repository"])
    return retained, support, passed


def vero(measurement, analysis):
    keep = ["strict_successes", "strict_trials", "mixed_specification_groups", "specification_groups"]
    modes = {mode: {name: {k: row[k] for k in keep} for name, row in data["repositories"].items()}
             for mode, data in measurement["measurements_by_mode"].items()}
    names = sorted(modes["proof"])
    require(len(names) == 4 and sorted(modes["codeproof"]) == names, "repository mismatch")
    support = measurement["support"]
    totals = {label: sum(r[label] for mode in modes.values() for r in mode.values()) for label in keep}
    for key, field in (("strict_successes", "pooled_strict_successes"),
                       ("strict_trials", "pooled_strict_trials"),
                       ("mixed_specification_groups", "mixed_specification_groups")):
        require(totals[key] == support[field], "Vero aggregate mismatch")
    require(totals["specification_groups"] * analysis["attempts_per_group"] == totals["strict_trials"],
            "Vero group denominator mismatch")
    ready = measurement["readiness"]
    rows = []
    for k in range(1, 5):
        checks = [vero_conditions(modes, s, analysis) for s in combinations(names, k)]
        hits, support_count, ready_count = map(sum, zip(*checks))
        rows.append({"k": k, "retained": hits, "n": len(checks),
                     "posthoc_support": support_count, "posthoc_readiness": ready_count})
    require(rows[-1]["posthoc_support"] == support["passes_support_gate"]
            and rows[-1]["posthoc_readiness"] == ready["passes_readiness_gate"], "Vero gate drift")
    return {"attempts": measurement["attempts"], "decision": measurement["decision"],
            "attempt_outcomes": measurement["attempt_outcomes"], "readiness": ready,
            "stop_reasons": measurement["cost"]["stop_reasons"], "totals": totals,
            "support": support, "modes": modes, "rows": rows}


def transfer_check(base, forecast, report):
    """Keep the released four-scale stress test separate from a post hoc three-scale replay."""
    folder = base / "results/independent_candidate"
    refit = read(folder / "uniform_14b_forecast.json")
    require(refit["uses_uniform_rl_or_heldout_outcomes"] is False and
            refit["uncertainty"]["calibration_units"] == 16, "unexpected uniform freeze")
    coords = read(folder / "audit.json")["prerl_features"]["UNIFORM"]
    rho, h = coords["usable_advantage_mass_per_1m_generated_tokens"], coords["admitted_advantage_neff_fraction"]

    def project(model):
        return utilities(model, score(model, rho, h)).ravel()

    released = [row["forecast_utility_pp"] for row in report["composition_transfer"]]
    require(np.allclose(project(refit), released, atol=1e-6, rtol=0), "mixture forecast drift")
    return {"source": refit["source_law"]["path"], "calibration_units": 16,
            "rho": rho, "H": h, "posthoc_pre14b_forecast_pp": project(forecast).tolist()}


def scenarios(q):
    astra = read(local_receipt(2))["d1_cint10"]["cutoffs"]["flag_le_3"]["gpt-6-astra"]
    bug = astra["defect_categories"]["BUG"]
    gold = read(local_receipt(3))["gold"]
    cone = gold["read_cone_size"]["mean"]
    panel = read(local_receipt(5))["part_a_correlated_budget"]
    deff = round(panel["design_effect_M3"], 2)
    require(deff == 2.55 and (bug["k"], bug["n"]) == (3, 37), "judge scenario drift")
    groups = 4*q
    triplets = ceil(groups * 255 / 300)
    sensitivity = bug["k"] / bug["n"]
    return {"q": q, "groups": groups, "responses": groups*G, "deff": deff,
            "source_rho": panel["mean_cross_family_rho"], "ratings_per_triplet": 3/deff,
            "equivalent_triplets": triplets, "equivalent_calls": 3*triplets,
            "coverage_calls": 3*groups, "cone": cone, "cached_reads": groups*cone,
            "uncached_reads": 3*groups*cone, "bug": bug, "fpr": astra["valid_pooled_fpr_alpha"],
            "singleton_detection": {"ideal": q/N, "astra": q/N*sensitivity, "blind": 0},
            "min_q_for_95pct": {label: next((i for i in range(1, N+1) if i/N*s >= TARGET), None)
                                for label, s in [("ideal", 1), ("astra", sensitivity), ("blind", 0)]}}


def run(root):
    report = verify(root)
    base = root / MATH
    f = load_forecast(base)
    groups, split = load_groups(base)
    scores, replay = check_replay(f, groups, report)
    full = int(scores.argmax())
    obs = observed(base)
    validation_seed, test_seed = np.random.SeedSequence(SEED).spawn(2)
    val = curve(f, groups, full, obs, validation_seed)
    h1, h2 = select(val, "lower"), select(val, "cert_lower")
    test = curve(f, groups, full, obs, test_seed)
    env = environments(scores, replay["tokens"], obs)
    repositories = vero(read(root / MEASUREMENT), read(root / ANALYSIS))
    baselines = {name: evaluate(choices, full, obs) for name, choices in
                 [("fixed_HL", np.array([CELLS.index("HL")])), ("random", np.arange(4)),
                  ("full", np.array([full]))]}
    baselines["hindsight"] = {"per_budget": [CELLS[i] for i in obs.argmax(axis=1)], "mean_pp": 0}
    require(abs(baselines["full"]["mean_pp"] - report["prediction"]["mean_allocation_regret_pp"])
            < 1e-6, "full regret drift")
    gates = {"H1": gate(h1, test, "lower"), "H2": gate(h2, test, "cert_lower"),
             "H3": baselines["full"]["mean_pp"] < min(baselines[s]["mean_pp"]
                                                       for s in ("fixed_HL", "random")),
             "H4_environments": any(r["successes"]/r["n"] >= TARGET for r in env["rows"][:-1]),
             "H4_vero": any(r["retained"]/r["n"] >= TARGET for r in repositories["rows"][:-1])}
    result = {"seed": SEED, "panels_per_stream": TRIALS, "grid": GRID, "budget_tokens": BUDGETS,
              "posthoc_split_checks": split, "mixture_check": transfer_check(base, f, report),
              "cells": CELLS, "replay": replay, "observed_pp": obs.tolist(), "gates": gates,
              "baselines": baselines, "environments": env, "vero": repositories,
              "wrong_certificates": 0, "sensitivity": [scenarios(q) for q in sorted({h1, h2}-{None})],
              "release": {k: report[k] for k in ("composition_transfer", "measurement_cost",
                                                 "prediction", "budget_decisions")}}
    return result, {"validation": val, "test": test}, groups


def save(out, result, streams, groups):
    out.mkdir(exist_ok=True, parents=True)
    (out / "audit.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with (out / "curves.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["split", *streams["test"][0]], lineterminator="\n")
        writer.writeheader()
        for split, rows in streams.items():
            for row in rows:
                writer.writerow(dict(split=split, **row))
    with (out / "groups.csv").open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["cell", "sorted_index", "mass_times_seven", "generated_action_tokens"])
        for cell, panel in zip(CELLS, groups):
            writer.writerows((cell, i, *row) for i, row in enumerate(panel))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "anarres-readonly")
    parser.add_argument("--output", type=Path, default=HERE / "results")
    args = parser.parse_args()
    require(not args.output.resolve().is_relative_to(args.root.resolve()), "read-only release")
    data, curves, inputs = run(args.root.resolve())
    save(args.output, data, curves, inputs)
    print("Python", platform.python_version(), platform.machine(), "NumPy", np.__version__,
          "SciPy", scipy.__version__)
    print(json.dumps(data["gates"], indent=2))
