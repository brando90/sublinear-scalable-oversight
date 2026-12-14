#!/usr/bin/env python3
"""Experiment 05: Correlated Multi-Family Spec Judges (Equal-Budget Allocation) +
Rubinfeld Family 5 Sublinear Distribution-Shift Auditing ($0.00 spend, seed = 20261214).
"""

from __future__ import annotations

import csv
import json
import math
import random
from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EXP_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = EXP_DIR / "results"
FIGURES_DIR = EXP_DIR / "figures"

SEED = 20261214
N_TRIALS = 5000
Z_95 = 1.959963984540054

TTJ28_DIR = Path("/Users/brandomiranda/trustworthy-theorem-judges/experiments/28_multi_family_distributional_judge_and_open_weight_lora_on_new_ratings_start_26Nov2026")
CINT10_ASTRA = Path("/Users/brandomiranda/correlation-is-not-trust/experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results/scores_astra_codex.csv")
VB200_PAIRED = Path("/Users/brandomiranda/veribench/experiments/200_vb255_master_contract_entailment_start_09Dec2026/results/paired.csv")


def wilson_ci(k: int, n: int, z: float = Z_95) -> list[float]:
    if n <= 0:
        return [0.0, 1.0]
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return [round(max(0.0, center - half), 6), round(min(1.0, center + half), 6)]


def rate_entry(k: int, n: int) -> dict[str, Any]:
    return {"k": k, "n": n, "rate": round(k / n, 6) if n else 0.0, "wilson_95_ci": wilson_ci(k, n)}


def pearson(xs: list[float], ys: list[float]) -> float:
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    if vx <= 0 or vy <= 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(vx * vy)


