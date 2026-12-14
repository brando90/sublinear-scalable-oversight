"""Outcome-blind folds over the observed Anarres training curves."""
from collections import defaultdict
from itertools import product

import numpy as np
from scipy.stats import kendalltau, pearsonr, spearmanr

from inputs08 import audit as prior, release

BUDGETS, CELLS, NAMES = release.BUDGETS, release.CELLS, release.NAMES
read, require, table = release.read, release.require, release.table

SCALES = {"1p7": 1.7, "4b": 4, "8b": 8, "14b": 14}
UNIFORM = "UNIFORM"
METHODS = ("pooled", "additive", "interaction", "difficulty", "cost")
SPLITS = ("LOCO", "LOSO")
SEEDS = (9001, 9002)


def candidates(scale):
    return (*CELLS, UNIFORM) if scale == "14b" else CELLS


def smaller_scales(folder):
    """Use the released per-seed action-token clock, never the optimizer step as budget."""
    def key(r):
        return r["scale"], r["cell"], int(r["seed"]), int(r["step"])

    clock = {key(r): float(r["cumulative_generated_action_tokens"]) for r in
             table(folder / "mechanism/1p7b_4b_training_checkpoint_budgets.csv")}
    baseline, curves = {}, defaultdict(list)
    for r in table(folder / "g1/1p7b_4b_policy_summary.csv"):
        rate = float(r["pass_at_1"])
        require(int(r["n"]) == 1000 and int(r["successes"]) / 1000 == rate, "pass rate drift")
        if r["cell"] == "pi0":
            baseline[r["scale"]] = rate
        else:
            require(NAMES[CELLS.index(r["cell_short"])] == r["cell"], "label mismatch")
            curves[r["scale"], r["cell_short"], int(r["seed"])].append((clock.pop(key(r)), rate))
    require(not clock and len(curves) == 16, "incomplete checkpoint match")
    out = {}
    for budget, scale in product(BUDGETS, ("1p7", "4b")):
        values = defaultdict(list)
        for cell, seed in product(CELLS, SEEDS):
            times, rates = zip(*sorted(curves[scale, cell, seed]))
            require(len(times) == 6 and np.all(np.diff(times) > 0), "bad trajectory")
            if times[0] <= budget <= times[-1]:
                values[cell].append(100 * (np.interp(budget, times, rates) - baseline[scale]))
        if (scale, budget) == ("1p7", 24000000):
            require(sum(map(len, values.values())) == 6, "support changed")
            continue
        for cell in CELLS:
            require(len(values[cell]) == 2, "missing seed")
            out[budget, scale, cell] = float(np.mean(values[cell]))
    return out


def outcomes(folder, audit):
    y = smaller_scales(folder)
    eight = read(folder / "prospective/8b_frozen_forecast_score.json")
    seeds = {(r["generated_action_tokens"], r["cell"], r["seed"]): r["observed_utility_fraction"]
             for r in eight["observed_seed_trajectories"]}
    for r in eight["observed_cell_means"]:
        b, c = r["generated_action_tokens"], r["cell"]
        mean = r["observed_utility_fraction"]
        require(abs(mean - np.mean([seeds[b, c, s] for s in SEEDS])) < 1e-10, "8B seed drift")
        y[b, "8b", c] = 100 * mean
    for r in audit["observed_utility_pp"]:
        for c in candidates("14b"):
            y[r["budget"], "14b", c] = r[c]
    return y


def features(folder):
    """Columns: log scale, log density, coverage, log tokens, admission, starting success."""
    x = {}
    for r in table(folder / "sensitivity/prerl_coordinate_table.csv"):
        s = r["scale"]
        x[s, r["cell"]] = [np.log(SCALES[s]), np.log(float(r["rho"])), float(r["H"]),
                            np.log(float(r["mean_generated_tokens"])), float(r["p_admissible"]),
                            float(r["baseline_success"])]
    u = read(folder / "independent_candidate/uniform_prerl_measurement.json")
    require(u["uses_uniform_rl_or_heldout_outcomes"] is False, "mixture measurement drift")
    x["14b", UNIFORM] = [np.log(14), np.log(u["usable_advantage_mass_per_1m_generated_tokens"]),
                         u["admitted_advantage_neff_fraction"], np.log(u["mean_generated_tokens_per_response"]),
                         u["p_admissible"], u["baseline_success"]]
    return x


def standardize(train, test):
    mean, sd = train.mean(axis=0), train.std(axis=0)
    mask = np.ptp(train, axis=0) > 0
    return tuple(np.divide(a - mean, sd, out=np.zeros_like(a, dtype=float), where=mask)
                 for a in (train, test))


