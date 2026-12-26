"""Experiment 13: Modern statistical calibration & sequential auditing baselines
(Task-Clustered CRC + Bonferroni, Prediction-Powered Inference, Sequential E-Values)
vs. Plug-in and Item-level Clopper-Pearson across 90 in-distribution folds,
90 cross-class transfers, and P0 human-rated specifications.

Zero paid API spend ($0.00). Local CPU only. Fixed seed 20261225.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42
import numpy as np
from scipy.stats import norm, t as t_dist

SEED = 20261225
EPS = 0.30
DELTA = 0.05
DELTA_CAL = 0.025
DELTA_DEP = 0.025
MAX_Q = 512
N_MC = 5000

ROOT = Path(__file__).resolve().parents[3]
EXP_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP_DIR / "results"
FIG_DIR = EXP_DIR / "figures"
RES_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


exp11 = load_module(
    "run_exp11",
    ROOT / "experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/scripts/run_exp11.py",
)

# Load Exp 10 data loader for P0 human ratings
exp10_dir = ROOT / "experiments/10_judge_aware_calibrated_audit_after_heldout_transfer_failure_start_20Dec2026/scripts"
if str(exp10_dir) not in sys.path:
    sys.path.insert(0, str(exp10_dir))
import data as exp10_data  # type: ignore


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def kl_bern(p: float, q: float) -> float:
    """Binary KL divergence KL(p || q) for p, q in [0, 1]."""
    p = min(max(p, 0.0), 1.0)
    q = min(max(q, 1e-15), 1.0 - 1e-15)
    v = 0.0
    if p > 0.0:
        v += p * math.log(p / q)
    if p < 1.0:
        v += (1.0 - p) * math.log((1.0 - p) / (1.0 - q))
    return v


def kl_chernoff_upper(mean_val: float, n_clusters: int, alpha: float) -> float:
    """Exact finite-sample Chernoff-KL upper bound for [0,1]-bounded cluster means (Hoeffding 1963)."""
    if n_clusters <= 0:
        return 1.0
    if mean_val >= 1.0:
        return 1.0
    thresh = math.log(1.0 / alpha) / n_clusters
    lo, hi = max(0.0, mean_val), 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if kl_bern(mean_val, mid) <= thresh:
            lo = mid
        else:
            hi = mid
    return hi


def kl_chernoff_lower(mean_val: float, n_clusters: int, alpha: float) -> float:
    """Exact finite-sample Chernoff-KL lower bound for [0,1]-bounded cluster means (Hoeffding 1963)."""
    if n_clusters <= 0:
        return 0.0
    if mean_val <= 0.0:
        return 0.0
    thresh = math.log(1.0 / alpha) / n_clusters
    lo, hi = 0.0, min(1.0, mean_val)
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if kl_bern(mean_val, mid) <= thresh:
            hi = mid
        else:
            lo = mid
    return lo


def task_cluster_means(rows: list[dict[str, Any]], tau: float) -> tuple[list[float], list[float]]:
    """Return per-task clean flag rates (y==1) and per-task defect flag rates (y==0)."""
    clean_by_t: dict[str, list[int]] = defaultdict(list)
    def_by_t: dict[str, list[int]] = defaultdict(list)
    for r in rows:
        flag = 1 if r["p"] <= tau else 0
        t = str(r["task"])
        if r["y"] == 1:
            clean_by_t[t].append(flag)
        else:
            def_by_t[t].append(flag)
    c_means = [sum(v) / len(v) for v in clean_by_t.values() if v]
    d_means = [sum(v) / len(v) for v in def_by_t.values() if v]
    return c_means, d_means


def calibrate_task_rcps_bonf(train_rows: list[dict[str, Any]], eps: float = EPS) -> dict[str, Any]:
    """M3: Task-Clustered RCPS / Learn-Then-Test (Bates et al. 2021) + Bonferroni with proper delta-split:
    alpha_cal = 0.025 / (3 * 9) across 9 thresholds x 3 bounds, delta_dep = 0.025 -> total <= 0.05.
    """
    taus = [round(0.1 * i, 1) for i in range(1, 10)]
    alpha_bonf = DELTA_CAL / (3 * len(taus))
    best = None
    for tau in taus:
        c_means, d_means = task_cluster_means(train_rows, tau)
        if not c_means or not d_means:
            continue
        a_bar = float(np.mean(c_means))
        s_bar = float(np.mean(d_means))
        a_hi = kl_chernoff_upper(a_bar, len(c_means), alpha_bonf)
        a_lo = kl_chernoff_lower(a_bar, len(c_means), alpha_bonf)
        s_lo = kl_chernoff_lower(s_bar, len(d_means), alpha_bonf)
        fit = exp11.fit_min_q(
            a_hi, s_lo, eps=eps, max_q=MAX_Q, a0_mix=a_lo,
            target_d=1.0 - DELTA_DEP, target_f=DELTA_DEP,
        )
        if fit is None:
            continue
        q, k = fit
        cand = {
            "tau": tau, "q": q, "k": k, "a_hi": a_hi, "a_lo": a_lo, "s_lo": s_lo,
            "n_tasks_clean": len(c_means), "n_tasks_def": len(d_means),
        }
        if best is None or (q, abs(tau - 0.5)) < (best["q"], abs(best["tau"] - 0.5)):
            best = cand
    if best is None:
        return {"abstain": True, "tau": None, "q": None, "k": None}
    best["abstain"] = False
    return best


def calibrate_score_rect_t(train_rows: list[dict[str, Any]], eps: float = EPS) -> dict[str, Any]:
    """M4: Clean-Centered Task-Clustered Score-Rectifier t-Test (PPI-style continuous score test
    with exact Student-t critical value t_{0.95, m_tasks-1} for finite task counts).
    """
    clean_by_t: dict[str, list[float]] = defaultdict(list)
    def_by_t: dict[str, list[float]] = defaultdict(list)
    f_clean = []
    f_def = []
    for r in train_rows:
        f_val = 1.0 - float(r["p"])
        t = str(r["task"])
        if r["y"] == 1:
            clean_by_t[t].append(f_val)
            f_clean.append(f_val)
        else:
            def_by_t[t].append(f_val)
            f_def.append(f_val)
    c_means = [float(np.mean(v)) for v in clean_by_t.values() if v]
    m_tasks = len(c_means)
    if m_tasks < 2 or not f_clean or not f_def:
        return {"abstain": True, "q": None}
    rect_mean = -float(np.mean(c_means))
    se_rect_sq = float(np.var(c_means, ddof=1)) / m_tasks
    z = float(t_dist.ppf(1.0 - DELTA, df=m_tasks - 1))

    mu_def = eps * float(np.mean(f_def)) + (1.0 - eps) * float(np.mean(f_clean)) + rect_mean
    gap = mu_def
    if gap <= 2.0 * z * math.sqrt(se_rect_sq) + 1e-9:
        return {
            "abstain": True, "q": None, "rect_mean": rect_mean,
            "se_rect": math.sqrt(se_rect_sq), "gap": gap,
        }
    var_f_clean = float(np.var(f_clean, ddof=1)) if len(f_clean) > 1 else 0.0
    var_f_mix = (
        eps * (float(np.var(f_def, ddof=1)) if len(f_def) > 1 else 0.0)
        + (1.0 - eps) * var_f_clean
        + eps * (1.0 - eps) * (float(np.mean(f_def)) - float(np.mean(f_clean))) ** 2
    )
    q_pick = None
    for q in range(30, MAX_Q + 1):
        se_c = math.sqrt(se_rect_sq + var_f_clean / q)
        se_d = math.sqrt(se_rect_sq + var_f_mix / q)
        if z * (se_c + se_d) <= gap:
            q_pick = q
            break
    if q_pick is None:
        return {
            "abstain": True, "q": None, "rect_mean": rect_mean,
            "se_rect": math.sqrt(se_rect_sq), "gap": gap,
        }
    return {
        "abstain": False, "q": q_pick, "rect_mean": rect_mean,
        "se_rect_sq": se_rect_sq, "se_rect": math.sqrt(se_rect_sq),
        "z": z, "gap": gap,
    }


def eval_ppi(rule: dict[str, Any], test_rows: list[dict[str, Any]], rng: np.random.Generator, eps: float = EPS) -> dict[str, Any]:
    if rule["abstain"]:
        return {"abstain": True, "D": None, "F": None, "W": None, "pass": False, "q_eff": None}
    q = int(rule["q"])
    rect_mean = float(rule["rect_mean"])
    se_rect_sq = float(rule["se_rect_sq"])
    z = float(rule["z"])
    f_clean = np.array([1.0 - float(r["p"]) for r in test_rows if r["y"] == 1], dtype=float)
    f_def = np.array([1.0 - float(r["p"]) for r in test_rows if r["y"] == 0], dtype=float)
    if len(f_clean) == 0 or len(f_def) == 0:
        return {"abstain": True, "D": None, "F": None, "W": None, "pass": False, "q_eff": None}

    # Clean fleet draws (eps = 0)
    idx_c = rng.integers(0, len(f_clean), size=(N_MC, q))
    samp_c = f_clean[idx_c]
    mean_c = samp_c.mean(axis=1) + rect_mean
    var_c = samp_c.var(axis=1, ddof=1) if q > 1 else np.zeros(N_MC)
    lcb_c = mean_c - z * np.sqrt(se_rect_sq + var_c / q)
    F = float(np.mean(lcb_c > 0.0))

    # Defective fleet draws (eps = 0.30)
    is_def = rng.random(size=(N_MC, q)) < eps
    idx_d = rng.integers(0, len(f_def), size=(N_MC, q))
    idx_c2 = rng.integers(0, len(f_clean), size=(N_MC, q))
    samp_m = np.where(is_def, f_def[idx_d], f_clean[idx_c2])
    mean_m = samp_m.mean(axis=1) + rect_mean
    var_m = samp_m.var(axis=1, ddof=1) if q > 1 else np.zeros(N_MC)
    lcb_m = mean_m - z * np.sqrt(se_rect_sq + var_m / q)
    D = float(np.mean(lcb_m > 0.0))

    W = 0.5 * (1.0 - D + F)
    passed = (D >= 0.95) and (F <= 0.05) and (W <= 0.05)
    return {"abstain": False, "D": D, "F": F, "W": W, "pass": passed, "q_eff": float(q)}


def calibrate_evalue_seq(train_rows: list[dict[str, Any]], eps: float = EPS) -> dict[str, Any]:
    """M5: Sequential Anytime-Valid Betting Martingale / E-Value (Waudby-Smith & Ramdas 2024)
    with proper delta-split: alpha_cal = 0.025 / (3 * 9), stopping threshold E_t >= 1/0.025 = 40.
    """
    taus = [round(0.1 * i, 1) for i in range(1, 10)]
    alpha_bonf = DELTA_CAL / (3 * len(taus))
    best = None
    for tau in taus:
        c_means, d_means = task_cluster_means(train_rows, tau)
        if not c_means or not d_means:
            continue
        a_hi = kl_chernoff_upper(float(np.mean(c_means)), len(c_means), alpha_bonf)
        a_lo = kl_chernoff_lower(float(np.mean(c_means)), len(c_means), alpha_bonf)
        s_lo = kl_chernoff_lower(float(np.mean(d_means)), len(d_means), alpha_bonf)
        p_mix_lo = eps * s_lo + (1.0 - eps) * a_lo
        if p_mix_lo <= a_hi + 1e-6:
            continue
        lam_max = 0.90 / max(a_hi, 1e-6)
        lam_star = (p_mix_lo - a_hi) / max(a_hi * (1.0 - a_hi), 1e-6)
        lam = min(max(lam_star, 1e-3), lam_max)
        g1 = math.log(1.0 + lam * (1.0 - a_hi))
        g0 = math.log(1.0 - lam * a_hi)
        drift = p_mix_lo * g1 + (1.0 - p_mix_lo) * g0
        if drift <= 1e-6:
            continue
        est_tau = math.log(1.0 / DELTA_DEP) / drift
        if est_tau > MAX_Q:
            continue
        cand = {
            "tau": tau, "a_hi": a_hi, "p_mix_lo": p_mix_lo, "lam": lam,
            "g1": g1, "g0": g0, "est_tau": est_tau,
        }
        if best is None or est_tau < best["est_tau"]:
            best = cand
    if best is None:
        return {"abstain": True, "tau": None}
    best["abstain"] = False
    return best


def eval_evalue_seq(rule: dict[str, Any], test_rows: list[dict[str, Any]], rng: np.random.Generator, eps: float = EPS) -> dict[str, Any]:
    if rule["abstain"]:
        return {"abstain": True, "D": None, "F": None, "W": None, "pass": False, "q_eff": None}
    tau = float(rule["tau"])
    g1 = float(rule["g1"])
    g0 = float(rule["g0"])
    log_thresh = math.log(1.0 / DELTA_DEP)

    n_def = sum(1 for r in test_rows if r["y"] == 0)
    tp = sum(1 for r in test_rows if r["y"] == 0 and r["p"] <= tau)
    n_val = sum(1 for r in test_rows if r["y"] == 1)
    fp = sum(1 for r in test_rows if r["y"] == 1 and r["p"] <= tau)
    if n_def == 0 or n_val == 0:
        return {"abstain": True, "D": None, "F": None, "W": None, "pass": False, "q_eff": None}
    s_te = tp / n_def
    a_te = fp / n_val
    p_mix = eps * s_te + (1.0 - eps) * a_te

    # Clean fleet (a_te)
    z_c = rng.random(size=(N_MC, MAX_Q)) < a_te
    lw_c = np.cumsum(np.where(z_c, g1, g0), axis=1)
    hit_c = lw_c >= log_thresh
    F = float(np.mean(hit_c.any(axis=1)))

    # Defective fleet (p_mix)
    z_d = rng.random(size=(N_MC, MAX_Q)) < p_mix
    lw_d = np.cumsum(np.where(z_d, g1, g0), axis=1)
    hit_d = lw_d >= log_thresh
    any_d = hit_d.any(axis=1)
    D = float(np.mean(any_d))
    stop_times = np.where(any_d, np.argmax(hit_d, axis=1) + 1, MAX_Q)
    mean_stop = float(np.mean(stop_times))

    W = 0.5 * (1.0 - D + F)
    passed = (D >= 0.95) and (F <= 0.05) and (W <= 0.05)
    return {"abstain": False, "D": D, "F": F, "W": W, "pass": passed, "q_eff": mean_stop}


def eval_all_methods(
    train_rows: list[dict[str, Any]],
    test_rows: list[dict[str, Any]],
    rng: np.random.Generator,
) -> dict[str, dict[str, Any]]:
    out = {}
    # M1: Plug-in
    r_pl = exp11.calibrate_rule(train_rows, "plugin", eps=EPS)
    e_pl = exp11.eval_rule(r_pl, test_rows, eps=EPS)
    e_pl["q_eff"] = float(r_pl["q"]) if not r_pl["abstain"] else None
    out["plugin"] = e_pl

    # M2: Item-level CP
    r_cp = exp11.calibrate_rule(train_rows, "conservative_cp", eps=EPS)
    e_cp = exp11.eval_rule(r_cp, test_rows, eps=EPS)
    e_cp["q_eff"] = float(r_cp["q"]) if not r_cp["abstain"] else None
    out["item_cp"] = e_cp

    # M3: Task-Clustered RCPS / LTT + Bonferroni (delta-split)
    r_rcps = calibrate_task_rcps_bonf(train_rows, eps=EPS)
    e_rcps = exp11.eval_rule(r_rcps, test_rows, eps=EPS)
    e_rcps["q_eff"] = float(r_rcps["q"]) if not r_rcps["abstain"] else None
    out["task_rcps_bonf"] = e_rcps

    # M4: Clean-Centered Task-Clustered Score-Rectifier t-Test
    r_sr = calibrate_score_rect_t(train_rows, eps=EPS)
    out["score_rect_t"] = eval_ppi(r_sr, test_rows, rng, eps=EPS)

    # M5: Sequential Anytime-Valid E-Value (delta-split)
    r_ev = calibrate_evalue_seq(train_rows, eps=EPS)
    out["evalue_seq"] = eval_evalue_seq(r_ev, test_rows, rng, eps=EPS)
    return out


def summarize_records(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    methods = ["plugin", "item_cp", "task_rcps_bonf", "score_rect_t", "evalue_seq"]
    summary = {}
    for m in methods:
        rs = [r for r in records if r["method"] == m]
        n_tot = len(rs)
        dec = [r for r in rs if not r["abstain"]]
        n_dec = len(dec)
        n_abs = n_tot - n_dec
        n_pass = sum(1 for r in dec if r["pass"])
        n_fail = n_dec - n_pass
        n_fp_fail = sum(1 for r in dec if r["F"] is not None and r["F"] > 0.05)
        n_fn_fail = sum(1 for r in dec if r["D"] is not None and r["D"] < 0.95)
        summary[m] = {
            "n_total": n_tot,
            "n_decided": n_dec,
            "n_abstain": n_abs,
            "n_pass": n_pass,
            "n_fail": n_fail,
            "n_fp_fail": n_fp_fail,
            "n_fn_fail": n_fn_fail,
            "pass_of_total": round(n_pass / n_tot, 4) if n_tot else 0.0,
            "pass_of_decided": round(n_pass / n_dec, 4) if n_dec else 0.0,
            "mean_F": round(float(np.mean([r["F"] for r in dec])), 4) if dec else None,
            "mean_D": round(float(np.mean([r["D"] for r in dec])), 4) if dec else None,
            "mean_W": round(float(np.mean([r["W"] for r in dec])), 4) if dec else None,
            "mean_q_eff": round(float(np.mean([r["q_eff"] for r in dec if r["q_eff"] is not None])), 2) if dec else None,
        }
    return summary


def make_figure(id_sum: dict, cc_sum: dict, p0_sum: dict) -> None:
    methods = ["plugin", "item_cp", "task_rcps_bonf", "score_rect_t", "evalue_seq"]
    labels = ["Plug-in", "Item CP", "Task RCPS\n+Bonf.", "Score-Rect\nt-Test", "E-Value\n(Seq.)"]
    x = np.arange(len(methods))
    w = 0.26

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    # Panel A: In-Distribution CV vs Cross-Class Shift Pass/Abstain/Fail
    ax = axes[0]
    id_pass = [100.0 * id_sum[m]["n_pass"] / id_sum[m]["n_total"] for m in methods]
    cc_pass = [100.0 * cc_sum[m]["n_pass"] / cc_sum[m]["n_total"] for m in methods]
    cc_abs = [100.0 * cc_sum[m]["n_abstain"] / cc_sum[m]["n_total"] for m in methods]
    cc_fail = [100.0 * cc_sum[m]["n_fail"] / cc_sum[m]["n_total"] for m in methods]

    ax.bar(x - w, id_pass, width=w, label="ID 5-Fold Pass (90)", color="#1f77b4")
    ax.bar(x, cc_pass, width=w, label="Cross-Class Pass (90)", color="#2ca02c")
    ax.bar(x + w, cc_fail, width=w, label="Cross-Class Fail (90)", color="#d62728")
    ax.bar(x + w, cc_abs, width=w, bottom=cc_fail, label="Cross-Class Abstain (90)", color="#ff7f0e", alpha=0.85)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("Share of Folds / Pairs (%)")
    ax.set_ylim(0, 112)
    ax.set_title("(A) Multi-Class ID vs. Cross-Class Shift (P1–P7)")
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=7.5, loc="upper right", ncol=2)

    # Panel B: Mean Effective Budget (q_eff) vs Mean Clean False Alarm (ID & Shift)
    ax2 = axes[1]
    id_q = [id_sum[m]["mean_q_eff"] if id_sum[m]["mean_q_eff"] is not None else np.nan for m in methods]
    id_f = [100.0 * id_sum[m]["mean_F"] if id_sum[m]["mean_F"] is not None else np.nan for m in methods]
    cc_f = [100.0 * cc_sum[m]["mean_F"] if cc_sum[m]["mean_F"] is not None else np.nan for m in methods]

    b1 = ax2.bar(x - 0.18, np.nan_to_num(id_q, nan=0.0), width=0.35, color="#4c78a8", alpha=0.85, label="Mean ID Budget $q$ / $\\mathbb{E}[\\tau]$")
    for idx, val in enumerate(id_q):
        if np.isnan(val):
            ax2.text(x[idx], 8.0, "Abst.\n(90/90)", ha="center", va="bottom", fontsize=7.2, color="#b25900", fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.5)
    ax2.set_ylabel("Mean Queries / Stopping Time ($q$)")
    ax2.set_title("(B) ID Query Budget vs. Cross-Class Clean FPR")
    ax2.grid(True, alpha=0.35)

    ax2b = ax2.twinx()
    ax2b.plot(x, id_f, "o-", color="#2ca02c", linewidth=2, label="ID Mean Clean $F$ (%)")
    ax2b.plot(x, cc_f, "s--", color="#d62728", linewidth=2, label="Cross-Class Mean Clean $F$ (%)")
    ax2b.axhline(5.0, color="black", linestyle=":", linewidth=1.2, label="5% Target Gate")
    ax2b.set_ylabel("Mean Clean False Alarm $F$ (%)")
    ax2b.set_ylim(0, max(30.0, float(np.nanmax(cc_f)) + 5.0))

    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2b.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, fontsize=7.2, loc="upper left")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "exp13_modern_baselines.pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    rng = np.random.default_rng(SEED)
    provenance: dict[str, str] = {}
    panels = exp11.load_scalar_panels(provenance)

    # 1. In-distribution 5-fold task-disjoint CV (6 panels x 3 judges x 5 folds = 90)
    id_panels = [
        "TTJ54_soundness", "TTJ60_quant_vacuity", "TTJ62_completeness",
        "TTJ63_nonlinear", "TTJ68_hard_multistep", "TTJ70_real_veribench",
    ]
    id_records: list[dict[str, Any]] = []
    for pname in id_panels:
        for jname, rows in sorted(panels[pname].items()):
            splits = exp11.make_task_folds(rows, n_folds=5)
            for f_idx, (tr, te) in enumerate(splits):
                res = eval_all_methods(tr, te, rng)
                for m, ev in res.items():
                    id_records.append({
                        "panel": pname, "judge": jname, "fold": f_idx, "method": m,
                        "abstain": ev["abstain"], "pass": ev["pass"],
                        "D": ev["D"], "F": ev["F"], "W": ev["W"], "q_eff": ev["q_eff"],
                    })

    # 2. Cross-class transfer (exact Exp 11B 90 ordered pairs across shared frontier judges)
    all_panel_names = list(panels.keys())
    cc_records: list[dict[str, Any]] = []
    for jname in ["claude-opus-5-5", "gpt-6-astra", "gemini-4-neon-high"]:
        avail = [p for p in all_panel_names if jname in panels[p]]
        for p_src in avail:
            for p_dst in avail:
                if p_src == p_dst:
                    continue
                res = eval_all_methods(panels[p_src][jname], panels[p_dst][jname], rng)
                for m, ev in res.items():
                    cc_records.append({
                        "src_panel": p_src, "dst_panel": p_dst, "judge": jname, "method": m,
                        "abstain": ev["abstain"], "pass": ev["pass"],
                        "D": ev["D"], "F": ev["F"], "W": ev["W"], "q_eff": ev["q_eff"],
                    })

    # 3. P0 Human-rated VeriBench specifications (Exp 09/10, 5 task-disjoint folds x 3 judges = 15)
    p0_panels, _ = exp10_data.get_data()
    p0_rows_raw = p0_panels["ttj"]
    p0_records: list[dict[str, Any]] = []
    for jname in exp10_data.JUDGES:
        for fold in range(5):
            tr = [
                {"task": str(r["task"]), "y": 0 if int(r["bad"]) == 1 else 1, "p": float(r[jname])}
                for r in p0_rows_raw if int(r["fold"]) != fold
            ]
            te = [
                {"task": str(r["task"]), "y": 0 if int(r["bad"]) == 1 else 1, "p": float(r[jname])}
                for r in p0_rows_raw if int(r["fold"]) == fold
            ]
            res = eval_all_methods(tr, te, rng)
            for m, ev in res.items():
                p0_records.append({
                    "judge": jname, "fold": fold, "method": m,
                    "abstain": ev["abstain"], "pass": ev["pass"],
                    "D": ev["D"], "F": ev["F"], "W": ev["W"], "q_eff": ev["q_eff"],
                })

    write_csv(RES_DIR / "id_cv_baselines.csv", id_records)
    write_csv(RES_DIR / "cross_class_baselines.csv", cc_records)
    write_csv(RES_DIR / "p0_human_baselines.csv", p0_records)

    id_sum = summarize_records(id_records)
    cc_sum = summarize_records(cc_records)
    p0_sum = summarize_records(p0_records)

    summary = {
        "seed": SEED, "eps": EPS, "delta": DELTA, "max_q": MAX_Q, "n_mc": N_MC,
        "in_distribution_90": id_sum,
        "cross_class_90": cc_sum,
        "p0_human_15": p0_sum,
    }
    (RES_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (RES_DIR / "input_provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")
    make_figure(id_sum, cc_sum, p0_sum)

    print("=== EXP 13 SUMMARY ===")
    print("ID 90:", json.dumps(id_sum, indent=2))
    print("Cross-class 90:", json.dumps(cc_sum, indent=2))
    print("P0 Human 15:", json.dumps(p0_sum, indent=2))


if __name__ == "__main__":
    main()
