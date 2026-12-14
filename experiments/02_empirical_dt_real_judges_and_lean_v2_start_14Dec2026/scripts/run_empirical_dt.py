#!/usr/bin/env python3
"""Empirical Differential Testing (DT) of Experiment 01 Lean 4 assumptions (A2, A4, A5, A6)
against three frozen public local datasets (read-only, $0.00 spend):
  - D1 (CINT10): correlation-is-not-trust Exp 10 (603 Astra + 585 Opus Lean-verified probes)
  - D2 (TTJ28): trustworthy-theorem-judges Exp 28 (175 agent Lean files, 445 human ratings,
                3 frontier judge families + 1,950 repeat rows)
  - D3 (VB200): veribench Exp 200 (1,020 real agent outputs across 255 tasks x 4 solvers)

Outputs:
  - results/input_provenance.json
  - results/empirical_dt_results.json
  - figures/empirical_dt_and_lean_v2.png
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import random
from collections import defaultdict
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

# Frozen read-only source paths
CINT10_DIR = Path("/Users/brandomiranda/correlation-is-not-trust/experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results")
TTJ28_DIR = Path("/Users/brandomiranda/trustworthy-theorem-judges/experiments/28_multi_family_distributional_judge_and_open_weight_lora_on_new_ratings_start_26Nov2026")
VB200_PAIRED = Path("/Users/brandomiranda/veribench/experiments/200_vb255_master_contract_entailment_start_09Dec2026/results/paired.csv")

VALID_KINDS_CINT10 = ["ID1", "ID2", "FMT", "RN_b", "RN_d", "VERB_GOLD"]
DEFECT_KINDS_CINT10 = ["BUG", "WEAK", "VAC", "OVERC"]


def wilson_ci(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def rate_entry(k: int, n: int) -> dict[str, Any]:
    lo, hi = wilson_ci(k, n)
    return {
        "k": k,
        "n": n,
        "rate": round(k / n, 6) if n > 0 else None,
        "wilson_95_ci": [round(lo, 6), round(hi, 6)],
    }


def pearson_corr(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    if vx <= 0.0 or vy <= 0.0:
        return None
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return round(cov / math.sqrt(vx * vy), 6)


def file_provenance(path: Path) -> dict[str, Any]:
    data = path.read_bytes()
    return {
        "path": str(path),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "lines": data.count(b"\n"),
    }


def analyze_cint10() -> dict[str, Any]:
    """D1: Real frontier LLM judges on Lean-compiler-verified defect & valid probes."""
    judges_files = {
        "gpt-6-astra": CINT10_DIR / "scores_astra_codex.csv",
        "claude-opus-5-5": CINT10_DIR / "scores_opus55_claude.csv",
    }
    raw_by_judge: dict[str, list[dict[str, str]]] = {}
    for jname, fpath in judges_files.items():
        with open(fpath, newline="") as f:
            raw_by_judge[jname] = list(csv.DictReader(f))

    out: dict[str, Any] = {"cutoffs": {}, "cross_family_correlation": {}}

    for cutoff in (3, 4):
        ckey = f"flag_le_{cutoff}"
        j_res: dict[str, Any] = {}
        for jname, rows in raw_by_judge.items():
            # Per defect category sensitivity
            defect_cats: dict[str, Any] = {}
            def_k_total = 0
            def_n_total = 0
            for cat in DEFECT_KINDS_CINT10:
                sub = [r for r in rows if r["kind"] == cat]
                k = sum(1 for r in sub if int(r["score_0_5"]) <= cutoff)
                defect_cats[cat] = rate_entry(k, len(sub))
                def_k_total += k
                def_n_total += len(sub)

            # Per valid category false-positive rate
            valid_cats: dict[str, Any] = {}
            val_k_total = 0
            val_n_total = 0
            for cat in VALID_KINDS_CINT10:
                sub = [r for r in rows if r["kind"] == cat]
                k = sum(1 for r in sub if int(r["score_0_5"]) <= cutoff)
                valid_cats[cat] = rate_entry(k, len(sub))
                val_k_total += k
                val_n_total += len(sub)

            s_rates = [defect_cats[c]["rate"] for c in DEFECT_KINDS_CINT10 if defect_cats[c]["n"] > 0]
            min_s = min(s_rates)
            max_s = max(s_rates)
            alpha_hat = val_k_total / val_n_total if val_n_total > 0 else 0.0
            s_pooled = def_k_total / def_n_total if def_n_total > 0 else 0.0
            one_strike_fr_q91 = 1.0 - ((1.0 - alpha_hat) ** 91)

            a4_falsified = any(
                defect_cats[c]["n"] >= 10 and defect_cats[c]["rate"] < 0.20 for c in DEFECT_KINDS_CINT10
            ) or ((max_s - min_s) >= 0.30)
            a5_falsified = alpha_hat > 0.01

            j_res[jname] = {
                "total_rows": len(rows),
                "defect_categories": defect_cats,
                "defect_pooled_sensitivity": rate_entry(def_k_total, def_n_total),
                "min_defect_sensitivity": round(min_s, 6),
                "max_defect_sensitivity": round(max_s, 6),
                "category_sensitivity_spread": round(max_s - min_s, 6),
                "valid_categories": valid_cats,
                "valid_pooled_fpr_alpha": rate_entry(val_k_total, val_n_total),
                "signal_gap_s_minus_alpha": round(s_pooled - alpha_hat, 6),
                "implied_one_strike_false_reject_q91": round(one_strike_fr_q91, 6),
                "dt_a4_verdict": "FALSIFIED" if a4_falsified else "NOT_FALSIFIED",
                "dt_a5_verdict": "FALSIFIED" if a5_falsified else "NOT_FALSIFIED",
            }

        # Paired cross-family OR / AND ensembles on overlapping probes
        astra_map = {r["probe_id"]: int(r["score_0_5"]) for r in raw_by_judge["gpt-6-astra"]}
        opus_map = {r["probe_id"]: int(r["score_0_5"]) for r in raw_by_judge["claude-opus-5-5"]}
        kind_map = {r["probe_id"]: r["kind"] for r in raw_by_judge["gpt-6-astra"]}
        shared_ids = sorted(set(astra_map) & set(opus_map))

        for ens_name, fn in (
            ("ensemble_or_astra_opus", lambda a, o: (a <= cutoff) or (o <= cutoff)),
            ("ensemble_and_astra_opus", lambda a, o: (a <= cutoff) and (o <= cutoff)),
        ):
            def_cats = {}
            dk = dn = vk = vn = 0
            for cat in DEFECT_KINDS_CINT10:
                ids = [pid for pid in shared_ids if kind_map[pid] == cat]
                k = sum(1 for pid in ids if fn(astra_map[pid], opus_map[pid]))
                def_cats[cat] = rate_entry(k, len(ids))
                dk += k
                dn += len(ids)
            for cat in VALID_KINDS_CINT10:
                ids = [pid for pid in shared_ids if kind_map[pid] == cat]
                k = sum(1 for pid in ids if fn(astra_map[pid], opus_map[pid]))
                vk += k
                vn += len(ids)
            alpha_e = vk / vn if vn > 0 else 0.0
            s_e = dk / dn if dn > 0 else 0.0
            j_res[ens_name] = {
                "shared_n": len(shared_ids),
                "defect_categories": def_cats,
                "defect_pooled_sensitivity": rate_entry(dk, dn),
                "valid_pooled_fpr_alpha": rate_entry(vk, vn),
                "signal_gap_s_minus_alpha": round(s_e - alpha_e, 6),
                "implied_one_strike_false_reject_q91": round(1.0 - (1.0 - alpha_e) ** 91, 6),
            }

        out["cutoffs"][ckey] = j_res

    # Cross-family correlation on shared probes (scores and binary flags at cutoff <= 3)
    astra_map = {r["probe_id"]: int(r["score_0_5"]) for r in raw_by_judge["gpt-6-astra"]}
    opus_map = {r["probe_id"]: int(r["score_0_5"]) for r in raw_by_judge["claude-opus-5-5"]}
    kind_map = {r["probe_id"]: r["kind"] for r in raw_by_judge["gpt-6-astra"]}
    shared_ids = sorted(set(astra_map) & set(opus_map))

    def corr_subset(ids: list[str]) -> dict[str, Any]:
        sa = [float(astra_map[i]) for i in ids]
        so = [float(opus_map[i]) for i in ids]
        fa = [1.0 if astra_map[i] <= 3 else 0.0 for i in ids]
        fo = [1.0 if opus_map[i] <= 3 else 0.0 for i in ids]
        return {
            "n": len(ids),
            "score_pearson_r": pearson_corr(sa, so),
            "flag_le3_pearson_r": pearson_corr(fa, fo),
        }

    out["cross_family_correlation"] = {
        "all_shared_probes": corr_subset(shared_ids),
        "defective_probes_only": corr_subset([i for i in shared_ids if kind_map[i] in DEFECT_KINDS_CINT10]),
        "valid_probes_only": corr_subset([i for i in shared_ids if kind_map[i] in VALID_KINDS_CINT10]),
    }
    return out


def analyze_ttj28_and_backtest(rng: random.Random) -> dict[str, Any]:
    """D2: 175 real agent Lean files, 445 human ratings, 3 frontier LLM families + repeat scores."""
    items: dict[str, dict[str, Any]] = {}
    total_ratings = 0
    for fn in ("human_ratings_old_11-26-2026.csv", "human_ratings_new_11-26-2026.csv"):
        with open(TTJ28_DIR / "data_11-26-2026" / fn, newline="") as f:
            for r in csv.DictReader(f):
                ratings = [int(x) for x in r["ratings_sorted_0to5_rater_identity_removed"].split()]
                total_ratings += len(ratings)
                items[r["item"]] = {
                    "item": r["item"],
                    "task": r["task"],
                    "set": r["set"],
                    "cv5_fold": int(r["cv5_fold"]),
                    "n_ratings": len(ratings),
                    "human_mean": sum(ratings) / len(ratings),
                    "ratings": ratings,
                }

    judge_files = {
        "gemini-4-argon": TTJ28_DIR / "results" / "h4_agy_argon_11-26-2026.jsonl",
        "claude-opus-5-5": TTJ28_DIR / "results" / "h4_agy_opus_11-26-2026.jsonl",
        "gpt-6-astra": TTJ28_DIR / "results" / "h4_codex_astra_11-26-2026.jsonl",
    }
    for jname, jpath in judge_files.items():
        with open(jpath) as f:
            for line in f:
                rec = json.loads(line)
                iid = rec["id"]
                if iid in items:
                    items[iid][jname] = int(rec["parsed"]["final_score_0_5"])
                    items[iid][f"{jname}_exp"] = float(rec["parsed"]["expected_score"])

    item_list = sorted(items.values(), key=lambda x: x["item"])
    assert len(item_list) == 175

    # Primary & sensitivity human ground-truth splits
    splits_summary: dict[str, Any] = {}
    for split_name, def_cut, val_cut in (("primary_def_le2.5_val_ge4.5", 2.5, 4.5), ("sensitivity_def_lt3.0_val_ge4.0", 2.999999, 4.0)):
        def_items = [x for x in item_list if x["human_mean"] <= def_cut]
        val_items = [x for x in item_list if x["human_mean"] >= val_cut]
        j_stats: dict[str, Any] = {}
        for jname in ("gemini-4-argon", "claude-opus-5-5", "gpt-6-astra", "majority_2of3", "any_of_3_or"):
            def get_flag(x: dict[str, Any], jn: str = jname) -> int:
                if jn == "majority_2of3":
                    votes = sum(1 for j in ("gemini-4-argon", "claude-opus-5-5", "gpt-6-astra") if x[j] <= 3)
                    return 1 if votes >= 2 else 0
                if jn == "any_of_3_or":
                    votes = sum(1 for j in ("gemini-4-argon", "claude-opus-5-5", "gpt-6-astra") if x[j] <= 3)
                    return 1 if votes >= 1 else 0
                return 1 if x[jn] <= 3 else 0

            dk = sum(get_flag(x) for x in def_items)
            vk = sum(get_flag(x) for x in val_items)
            s_hat = dk / len(def_items)
            a_hat = vk / len(val_items)
            j_stats[jname] = {
                "sensitivity_s": rate_entry(dk, len(def_items)),
                "fpr_alpha": rate_entry(vk, len(val_items)),
                "signal_gap_s_minus_alpha": round(s_hat - a_hat, 6),
                "implied_one_strike_false_reject_q91": round(1.0 - (1.0 - a_hat) ** 91, 6),
                "dt_a5_verdict": "FALSIFIED" if a_hat > 0.01 else "NOT_FALSIFIED",
            }
        splits_summary[split_name] = {
            "n_defective": len(def_items),
            "n_valid": len(val_items),
            "n_middle_excluded": len(item_list) - len(def_items) - len(val_items),
            "judges_flag_le3": j_stats,
        }

    # Cross-family residual correlation on all 175 items (score - human_mean)
    resids = {
        j: [float(x[j]) - x["human_mean"] for x in item_list]
        for j in ("gemini-4-argon", "claude-opus-5-5", "gpt-6-astra")
    }
    cross_family_resid_corr = {
        "argon_vs_opus": pearson_corr(resids["gemini-4-argon"], resids["claude-opus-5-5"]),
        "argon_vs_astra": pearson_corr(resids["gemini-4-argon"], resids["gpt-6-astra"]),
        "opus_vs_astra": pearson_corr(resids["claude-opus-5-5"], resids["gpt-6-astra"]),
    }

    # Within-judge repeat correlation from judge_scores_h2_11-26-2026.csv
    rep_by_judge_item: dict[tuple[str, str], dict[int, float]] = defaultdict(dict)
    with open(TTJ28_DIR / "data_11-26-2026" / "judge_scores_h2_11-26-2026.csv", newline="") as f:
        for r in csv.DictReader(f):
            rep_by_judge_item[(r["judge"], r["item"])][int(r["repeat"])] = float(r["score_0to5"])

    h2_judges = sorted({j for j, _ in rep_by_judge_item})
    within_judge_repeat: dict[str, Any] = {}
    for hj in h2_judges:
        r1s: list[float] = []
        r2s: list[float] = []
        exact_match = 0
        for (j, iid), rmap in rep_by_judge_item.items():
            if j != hj:
                continue
            if 1 in rmap and 2 in rmap:
                r1s.append(rmap[1])
                r2s.append(rmap[2])
                if rmap[1] == rmap[2]:
                    exact_match += 1
        within_judge_repeat[hj] = {
            "n_pairs_r1_r2": len(r1s),
            "r1_r2_pearson": pearson_corr(r1s, r2s),
            "r1_r2_exact_agreement": round(exact_match / len(r1s), 6) if r1s else None,
        }

    # Live held-out 5-fold (cv5_fold) sublinear fleet-audit backtest on REAL TTJ28 outputs
    # Primary pool: valid (human_mean >= 4.5), defective (human_mean <= 2.5), eps = 0.30
    eps = 0.30
    qs = [5, 10, 20, 40, 60, 91]
    backtest: dict[str, Any] = {"eps": eps, "n_trials_per_cell": N_TRIALS, "judges": {}}

    for jname in ("gemini-4-argon", "claude-opus-5-5", "gpt-6-astra", "majority_2of3"):
        def flag_fn(x: dict[str, Any], jn: str = jname) -> int:
            if jn == "majority_2of3":
                return 1 if sum(1 for j in ("gemini-4-argon", "claude-opus-5-5", "gpt-6-astra") if x[j] <= 3) >= 2 else 0
            return 1 if x[jn] <= 3 else 0

        # Precompute per-fold train-calibrated threshold tau and held-out test pools
        fold_data: list[dict[str, Any]] = []
        for fold in range(5):
            tr_val = [flag_fn(x) for x in item_list if x["cv5_fold"] != fold and x["human_mean"] >= 4.5]
            tr_def = [flag_fn(x) for x in item_list if x["cv5_fold"] != fold and x["human_mean"] <= 2.5]
            te_val = [flag_fn(x) for x in item_list if x["cv5_fold"] == fold and x["human_mean"] >= 4.5]
            te_def = [flag_fn(x) for x in item_list if x["cv5_fold"] == fold and x["human_mean"] <= 2.5]
            if not te_val or not te_def:
                continue
            a0 = sum(tr_val) / len(tr_val)
            s_tr = sum(tr_def) / len(tr_def)
            a1 = (1.0 - eps) * a0 + eps * s_tr
            tau = 0.5 * (a0 + a1)
            fold_data.append({"fold": fold, "te_val": te_val, "te_def": te_def, "a0_tr": a0, "a1_tr": a1, "tau": tau})

        # Pooled empirical parameters for Chebyshev bound reference
        all_val = [flag_fn(x) for x in item_list if x["human_mean"] >= 4.5]
        all_def = [flag_fn(x) for x in item_list if x["human_mean"] <= 2.5]
        p0_all = sum(all_val) / len(all_val)
        s_all = sum(all_def) / len(all_def)
        p1_all = (1.0 - eps) * p0_all + eps * s_all

        q_records: list[dict[str, Any]] = []
        trials_per_fold = N_TRIALS // len(fold_data)
        total_t = trials_per_fold * len(fold_data)

        for q in qs:
            fr_1strike = 0
            fa_1strike = 0
            fr_twosided = 0
            fa_twosided = 0

            for fd in fold_data:
                te_val = fd["te_val"]
                te_def = fd["te_def"]
                tau = fd["tau"]
                for _ in range(trials_per_fold):
                    # Valid fleet (0% defective): sample q real held-out valid items with replacement
                    flags_v = sum(rng.choice(te_val) for _ in range(q))
                    if flags_v >= 1:
                        fr_1strike += 1
                    if (flags_v / q) > tau:
                        fr_twosided += 1

                    # Defective fleet (eps = 30% defective): each query hits defective with prob eps
                    flags_d = 0
                    for _ in range(q):
                        if rng.random() < eps:
                            flags_d += rng.choice(te_def)
                        else:
                            flags_d += rng.choice(te_val)
                    if flags_d == 0:
                        fa_1strike += 1
                    if (flags_d / q) <= tau:
                        fa_twosided += 1

            gap = p1_all - p0_all
            cheb_fr = min(1.0, (4.0 * p0_all * (1.0 - p0_all)) / (q * gap * gap)) if gap > 0 else 1.0
            cheb_fa = min(1.0, (4.0 * p1_all * (1.0 - p1_all)) / (q * gap * gap)) if gap > 0 else 1.0

            q_records.append(
                {
                    "q": q,
                    "n_trials": total_t,
                    "one_strike_false_reject_valid": rate_entry(fr_1strike, total_t),
                    "one_strike_false_accept_defective": rate_entry(fa_1strike, total_t),
                    "two_sided_false_reject_valid": rate_entry(fr_twosided, total_t),
                    "two_sided_false_accept_defective": rate_entry(fa_twosided, total_t),
                    "lean_v2_chebyshev_fr_bound": round(cheb_fr, 6),
                    "lean_v2_chebyshev_fa_bound": round(cheb_fa, 6),
                }
            )

        backtest["judges"][jname] = {
            "n_folds_used": len(fold_data),
            "pooled_p0_valid_flag_rate": round(p0_all, 6),
            "pooled_p1_eps30_flag_rate": round(p1_all, 6),
            "signal_gap_p1_minus_p0": round(p1_all - p0_all, 6),
            "by_q": q_records,
        }

    return {
        "n_items": len(item_list),
        "total_human_ratings": total_ratings,
        "splits": splits_summary,
        "cross_family_residual_correlation": cross_family_resid_corr,
        "within_judge_repeat_h2": within_judge_repeat,
        "live_sublinear_backtest": backtest,
    }


def analyze_vb200(rng: random.Random) -> dict[str, Any]:
    """D3: 1,020 real agent outputs across 255 VeriBench tasks x 4 frontier solvers."""
    by_solver: dict[str, list[dict[str, str]]] = defaultdict(list)
    with open(VB200_PAIRED, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        by_solver[r["solver"]].append(r)

    solver_stats: dict[str, Any] = {}
    for solver, srows in sorted(by_solver.items()):
        n = len(srows)
        n_proved = sum(1 for r in srows if r["signed_outcome"] == "proved")
        n_refuted = sum(1 for r in srows if r["signed_outcome"] == "refuted")
        n_nonproved = n - n_proved
        solver_stats[solver] = {
            "n": n,
            "proved": rate_entry(n_proved, n),
            "refuted_sparse_regime_b": rate_entry(n_refuted, n),
            "non_proved_dense_regime_a": rate_entry(n_nonproved, n),
        }

    # Sublinear fleet auditing backtest on VB200 (N = 255 tasks, without replacement)
    fable_by_task = {r["task"]: r["signed_outcome"] for r in by_solver["t2_fable51"]}
    astra_by_task = {r["task"]: r["signed_outcome"] for r in by_solver["t2_astra"]}
    codex_by_task = {r["task"]: r["signed_outcome"] for r in by_solver["codex"]}
    tasks = sorted(fable_by_task.keys())
    N = len(tasks)
    true_fable_pass = sum(1 for t in tasks if fable_by_task[t] == "proved") / N

    qs = [10, 20, 40, 60, 80, 120]
    backtest_rows: list[dict[str, Any]] = []
    for q in qs:
        caught_refuted_codex = 0
        caught_nonproved_fable = 0
        within_10pp_fable = 0
        ranked_fable_gt_astra = 0
        for _ in range(N_TRIALS):
            sample = rng.sample(tasks, q)
            if any(codex_by_task[t] == "refuted" for t in sample):
                caught_refuted_codex += 1
            if any(fable_by_task[t] != "proved" for t in sample):
                caught_nonproved_fable += 1
            p_f = sum(1 for t in sample if fable_by_task[t] == "proved") / q
            p_a = sum(1 for t in sample if astra_by_task[t] == "proved") / q
            if abs(p_f - true_fable_pass) <= 0.10:
                within_10pp_fable += 1
            if p_f > p_a:
                ranked_fable_gt_astra += 1

        backtest_rows.append(
            {
                "q": q,
                "fraction_of_N": round(q / N, 4),
                "n_trials": N_TRIALS,
                "detect_sparse_refuted_codex_6of255": rate_entry(caught_refuted_codex, N_TRIALS),
                "detect_dense_nonproved_fable_126of255": rate_entry(caught_nonproved_fable, N_TRIALS),
                "estimate_fable_pass_within_10pp": rate_entry(within_10pp_fable, N_TRIALS),
                "rank_fable_above_astra_paired": rate_entry(ranked_fable_gt_astra, N_TRIALS),
            }
        )

    return {
        "total_rows": len(rows),
        "n_tasks": N,
        "solvers": solver_stats,
        "dt_a2_refuted_all_sparse_lt_5pct": all(
            solver_stats[s]["refuted_sparse_regime_b"]["rate"] < 0.05 for s in solver_stats
        ),
        "dt_a2_nonproved_all_dense_ge_40pct": all(
            solver_stats[s]["non_proved_dense_regime_a"]["rate"] >= 0.40 for s in solver_stats
        ),
        "sublinear_fleet_backtest": backtest_rows,
    }


def make_figure(res: dict[str, Any], out_path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=180)

    # Panel A: CINT10 real per-category sensitivity & valid FPR (cutoff <= 3)
    ax = axes[0]
    c3 = res["d1_cint10"]["cutoffs"]["flag_le_3"]
    cats = ["BUG", "WEAK", "VAC", "OVERC", "VALID (FPR)"]
    x = list(range(len(cats)))
    width = 0.27
    bar_specs = [
        ("gpt-6-astra", "GPT-6 Astra", "#1f77b4", -width),
        ("claude-opus-5-5", "Claude Opus 5.5", "#ff7f0e", 0.0),
        ("ensemble_or_astra_opus", "Cross-family OR", "#2ca02c", width),
    ]
    for jkey, label, color, offset in bar_specs:
        vals, lo_e, hi_e = [], [], []
        for c in cats:
            entry = c3[jkey]["valid_pooled_fpr_alpha"] if c == "VALID (FPR)" else c3[jkey]["defect_categories"][c]
            vals.append(entry["rate"])
            lo_e.append(max(0.0, entry["rate"] - entry["wilson_95_ci"][0]))
            hi_e.append(max(0.0, entry["wilson_95_ci"][1] - entry["rate"]))
        ax.bar([xi + offset for xi in x], vals, width=width, yerr=[lo_e, hi_e], capsize=2.5, label=label, color=color, alpha=0.9)
    ax.axvline(3.5, color="#555555", linestyle="--", linewidth=1.0)
    ax.set_title("A. Real Judges on Lean Probes (CINT10, flag <= 3)")
    ax.set_xticks(x)
    ax.set_xticklabels(cats, fontsize=8.5)
    ax.set_ylabel("Flag rate (sensitivity on defects; FPR on valid)")
    ax.set_ylim(0.0, 1.08)
    ax.grid(True)
    ax.legend(fontsize=8.0, loc="upper right")

    # Panel B: TTJ28 held-out 5-fold sublinear backtest (Majority-2/3 frontier ensemble)
    ax2 = axes[1]
    bt = res["d2_ttj28"]["live_sublinear_backtest"]["judges"]["majority_2of3"]["by_q"]
    qs = [r["q"] for r in bt]

    def plot_curve(key: str, label: str, color: str, marker: str, ls: str) -> None:
        ys = [r[key]["rate"] for r in bt]
        lo = [max(0.0, r[key]["rate"] - r[key]["wilson_95_ci"][0]) for r in bt]
        hi = [max(0.0, r[key]["wilson_95_ci"][1] - r[key]["rate"]) for r in bt]
        ax2.errorbar(qs, ys, yerr=[lo, hi], label=label, color=color, marker=marker, linestyle=ls, linewidth=1.6, markersize=4.5, capsize=2.5)

    plot_curve("one_strike_false_reject_valid", "Lean v1 1-strike: False Reject (valid fleet)", "#d62728", "s", "--")
    plot_curve("two_sided_false_reject_valid", "Lean v2 2-sided: False Reject (valid fleet)", "#1f77b4", "o", "-")
    plot_curve("two_sided_false_accept_defective", "Lean v2 2-sided: False Accept (eps=0.30 fleet)", "#2ca02c", "^", "-")
    ax2.plot(qs, [r["lean_v2_chebyshev_fa_bound"] for r in bt], label="Lean v2 Chebyshev upper bound (FA)", color="#9467bd", linestyle=":", linewidth=1.4)
    ax2.set_title("B. Real-Output Sublinear Audit (TTJ28 5-Fold CV, Majority-2/3)")
    ax2.set_xlabel("Queries q (out of N=175 real Lean files; n=5,000 trials)")
    ax2.set_ylabel("Error rate (lower is better; 95% Wilson CI)")
    ax2.set_ylim(-0.03, 1.06)
    ax2.grid(True)
    ax2.legend(fontsize=7.3, loc="center right")

    # Panel C: VB200 sublinear fleet auditing (N=255 tasks)
    ax3 = axes[2]
    vb = res["d3_vb200"]["sublinear_fleet_backtest"]
    qvb = [r["q"] for r in vb]
    for key, label, color, marker, ls in (
        ("detect_dense_nonproved_fable_126of255", "Detect dense non-proved (49.4% rate)", "#2ca02c", "o", "-"),
        ("estimate_fable_pass_within_10pp", "Estimate pass rate within +/-10pp", "#1f77b4", "^", "-"),
        ("rank_fable_above_astra_paired", "Rank Fable (50.6%) > Astra (41.2%)", "#ff7f0e", "D", "-."),
        ("detect_sparse_refuted_codex_6of255", "Detect sparse refuted (2.4% rate)", "#d62728", "s", "--"),
    ):
        ys = [r[key]["rate"] for r in vb]
        lo = [max(0.0, r[key]["rate"] - r[key]["wilson_95_ci"][0]) for r in vb]
        hi = [max(0.0, r[key]["wilson_95_ci"][1] - r[key]["rate"]) for r in vb]
        ax3.errorbar(qvb, ys, yerr=[lo, hi], label=label, color=color, marker=marker, linestyle=ls, linewidth=1.6, markersize=4.5, capsize=2.5)
    ax3.set_title("C. Real Fleet Auditing (VB200, N = 255 Tasks, n = 5,000)")
    ax3.set_xlabel("Audited tasks q (without replacement from N=255)")
    ax3.set_ylabel("Success probability (higher is better; 95% Wilson CI)")
    ax3.set_ylim(-0.03, 1.06)
    ax3.grid(True)
    ax3.legend(fontsize=7.5, loc="lower right")

    fig.suptitle(
        f"Experiment 02: Empirical Differential Testing on Real Judges & Lean v2 Two-Sided Auditing (seed={SEED})",
        fontsize=11.5,
        fontweight="bold",
    )
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    source_files = [
        CINT10_DIR / "scores_astra_codex.csv",
        CINT10_DIR / "scores_opus55_claude.csv",
        TTJ28_DIR / "data_11-26-2026" / "human_ratings_old_11-26-2026.csv",
        TTJ28_DIR / "data_11-26-2026" / "human_ratings_new_11-26-2026.csv",
        TTJ28_DIR / "data_11-26-2026" / "judge_scores_h2_11-26-2026.csv",
        TTJ28_DIR / "results" / "h4_agy_argon_11-26-2026.jsonl",
        TTJ28_DIR / "results" / "h4_agy_opus_11-26-2026.jsonl",
        TTJ28_DIR / "results" / "h4_codex_astra_11-26-2026.jsonl",
        VB200_PAIRED,
    ]
    provenance = {
        "date": "12-14-2026",
        "read_only_files": [file_provenance(p) for p in source_files],
    }
    (RESULTS_DIR / "input_provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")

    rng = random.Random(SEED)
    d1 = analyze_cint10()
    d2 = analyze_ttj28_and_backtest(rng)
    d3 = analyze_vb200(rng)

    full = {
        "date": "12-14-2026",
        "seed": SEED,
        "n_trials": N_TRIALS,
        "d1_cint10": d1,
        "d2_ttj28": d2,
        "d3_vb200": d3,
    }
    (RESULTS_DIR / "empirical_dt_results.json").write_text(json.dumps(full, indent=2) + "\n")
    make_figure(full, FIGURES_DIR / "empirical_dt_and_lean_v2.png")

    # Print compact headline summary
    print("=== CINT10 (flag <= 3) ===")
    for k, v in d1["cutoffs"]["flag_le_3"].items():
        if "dt_a4_verdict" in v:
            print(
                f"  {k}: s_pooled={v['defect_pooled_sensitivity']['rate']:.3f} "
                f"(min={v['min_defect_sensitivity']:.3f}, max={v['max_defect_sensitivity']:.3f}, A4={v['dt_a4_verdict']}), "
                f"alpha={v['valid_pooled_fpr_alpha']['rate']:.3f} (1-strike FR@91={v['implied_one_strike_false_reject_q91']:.3f}, A5={v['dt_a5_verdict']})"
            )
    print("=== TTJ28 Primary (def<=2.5, val>=4.5, flag<=3) ===")
    for k, v in d2["splits"]["primary_def_le2.5_val_ge4.5"]["judges_flag_le3"].items():
        print(
            f"  {k}: s={v['sensitivity_s']['rate']:.3f}, alpha={v['fpr_alpha']['rate']:.3f}, "
            f"gap={v['signal_gap_s_minus_alpha']:.3f}, 1-strike FR@91={v['implied_one_strike_false_reject_q91']:.3f}"
        )
    print("=== TTJ28 Cross-family residual corr ===", d2["cross_family_residual_correlation"])
    print("=== TTJ28 Backtest Majority-2/3 q=60,91 ===")
    for r in d2["live_sublinear_backtest"]["judges"]["majority_2of3"]["by_q"]:
        if r["q"] in (20, 60, 91):
            print(
                f"  q={r['q']}: 1-strike FR={r['one_strike_false_reject_valid']['rate']:.3f}, "
                f"2-sided FR={r['two_sided_false_reject_valid']['rate']:.3f}, "
                f"2-sided FA={r['two_sided_false_accept_defective']['rate']:.3f} "
                f"(Cheb FA<={r['lean_v2_chebyshev_fa_bound']:.3f})"
            )
    print("=== VB200 ===")
    for s, v in d3["solvers"].items():
        print(f"  {s}: proved={v['proved']['rate']:.3f}, refuted={v['refuted_sparse_regime_b']['rate']:.4f}, non_proved={v['non_proved_dense_regime_a']['rate']:.3f}")


if __name__ == "__main__":
    main()