def fit_predict(method, train_x, train_y, test_x):
    """Predict all components needed for one candidate using only one fitted model."""
    cols = [0, 3, 4] if method == "cost" else [0, 1, 2]
    z, v = standardize(train_x[:, cols], test_x[:, cols])
    if method == "interaction":
        a, b = standardize((z[:, 1] * z[:, 2])[:, None], (v[:, 1] * v[:, 2])[:, None])
        z, v = np.column_stack((z, a)), np.column_stack((v, b))
    slopes = np.linalg.solve(z.T @ z + np.eye(z.shape[1]), z.T @ (train_y - train_y.mean()))
    pred = train_y.mean() + v @ slopes
    weights = 1 - test_x[:, 5] if method == "difficulty" else None
    return float(np.average(pred, weights=weights))


def predict(method, split, target, x, y):
    """One budget only. Build a mask before reading labels or fitting standardizers."""
    scale, cell = target
    require(method in METHODS and split in SPLITS, "unregistered fit")
    train = [(s, c) for s, c in y if c != UNIFORM and
             (c != cell if split == "LOCO" else s != scale)]
    parts = CELLS if cell == UNIFORM and method in ("additive", "interaction", "difficulty") else [cell]
    result = fit_predict(method, np.array([x[k] for k in train]), np.array([y[k] for k in train]),
                         np.array([x[scale, c] for c in parts]))
    return result, train


def metrics(guess, truth):
    """Both vectors in release order. First index wins a forecast tie."""
    guess, truth = np.asarray(guess), np.asarray(truth)
    idx = guess.argmax()
    cells = (*CELLS, UNIFORM)
    error = guess - truth
    defined = np.ptp(guess) > 0 and np.ptp(truth) > 0
    return dict(n=len(guess), choice=cells[idx], best=cells[truth.argmax()],
                hit=int(truth[idx] == truth.max()), regret_pp=float(truth.max() - truth[idx]),
                spearman=float(spearmanr(guess, truth).statistic) if defined else None,
                pearson=float(pearsonr(guess, truth).statistic) if defined else None,
                kendall=float(kendalltau(guess, truth).statistic) if defined else None,
                predicted_mean_pp=float(guess.mean()), observed_mean_pp=float(truth.mean()),
                bias_pp=float(error.mean()), mae_pp=float(np.abs(error).mean()))


def summarize(rows, guess, actual):
    """Last scale is always 14B. Any undefined Spearman fails the gate."""
    final = rows[-1]
    rho = [r["spearman"] for r in rows]
    mean_r = float(np.mean(rho)) if None not in rho else None
    regret = float(np.mean([r["regret_pp"] for r in rows]))
    hit = float(np.mean([r["hit"] for r in rows]))
    ok = (guess > 0 and abs(guess - actual) <= 1 and final["hit"] == 1
          and final["regret_pp"] <= 1 and mean_r is not None and final["spearman"] >= .5 - 1e-12
          and mean_r >= .5 - 1e-12 and regret <= 1 and hit >= .5)
    return dict(scales=len(rows), uniform_pp=guess, error_pp=guess - actual,
                spearman_14b=final["spearman"], regret_14b_pp=final["regret_pp"],
                hit_14b=final["hit"], mean_spearman=mean_r, mean_regret_pp=regret,
                hit_rate=hit, split_pass=bool(ok))


def evaluate(x, outcomes_pp):
    predictions, scores, summary = [], [], []
    for budget in BUDGETS:
        y = {(s, c): value for (b, s, c), value in outcomes_pp.items() if b == budget}
        for method, split in product(METHODS, SPLITS):
            key = dict(budget=budget, method=method, split=split)
            scale_rows = []
            for s in SCALES:
                if s == "1p7" and budget == 24000000:
                    continue
                guesses, truth = [], []
                for c in candidates(s):
                    guess, train = predict(method, split, (s, c), x, y)
                    guesses.append(guess)
                    truth.append(y[s, c])
                    predictions.append(dict(**key, scale=s, cell=c, predicted_pp=guess,
                                            observed_pp=y[s, c], train_curves=len(train),
                                            held_out=c if split == "LOCO" else s))
                scale_rows.append(dict(**key, scale=s, **metrics(guesses, truth)))
            scores.extend(scale_rows)
            summary.append(dict(**key, **summarize(scale_rows, guesses[-1], truth[-1])))
    for row in summary:
        same = [r for r in summary if r["method"] == row["method"]]
        row["budget_pass"] = all(r["split_pass"] for r in same if r["budget"] == row["budget"])
        row["all_pass"] = all(r["split_pass"] for r in same)
    return dict(predictions=predictions, metrics=scores, summary=summary)