def run_part_a_correlated_budget(rng: random.Random) -> dict[str, Any]:
    items: dict[str, dict[str, Any]] = {}
    for fn in ("human_ratings_old_11-26-2026.csv", "human_ratings_new_11-26-2026.csv"):
        with open(TTJ28_DIR / "data_11-26-2026" / fn, newline="") as f:
            for r in csv.DictReader(f):
                ratings = [int(x) for x in r["ratings_sorted_0to5_rater_identity_removed"].split()]
                items[r["item"]] = {
                    "item": r["item"],
                    "set": r["set"],
                    "cv5_fold": int(r["cv5_fold"]),
                    "human_mean": sum(ratings) / len(ratings),
                }
    for jname, jfn in (
        ("gemini-4-argon", "h4_agy_argon_11-26-2026.jsonl"),
        ("claude-opus-5-5", "h4_agy_opus_11-26-2026.jsonl"),
        ("gpt-6-astra", "h4_codex_astra_11-26-2026.jsonl"),
    ):
        with open(TTJ28_DIR / "results" / jfn) as f:
            for line in f:
                rec = json.loads(line)
                if rec["id"] in items:
                    items[rec["id"]][jname] = int(rec["parsed"]["final_score_0_5"])

    item_list = sorted(items.values(), key=lambda x: x["item"])
    judges = ("gemini-4-argon", "claude-opus-5-5", "gpt-6-astra")
    resids = {j: [float(x[j]) - x["human_mean"] for x in item_list] for j in judges}
    pair_rhos = [
        pearson(resids["gemini-4-argon"], resids["claude-opus-5-5"]),
        pearson(resids["gemini-4-argon"], resids["gpt-6-astra"]),
        pearson(resids["claude-opus-5-5"], resids["gpt-6-astra"]),
    ]
    mean_rho = sum(pair_rhos) / len(pair_rhos)
    deff_m3 = 1.0 + 2.0 * mean_rho
    m_eff = 3.0 / deff_m3

    eps = 0.30
    budgets = [15, 30, 60, 90, 150]
    strategies = [
        ("ensemble_3x_majority", 3),
        ("spread_1x_argon", 1),
        ("spread_1x_opus", 1),
        ("spread_1x_astra", 1),
    ]

    strat_results: dict[str, list[dict[str, Any]]] = {}
    for sname, calls_per_spec in strategies:
        def flag_fn(x: dict[str, Any], sn: str = sname) -> int:
            if sn == "ensemble_3x_majority":
                return 1 if sum(1 for j in judges if x[j] <= 3) >= 2 else 0
            if sn == "spread_1x_argon":
                return 1 if x["gemini-4-argon"] <= 3 else 0
            if sn == "spread_1x_opus":
                return 1 if x["claude-opus-5-5"] <= 3 else 0
            return 1 if x["gpt-6-astra"] <= 3 else 0

        folds = []
        for fold in range(5):
            tr_v = [flag_fn(x) for x in item_list if x["cv5_fold"] != fold and x["human_mean"] >= 4.5]
            tr_d = [flag_fn(x) for x in item_list if x["cv5_fold"] != fold and x["human_mean"] <= 2.5]
            te_v = [flag_fn(x) for x in item_list if x["cv5_fold"] == fold and x["human_mean"] >= 4.5]
            te_d = [flag_fn(x) for x in item_list if x["cv5_fold"] == fold and x["human_mean"] <= 2.5]
            if not te_v or not te_d:
                continue
            a0 = sum(tr_v) / len(tr_v)
            s_tr = sum(tr_d) / len(tr_d)
            a1 = (1.0 - eps) * a0 + eps * s_tr
            folds.append({"te_v": te_v, "te_d": te_d, "tau": 0.5 * (a0 + a1)})

        t_per_fold = N_TRIALS // len(folds)
        total_t = t_per_fold * len(folds)
        rows_s: list[dict[str, Any]] = []

        for C in budgets:
            q_specs = C // calls_per_spec
            fr = 0
            fa = 0
            for fd in folds:
                te_v, te_d, tau = fd["te_v"], fd["te_d"], fd["tau"]
                for _ in range(t_per_fold):
                    fv = sum(rng.choice(te_v) for _ in range(q_specs))
                    if (fv / q_specs) > tau:
                        fr += 1
                    fd_cnt = 0
                    for _ in range(q_specs):
                        fd_cnt += rng.choice(te_d) if rng.random() < eps else rng.choice(te_v)
                    if (fd_cnt / q_specs) <= tau:
                        fa += 1
            bal_err = 0.5 * (fr / total_t + fa / total_t)
            rows_s.append(
                {
                    "call_budget": C,
                    "specs_audited_q": q_specs,
                    "n_trials": total_t,
                    "false_reject": rate_entry(fr, total_t),
                    "false_accept": rate_entry(fa, total_t),
                    "balanced_error": round(bal_err, 6),
                }
            )
        strat_results[sname] = rows_s

    return {
        "n_items": len(item_list),
        "eps": eps,
        "mean_cross_family_rho": round(mean_rho, 6),
        "design_effect_M3": round(deff_m3, 6),
        "effective_sample_size_M3": round(m_eff, 6),
        "strategies": strat_results,
    }


def tv_distance(p: dict[Any, float], q: dict[Any, float]) -> float:
    keys = set(p) | set(q)
    return 0.5 * sum(abs(p.get(k, 0.0) - q.get(k, 0.0)) for k in keys)


def empirical_dist(samples: list[Any]) -> dict[Any, float]:
    n = len(samples)
    cnt = Counter(samples)
    return {k: v / n for k, v in cnt.items()}


def run_dist_shift_pair(
    rng: random.Random, name: str, ref_pool: list[Any], shift_pool: list[Any], qs: list[int]
) -> dict[str, Any]:
    p_ref = empirical_dist(ref_pool)
    p_shift = empirical_dist(shift_pool)
    true_tv = tv_distance(p_ref, p_shift)

    by_q: list[dict[str, Any]] = []
    for q in qs:
        # Calibrate L1/TV threshold under null (ref vs ref) to <= 5% false-alarm rate
        null_stats: list[float] = []
        for _ in range(N_TRIALS):
            s = [rng.choice(ref_pool) for _ in range(q)]
            null_stats.append(tv_distance(empirical_dist(s), p_ref))
        null_stats.sort()
        # Strict threshold at 95th percentile so Pr_null[stat > thr] <= 0.05
        thr = null_stats[int(0.95 * (N_TRIALS - 1))]
        null_fa = sum(1 for v in null_stats if v > thr)

        # Evaluate detection power on shifted distribution
        det = 0
        for _ in range(N_TRIALS):
            s = [rng.choice(shift_pool) for _ in range(q)]
            if tv_distance(empirical_dist(s), p_ref) > thr:
                det += 1
        by_q.append(
            {
                "q": q,
                "tv_threshold_alpha05": round(thr, 6),
                "null_false_alarm": rate_entry(null_fa, N_TRIALS),
                "shift_detection_power": rate_entry(det, N_TRIALS),
            }
        )

    return {
        "pair": name,
        "n_ref": len(ref_pool),
        "n_shift": len(shift_pool),
        "true_tv_distance": round(true_tv, 6),
        "by_q": by_q,
    }