def replay(model, x):
    """Verify the frozen coefficients against every serialized prediction."""
    inputs = np.array([x["14b", c] for c in candidates("14b")])
    pred = prior.utilities(model, prior.score(model, np.exp(inputs[:, 1]), inputs[:, 2]))
    for row in model["predictions"]:
        i, j = BUDGETS.index(row["generated_action_tokens"]), candidates("14b").index(row["cell"])
        require(abs(pred[i, j] - row["predicted_utility_pp"]) < 1e-6, "frozen replay drift")
    return pred


def diagnose(audit, budget, actual, original, pre14, alt):
    mixture, mean = actual[-1], actual[:-1].mean()
    residual = mean - original[:-1].mean()
    pooling = original[:-1].mean() - original[-1]
    row = dict(budget=budget, observed_pp=mixture, original_pp=original[-1], pre14_pp=pre14[-1],
               pure_mean_pp=mean, nonadditivity_pp=mixture - mean, pure_residual_pp=residual,
               pooling_pp=pooling, miss_pp=mixture - original[-1],
               alternative_pure_mean_pp=alt.mean(), max_pure_change_pp=max(abs(alt - actual[:-1])))
    for label, source, base in (("pure", "pure_average", mean), ("HL", "HL", actual[1])):
        contrast = next(r for r in audit["paired_comparisons"] if r["budget"] == budget
                        and r["contrast"] == "UNIFORM_minus_" + source)
        a, b = contrast["seed_estimates_pp"]
        require(abs(mixture - base - contrast["estimate_pp"]) < 1e-8 and
                abs(mixture - base - (a + b) / 2) < 1e-8, "paired contrast drift")
        lo, hi = contrast["seed_prompt_hierarchical_95_pp"]
        for name, value in zip(("mean", "seed1", "seed2", "lo95", "hi95"), (mixture-base, a, b, lo, hi)):
            row[f"minus_{label}_{name}_pp"] = value
    return row


def run(base):
    folder = base / "results"
    audit = read(folder / "independent_candidate/audit.json")
    x, y = features(folder), outcomes(folder, audit)
    data = evaluate(x, y)
    # Refit after changing all four 14B pure labels to the original audit's values.
    alt = release.observed(base)
    alternate = dict(y)
    for b, vals in zip(BUDGETS, alt):
        alternate.update({(b, "14b", c): v for c, v in zip(CELLS, vals)})
    data["sensitivity"] = evaluate(x, alternate)["summary"]
    f = read(folder / "independent_candidate/uniform_14b_forecast.json")
    require(f["uses_uniform_rl_or_heldout_outcomes"] is False, "unexpected mixture forecast")
    pre = release.load_forecast(base)
    require(len(f["predictions"]) == 15 and len(pre["predictions"]) == 12, "forecast count drift")
    original, pre14 = replay(f, x), replay(pre, x)
    data["diagnosis"] = []
    for i, b in enumerate(BUDGETS):
        actual = np.array([y[b, "14b", c] for c in candidates("14b")])
        key = dict(budget=b, method="frozen_pre14", split="LOSO", scale="14b")
        for c, guess, truth in zip(candidates("14b"), pre14[i], actual):
            data["predictions"].append(dict(**key, cell=c, predicted_pp=guess, observed_pp=truth,
                                            train_curves=pre["uncertainty"]["calibration_units"],
                                            held_out="14b"))
        data["metrics"].append(dict(**key, **metrics(pre14[i], actual)))
        row = diagnose(audit, b, actual, original[i], pre14[i], alt[i])
        # Post hoc breakdown of the registered pooling term, in the frozen scale.
        u = x["14b", UNIFORM]
        factor = 100*b/(b + f["budget_reference_tokens"])
        for j, feature in enumerate(("log_joint_signal_density", "signal_coverage"), start=1):
            difference = np.mean([x["14b", c][j] for c in CELLS]) - u[j]
            row[feature + "_pp"] = (factor * difference * f["coefficients"][j+2]
                                   / f["standardizers"][feature]["sd"])
        require(abs(row["log_joint_signal_density_pp"] + row["signal_coverage_pp"]
                    - row["pooling_pp"]) < 1e-10, "pooling mismatch")
        data["diagnosis"].append(row)
    return data