def run_part_b_dist_shift(rng: random.Random) -> dict[str, Any]:
    qs = [5, 10, 20, 40, 60, 90]

    # 1. CINT10 Astra valid vs 30%-defective mixture
    with open(CINT10_ASTRA, newline="") as f:
        crows = list(csv.DictReader(f))
    val_scores = [int(r["score_0_5"]) for r in crows if r["kind"] in {"ID1", "ID2", "FMT", "RN_b", "RN_d", "VERB_GOLD"}]
    def_scores = [int(r["score_0_5"]) for r in crows if r["kind"] in {"BUG", "WEAK", "VAC", "OVERC"}]
    # Exact 70/30 mixture pool of size 1000
    mix_scores = [val_scores[i % len(val_scores)] for i in range(700)] + [def_scores[i % len(def_scores)] for i in range(300)]

    # 2. TTJ28 Argon old (n=75) vs new (n=100) cohort score distributions
    item_set: dict[str, str] = {}
    for fn in ("human_ratings_old_11-26-2026.csv", "human_ratings_new_11-26-2026.csv"):
        with open(TTJ28_DIR / "data_11-26-2026" / fn, newline="") as f:
            for r in csv.DictReader(f):
                item_set[r["item"]] = r["set"]
    ttj_old: list[int] = []
    ttj_new: list[int] = []
    with open(TTJ28_DIR / "results" / "h4_agy_argon_11-26-2026.jsonl") as f:
        for line in f:
            rec = json.loads(line)
            st = item_set.get(rec["id"])
            if st == "old":
                ttj_old.append(int(rec["parsed"]["final_score_0_5"]))
            elif st == "new":
                ttj_new.append(int(rec["parsed"]["final_score_0_5"]))

    # 3. VB200 mechanical outcomes: t2_fable51 vs t2_astra
    vb_fable: list[str] = []
    vb_astra: list[str] = []
    with open(VB200_PAIRED, newline="") as f:
        for r in csv.DictReader(f):
            if r["solver"] == "t2_fable51":
                vb_fable.append(r["signed_outcome"])
            elif r["solver"] == "t2_astra":
                vb_astra.append(r["signed_outcome"])

    return {
        "cint10_valid_vs_eps30_mix": run_dist_shift_pair(rng, "CINT10 Astra valid vs 30%-defective mix", val_scores, mix_scores, qs),
        "ttj28_argon_old_vs_new": run_dist_shift_pair(rng, "TTJ28 Argon old (n=75) vs new (n=100)", ttj_old, ttj_new, qs),
        "vb200_fable51_vs_astra": run_dist_shift_pair(rng, "VB200 t2_fable51 vs t2_astra outcomes", vb_fable, vb_astra, qs),
    }


def make_figure(part_a: dict[str, Any], part_b: dict[str, Any], out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.1), dpi=180)

    # Panel A: Equal-budget Strategy 1 (3 correlated judges on C/3 specs) vs Strategy 2 (1 judge on C specs)
    ax = axes[0]
    styles = [
        ("ensemble_3x_majority", f"3 correlated judges x C/3 specs (DEFF={part_a['design_effect_M3']:.2f})", "#d62728", "s", "--"),
        ("spread_1x_argon", "Spread: 1 judge (Gemini 4 Argon) x C specs", "#2ca02c", "o", "-"),
        ("spread_1x_opus", "Spread: 1 judge (Claude Opus 5.5) x C specs", "#1f77b4", "^", "-"),
        ("spread_1x_astra", "Spread: 1 judge (GPT-6 Astra) x C specs", "#ff7f0e", "D", "-."),
    ]
    for key, label, color, marker, ls in styles:
        rows = part_a["strategies"][key]
        xs = [r["call_budget"] for r in rows]
        ys = [r["balanced_error"] for r in rows]
        ax.plot(xs, ys, label=label, color=color, marker=marker, linestyle=ls, linewidth=1.7, markersize=5.0)
    ax.set_title("A. Equal-Budget Judge Allocation (TTJ28 5-Fold CV, rho=0.78)")
    ax.set_xlabel("Total LLM-judge API calls C (n = 5,000 trials/pt)")
    ax.set_ylabel("Balanced audit error 0.5*(FR + FA) (lower is better)")
    ax.set_ylim(0.0, 0.42)
    ax.grid(True)
    ax.legend(fontsize=7.6, loc="upper right")

    # Panel B: Rubinfeld Family 5 sublinear distribution-shift detection power
    ax2 = axes[1]
    for key, color, marker, ls in (
        ("ttj28_argon_old_vs_new", "#2ca02c", "o", "-"),
        ("cint10_valid_vs_eps30_mix", "#1f77b4", "^", "-"),
        ("vb200_fable51_vs_astra", "#ff7f0e", "D", "--"),
    ):
        d = part_b[key]
        qs = [r["q"] for r in d["by_q"]]
        ys = [r["shift_detection_power"]["rate"] for r in d["by_q"]]
        lo = [max(0.0, r["shift_detection_power"]["rate"] - r["shift_detection_power"]["wilson_95_ci"][0]) for r in d["by_q"]]
        hi = [max(0.0, r["shift_detection_power"]["wilson_95_ci"][1] - r["shift_detection_power"]["rate"]) for r in d["by_q"]]
        lbl = f"{d['pair']} (TV={d['true_tv_distance']:.2f})"
        ax2.errorbar(qs, ys, yerr=[lo, hi], label=lbl, color=color, marker=marker, linestyle=ls, linewidth=1.6, markersize=4.5, capsize=2.5)
    ax2.axhline(0.05, color="#555555", linestyle=":", linewidth=1.1, label="Null false-alarm cap (alpha <= 0.05)")
    ax2.set_title("B. Rubinfeld Family 5: Sublinear Distribution-Shift Detection")
    ax2.set_xlabel("Sampled specification verdicts q (n = 5,000 trials/pt)")
    ax2.set_ylabel("Shift detection power (higher is better; 95% Wilson CI)")
    ax2.set_ylim(-0.03, 1.06)
    ax2.grid(True)
    ax2.legend(fontsize=7.5, loc="lower right")

    fig.suptitle(
        f"Experiment 05: Correlated Frontier Spec Judges & Sublinear Distribution-Shift Auditing (seed={SEED})",
        fontsize=11.0,
        fontweight="bold",
    )
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)

    part_a = run_part_a_correlated_budget(rng)
    part_b = run_part_b_dist_shift(rng)
    make_figure(part_a, part_b, FIGURES_DIR / "exp05_correlated_and_dist_shift.png")

    out = {"date": "12-14-2026", "seed": SEED, "n_trials": N_TRIALS, "part_a_correlated_budget": part_a, "part_b_dist_shift": part_b}
    (RESULTS_DIR / "exp05_correlated_and_dist_results.json").write_text(json.dumps(out, indent=2) + "\n")

    print(
        f"PART_A: mean_rho={part_a['mean_cross_family_rho']:.3f}, "
        f"DEFF(M=3)={part_a['design_effect_M3']:.3f}, M_eff={part_a['effective_sample_size_M3']:.3f}"
    )
    for C in (30, 90, 150):
        vals = {k: next(r["balanced_error"] for r in v if r["call_budget"] == C) for k, v in part_a["strategies"].items()}
        print(f"  C={C}: {vals}")
    print("PART_B:")
    for k, d in part_b.items():
        p40 = next(r["shift_detection_power"]["rate"] for r in d["by_q"] if r["q"] == 40)
        p90 = next(r["shift_detection_power"]["rate"] for r in d["by_q"] if r["q"] == 90)
        print(f"  {k}: TV={d['true_tv_distance']:.3f}, power@40={p40:.3f}, power@90={p90:.3f}")


if __name__ == "__main__":
    main()
