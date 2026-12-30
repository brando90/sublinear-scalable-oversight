"""Experiment 20: Tolerant specification auditing, certified distance bounds,
and frozen P7 judge self-consistency vs. soundness diagnostic (Waingarten CIS 6770 audit).

Zero paid API spend ($0.00). Deterministic seed 20261230.
Uses provably complete ascending search for exact global minimum two-sided binomial budgets.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42
import numpy as np
from scipy.stats import beta, binom

EXP_DIR = Path(__file__).resolve().parents[1]
ROOT = EXP_DIR.parents[1]
RESULTS_DIR = EXP_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
PAPER_FIG_DIR = ROOT / "paper_latex_and_notes/icml2027_paper/figures"

SEED = 20261230
DELTA = 0.05


def exact_min_q_two_sided(
    p0: float,
    p1: float,
    delta: float = DELTA,
    q_max: int = 250000,
    batch_size: int = 4096,
) -> tuple[int, int, float, float]:
    """Provably exact global minimum (q, k) via vectorized ascending enumeration over q = 1..q_max
    satisfying Pr[Bin(q, p0) >= k] <= delta and Pr[Bin(q, p1) >= k] >= 1 - delta.
    """
    assert 0.0 <= p0 < p1 <= 1.0
    if p0 == 0.0:
        # 1-strike (k = 1): smallest q >= 1 with (1 - p1)^q <= delta
        q = 1
        while q <= q_max:
            det = float(binom.sf(0, q, p1))
            if det >= 1.0 - delta:
                return q, 1, 0.0, det
            q += 1
        raise RuntimeError(f"Infeasible within q_max={q_max} for p0=0, p1={p1}")

    for start in range(1, q_max + 1, batch_size):
        end = min(q_max, start + batch_size - 1)
        qs = np.arange(start, end + 1, dtype=np.int64)
        # Candidate smallest threshold k where sf(k - 1, q, p0) <= delta
        ks = binom.isf(delta, qs, p0).astype(np.int64) + 1
        ks = np.clip(ks, 1, qs + 1)
        # Exact boundary adjustment for numerical safety at discrete jumps
        for _ in range(3):
            dec = (ks > 1) & (binom.sf(ks - 2, qs, p0) <= delta)
            if not np.any(dec):
                break
            ks[dec] -= 1
        for _ in range(3):
            inc = (ks <= qs) & (binom.sf(ks - 1, qs, p0) > delta)
            if not np.any(inc):
                break
            ks[inc] += 1
        valid_k = ks <= qs
        dets = np.zeros_like(qs, dtype=np.float64)
        if np.any(valid_k):
            dets[valid_k] = binom.sf(ks[valid_k] - 1, qs[valid_k], p1)
        ok = valid_k & (dets >= 1.0 - delta)
        if np.any(ok):
            idx = int(np.argmax(ok))
            q_best = int(qs[idx])
            k_best = int(ks[idx])
            fp_best = float(binom.sf(k_best - 1, q_best, p0))
            det_best = float(binom.sf(k_best - 1, q_best, p1))
            assert fp_best <= delta and det_best >= 1.0 - delta
            return q_best, k_best, fp_best, det_best
    raise RuntimeError(f"Infeasible within q_max={q_max} for p0={p0}, p1={p1}")


def cp_one_sided_lower(k: int, q: int, delta: float = DELTA) -> float:
    """Exact one-sided (1-delta) Clopper-Pearson lower bound on binomial rate p."""
    if k <= 0:
        return 0.0
    return float(beta.ppf(delta, k, q - k + 1))


def cp_one_sided_upper(k: int, q: int, delta: float = DELTA) -> float:
    """Exact one-sided (1-delta) Clopper-Pearson upper bound on binomial rate p."""
    if k >= q:
        return 1.0
    return float(beta.ppf(1.0 - delta, k + 1, q - k))


def lean_it_lower_bound(p0: float, p1: float) -> float:
    """Exact Lean InformationLowerBound / TolerantAudit formula: 3*p0*(1-p0)/(4*(p1-p0)^2)."""
    return 3.0 * p0 * (1.0 - p0) / (4.0 * (p1 - p0) ** 2)


def main() -> None:
    s15 = json.loads((ROOT / "experiments/15_live_prospective_witness_audit_and_measured_costs_start_25Dec2026/results/summary.json").read_text())
    s17 = json.loads((ROOT / "experiments/17_identity_aware_repeat_denoising_vs_persistent_fp_start_27Dec2026/results/summary.json").read_text())
    lean_tol = json.loads((ROOT / "lean/receipts/tolerant_audit_lean_check.json").read_text())
    assert lean_tol["outcome"] == "passed" and not lean_tol["problems"]

    # Real calibrated parameters from committed receipts:
    sw_p8_pt = 46.0 / 48.0                      # P8 pooled witness Opus sensitivity (46/48)
    sw_p13b_cp95 = float(beta.ppf(DELTA, 13, 1)) # Exp 19 P13b CP95 lower sensitivity (13/13 -> 0.794183...)
    sw_p12_cp95 = float(beta.ppf(DELTA, 20, 1))  # Exp 15 P12 live CP95 lower sensitivity (20/20 -> 0.860892...)
    w_wall_p10 = float(s15["w_p10_wall_median"]) # Exp 15 P10 median wall overhead (1.249x)
    a_p7_neon = 6.0 / 24.0                       # Exp 11 P7 Neon clean FPR (6/24 = 0.25)
    a_p7_opus = 11.0 / 24.0                      # Exp 11 P7 Opus clean FPR (11/24 = 0.458333...)
    a_ref, s_ref = 0.05, 0.80                    # Reference noisy scalar judge

    # --- Part B: Tolerant Specification Auditing Grid (Exact Global Minima) ---
    grid_pairs = [
        (0.001, 0.01),
        (0.002, 0.01),
        (0.002, 0.02),
        (0.005, 0.02),
        (0.01, 0.05),
        (0.02, 0.10),
        (0.05, 0.10),
    ]
    tolerant_rows = []
    for eps0, eps1 in grid_pairs:
        q_1strike, _, _, _ = exact_min_q_two_sided(0.0, eps1 * sw_p8_pt)
        fr_1strike_at_eps0 = float(1.0 - (1.0 - eps0 * sw_p8_pt) ** q_1strike)

        # Fixed-rate P8 witness scenario (s_w = 46/48 under both H0 and H1)
        q_w_p8, k_w_p8, fp_w_p8, det_w_p8 = exact_min_q_two_sided(eps0 * sw_p8_pt, eps1 * sw_p8_pt)
        # Fixed-rate CP95 lower-sensitivity scenario (s_w = sw_p13b_cp95 under both H0 and H1)
        q_w_cp_fixed, k_w_cp_fixed, _, _ = exact_min_q_two_sided(eps0 * sw_p13b_cp95, eps1 * sw_p13b_cp95)
        # Interval-robust conservative witness: s_w in [sw_p13b_cp95, 1.0] => p0 = eps0 * 1.0, p1 = eps1 * sw_p13b_cp95
        q_w_cp_robust, k_w_cp_robust, fp_w_cp_robust, det_w_cp_robust = exact_min_q_two_sided(
            eps0 * 1.0, eps1 * sw_p13b_cp95
        )
        # Fixed-rate noisy scalar comparators
        q_sc_ref, k_sc_ref, _, _ = exact_min_q_two_sided(a_ref + eps0 * (s_ref - a_ref), a_ref + eps1 * (s_ref - a_ref))
        q_sc_neon, _, _, _ = exact_min_q_two_sided(a_p7_neon + eps0 * (1.0 - a_p7_neon), a_p7_neon + eps1 * (1.0 - a_p7_neon))
        q_sc_opus, _, _, _ = exact_min_q_two_sided(a_p7_opus + eps0 * (1.0 - a_p7_opus), a_p7_opus + eps1 * (1.0 - a_p7_opus))

        row = {
            "eps0": eps0,
            "eps1": eps1,
            "q_vanilla_1strike_p8": q_1strike,
            "vanilla_1strike_fr_at_eps0": round(fr_1strike_at_eps0, 6),
            "q_wit_p8": q_w_p8,
            "k_wit_p8": k_w_p8,
            "fp_wit_p8": round(fp_w_p8, 6),
            "det_wit_p8": round(det_w_p8, 6),
            "it_lb_wit_p8": round(lean_it_lower_bound(eps0 * sw_p8_pt, eps1 * sw_p8_pt), 2),
            "q_wit_p13b_cp95_fixed": q_w_cp_fixed,
            "k_wit_p13b_cp95_fixed": k_w_cp_fixed,
            "q_wit_p13b_cp95_robust": q_w_cp_robust,
            "k_wit_p13b_cp95_robust": k_w_cp_robust,
            "fp_wit_p13b_cp95_robust_at_sw1": round(fp_w_cp_robust, 6),
            "det_wit_p13b_cp95_robust_at_slo": round(det_w_cp_robust, 6),
            "q_scalar_ref": q_sc_ref,
            "k_scalar_ref": k_sc_ref,
            "it_lb_scalar_ref": round(lean_it_lower_bound(a_ref + eps0 * (s_ref - a_ref), a_ref + eps1 * (s_ref - a_ref)), 2),
            "q_scalar_p7_neon": q_sc_neon,
            "q_scalar_p7_opus": q_sc_opus,
            "ratio_ref_over_wit_p8": round(q_sc_ref / q_w_p8, 2),
            "ratio_ref_over_wit_cp95_robust": round(q_sc_ref / q_w_cp_robust, 2),
            "ratio_neon_over_wit_p8": round(q_sc_neon / q_w_p8, 2),
            "ratio_opus_over_wit_p8": round(q_sc_opus / q_w_p8, 2),
            "wall_ratio_ref_over_wit_p8_p10med": round(q_sc_ref / (q_w_p8 * w_wall_p10), 2),
        }
        tolerant_rows.append(row)

    with (RESULTS_DIR / "tolerant_grid.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(tolerant_rows[0].keys()))
        w.writeheader()
        w.writerows(tolerant_rows)

    # --- Part C: Separate One-Sided 95% Certified Distance Bounds (Exact Clopper-Pearson) ---
    q_cert = 300
    k_values = [0, 1, 2, 5, 10, 15]
    dist_rows = []
    for k in k_values:
        eps_lo_any_sw = cp_one_sided_lower(k, q_cert, DELTA)
        p_hi = cp_one_sided_upper(k, q_cert, DELTA)
        dist_rows.append({
            "q": q_cert,
            "k_witness": k,
            "obs_rate": round(k / q_cert, 6),
            "eps_lo_95_sens_free": round(eps_lo_any_sw, 6),
            "eps_hi_95_sw100": round(min(1.0, p_hi / 1.0), 6),
            "eps_hi_95_sw958": round(min(1.0, p_hi / sw_p8_pt), 6),
            "eps_hi_95_sw794_cp95": round(min(1.0, p_hi / sw_p13b_cp95), 6),
        })

    with (RESULTS_DIR / "distance_certs.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dist_rows[0].keys()))
        w.writeheader()
        w.writerows(dist_rows)

    # Seeded Monte Carlo verification of separate one-sided 95% coverage (strictly <= DELTA = 0.05)
    rng = np.random.default_rng(SEED)
    mc_draws = 10000
    mc_checks = []
    for true_eps, true_sw, s_lo_assumed in [
        (0.005, sw_p8_pt, sw_p13b_cp95),
        (0.01, sw_p8_pt, sw_p8_pt),
        (0.02, 0.85, sw_p13b_cp95),
        (0.05, 0.50, 0.50),
    ]:
        ks = rng.binomial(q_cert, true_eps * true_sw, size=mc_draws)
        lo_vals = np.array([cp_one_sided_lower(int(k), q_cert, DELTA) for k in ks])
        hi_vals = np.array([min(1.0, cp_one_sided_upper(int(k), q_cert, DELTA) / s_lo_assumed) for k in ks])
        lo_err = float(np.mean(lo_vals > true_eps))
        hi_err = float(np.mean(hi_vals < true_eps))
        mc_checks.append({
            "true_eps": true_eps,
            "true_sw": round(true_sw, 6),
            "s_lo_assumed": round(s_lo_assumed, 6),
            "mc_draws": mc_draws,
            "lower_cert_err": round(lo_err, 5),
            "upper_cert_err": round(hi_err, 5),
            "pass_both_le_delta": bool(lo_err <= DELTA and hi_err <= DELTA),
        })

    # --- Part D: Descriptive Consistency != Soundness Diagnostic on Frozen Exp 17 P7 Receipts ---
    consistency_diag = {}
    for model_key in ("gemini4_neon_med", "gpt6_astra"):
        m = s17["models"][model_key]
        hist = {int(k): int(v) for k, v in m["clean_flag_count_hist"].items()}
        n_clean = int(m["n_clean"])
        n_unanim_clean_ok = hist.get(0, 0)
        n_unanim_clean_fp = hist.get(5, 0)
        n_unanim_total = n_unanim_clean_ok + n_unanim_clean_fp
        consistency_diag[model_key] = {
            "n_clean": n_clean,
            "n_repeats": int(s17["repeats"]),
            "unanimous_5of5_correct_clean": n_unanim_clean_ok,
            "unanimous_5of5_wrong_fp": n_unanim_clean_fp,
            "unanimous_5of5_total": n_unanim_total,
            "unanimous_self_consistency_rate": round(n_unanim_total / n_clean, 4),
            "wrong_share_among_unanimous_clean": round(n_unanim_clean_fp / n_unanim_total, 4),
            "clean_within_item_icc": float(m["clean_within_item_icc"]),
            "pooled_r1_clean_fpr": float(m["pooled_r1_clean_fpr"]),
        }

    # --- Protocol-Aligned Gates ---
    h20a = lean_tol["outcome"] == "passed" and len(lean_tol["declarations"]) == 12
    h20b_fixed = all(
        r["vanilla_1strike_fr_at_eps0"] > DELTA
        and r["q_wit_p8"] < r["q_scalar_ref"] < r["q_scalar_p7_neon"] < r["q_scalar_p7_opus"]
        and r["q_wit_p13b_cp95_fixed"] < r["q_scalar_ref"]
        for r in tolerant_rows
    )
    n_robust_beats_ref = sum(1 for r in tolerant_rows if r["q_wit_p13b_cp95_robust"] < r["q_scalar_ref"])
    n_robust_beats_p7 = sum(1 for r in tolerant_rows if r["q_wit_p13b_cp95_robust"] < r["q_scalar_p7_neon"])
    h20c = all(c["pass_both_le_delta"] for c in mc_checks)
    h20d = (
        consistency_diag["gemini4_neon_med"]["unanimous_5of5_wrong_fp"] > 0
        and consistency_diag["gpt6_astra"]["unanimous_5of5_wrong_fp"] > 0
    )

    summary = {
        "seed": SEED,
        "delta": DELTA,
        "study_type": "deterministic_retrospective_analysis",
        "lean_module_14": {
            "file": lean_tol["file"],
            "toolchain": lean_tol["toolchain"],
            "declarations_count": len(lean_tol["declarations"]),
            "outcome": lean_tol["outcome"],
        },
        "calibrated_inputs": {
            "sw_p8_pt": round(sw_p8_pt, 6),
            "sw_p13b_cp95": round(sw_p13b_cp95, 6),
            "sw_p12_cp95": round(sw_p12_cp95, 6),
            "w_wall_p10_median": w_wall_p10,
            "a_p7_neon": a_p7_neon,
            "a_p7_opus": round(a_p7_opus, 6),
            "a_ref": a_ref,
            "s_ref": s_ref,
        },
        "tolerant_grid": tolerant_rows,
        "tolerant_grid_extrema": {
            "min_vanilla_1strike_fr_at_eps0": min(r["vanilla_1strike_fr_at_eps0"] for r in tolerant_rows),
            "max_vanilla_1strike_fr_at_eps0": max(r["vanilla_1strike_fr_at_eps0"] for r in tolerant_rows),
            "robust_cp95_beats_fixed_ref_cells": f"{n_robust_beats_ref}/{len(tolerant_rows)}",
            "robust_cp95_beats_p7_neon_cells": f"{n_robust_beats_p7}/{len(tolerant_rows)}",
        },
        "distance_certs_q300": dist_rows,
        "distance_certs_mc_validation": mc_checks,
        "p7_consistency_vs_soundness": consistency_diag,
        "gates": {
            "H20a_lean_tolerant_module": "SUPPORTED" if h20a else "NOT_SUPPORTED",
            "H20b_fixed_rate_tolerant_separation": "SUPPORTED" if h20b_fixed else "NOT_SUPPORTED",
            "H20b_interval_robust_beats_ref_all7": "NOT_SUPPORTED" if n_robust_beats_ref < len(tolerant_rows) else "SUPPORTED",
            "H20c_distance_cert_mc_coverage": "SUPPORTED" if h20c else "NOT_SUPPORTED",
            "H20d_consistency_ne_soundness_p7_descriptive": "SUPPORTED" if h20d else "NOT_SUPPORTED",
        },
    }
    (RESULTS_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

    # --- Plot: 3-panel publication figure with ax.grid(True) on every subplot ---
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 3.9))

    # Panel A: Tolerant auditing exact global-minimum query budgets across eps0 for eps1 = 1%
    ax = axes[0]
    eps0_sweep = [0.0, 0.0005, 0.001, 0.002, 0.003, 0.004, 0.005]
    eps1_fixed = 0.01
    q_wit_curve = [exact_min_q_two_sided(e0 * sw_p8_pt, eps1_fixed * sw_p8_pt)[0] for e0 in eps0_sweep]
    q_wcp_rob_curve = [exact_min_q_two_sided(e0 * 1.0, eps1_fixed * sw_p13b_cp95)[0] for e0 in eps0_sweep]
    q_ref_curve = [exact_min_q_two_sided(a_ref + e0 * (s_ref - a_ref), a_ref + eps1_fixed * (s_ref - a_ref))[0] for e0 in eps0_sweep]
    q_neo_curve = [exact_min_q_two_sided(a_p7_neon + e0 * (1.0 - a_p7_neon), a_p7_neon + eps1_fixed * (1.0 - a_p7_neon))[0] for e0 in eps0_sweep]

    x_pct = [100.0 * e0 for e0 in eps0_sweep]
    ax.semilogy(x_pct, q_neo_curve, "o-", color="#c0392b", lw=2.0, label="P7 Neon scalar ($\\alpha=25\\%$)")
    ax.semilogy(x_pct, q_ref_curve, "s--", color="#e67e22", lw=2.0, label="Ref. scalar ($\\alpha=5\\%, s=80\\%$)")
    ax.semilogy(x_pct, q_wcp_rob_curve, "^-", color="#2980b9", lw=2.0, label="Witness robust $s_w \\in [79.4\\%,100\\%]$")
    ax.semilogy(x_pct, q_wit_curve, "D-", color="#1e8449", lw=2.2, label="Witness P8 ($s_w=95.8\\%$)")
    ax.set_xlabel("Baseline defect tolerance $\\varepsilon_0$ (%) [at $\\varepsilon_1 = 1\\%$]")
    ax.set_ylabel("Exact min 95%/5% queries $q$ (log)")
    ax.set_title("(A) Tolerant Auditing ($\\varepsilon_0$ vs. $\\varepsilon_1=1\\%$)")
    ax.grid(True, which="both", alpha=0.35)
    ax.legend(fontsize=6.9, loc="lower right")

    # Panel B: Separate One-Sided 95% Clopper-Pearson Distance Bounds at q = 300
    ax = axes[1]
    ks_plot = np.arange(0, 16)
    lo_curve = [100.0 * cp_one_sided_lower(int(k), q_cert, DELTA) for k in ks_plot]
    hi_p8 = [100.0 * min(1.0, cp_one_sided_upper(int(k), q_cert, DELTA) / sw_p8_pt) for k in ks_plot]
    hi_cp = [100.0 * min(1.0, cp_one_sided_upper(int(k), q_cert, DELTA) / sw_p13b_cp95) for k in ks_plot]
    obs_curve = [100.0 * k / q_cert for k in ks_plot]
    ax.fill_between(ks_plot, lo_curve, hi_p8, color="#2ecc71", alpha=0.18, label="Between 1-sided 95% CP bounds")
    ax.plot(ks_plot, hi_cp, "--", color="#2980b9", lw=1.7, label="1-sided 95% upper ($s_{\\mathrm{lo}}=79.4\\%$)")
    ax.plot(ks_plot, hi_p8, "-", color="#1e8449", lw=2.0, label="1-sided 95% upper ($s_w=95.8\\%$)")
    ax.plot(ks_plot, obs_curve, ":", color="#34495e", lw=1.4, label="Observed $k/q$")
    ax.plot(ks_plot, lo_curve, "-", color="#8e44ad", lw=2.0, label="1-sided 95% lower (sens.-free)")
    ax.set_xlabel("Observed verified witnesses $k$ (out of $q = 300$)")
    ax.set_ylabel("Certified true defect rate $\\varepsilon$ (%)")
    ax.set_title("(B) Separate 1-Sided 95% CP Distance Bounds")
    ax.grid(True, alpha=0.35)
    ax.legend(fontsize=6.8, loc="upper left")

    # Panel C: Judge Self-Consistency != Ground-Truth Accuracy on Frozen P7 r=5 (n=24 clean)
    ax = axes[2]
    models = ["Gemini 4\nNeon Med", "GPT-6\nAstra"]
    ok_unanim = [consistency_diag["gemini4_neon_med"]["unanimous_5of5_correct_clean"] / 24 * 100,
                 consistency_diag["gpt6_astra"]["unanimous_5of5_correct_clean"] / 24 * 100]
    fp_unanim = [consistency_diag["gemini4_neon_med"]["unanimous_5of5_wrong_fp"] / 24 * 100,
                 consistency_diag["gpt6_astra"]["unanimous_5of5_wrong_fp"] / 24 * 100]
    inconsist = [100.0 - ok_unanim[i] - fp_unanim[i] for i in range(2)]
    x = np.arange(len(models))
    w = 0.52
    ax.bar(x, ok_unanim, w, color="#27ae60", label="5/5 Unanimous Correct (Clean)")
    ax.bar(x, fp_unanim, w, bottom=ok_unanim, color="#c0392b", label="5/5 Unanimous WRONG (FP)")
    ax.bar(x, inconsist, w, bottom=[ok_unanim[i] + fp_unanim[i] for i in range(2)], color="#bdc3c7", label="Non-unanimous (1\u20134 / 5)")
    for i in range(2):
        ax.text(x[i], 102.0, f"{ok_unanim[i]+fp_unanim[i]:.1f}% unan.\n({fp_unanim[i]:.1f}% FP)",
                ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(models)
    ax.set_ylim(0, 122)
    ax.set_ylabel("Share of 24 clean P7 specs (%)")
    ax.set_title("(C) Self-Consistency $\\neq$ Soundness (Exp 17)")
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=7.0, loc="lower left")

    fig.tight_layout()
    out_pdf = RESULTS_DIR / "exp20_tolerant_and_consistency.pdf"
    fig.savefig(out_pdf, bbox_inches="tight")
    if PAPER_FIG_DIR.exists():
        fig.savefig(PAPER_FIG_DIR / "exp20_tolerant_and_consistency.pdf", bbox_inches="tight")
    plt.close(fig)

    print(json.dumps(summary["gates"], indent=2))
    for row in tolerant_rows[:4]:
        print(
            f"eps=({row['eps0']:.3%},{row['eps1']:.3%}): "
            f"wit_p8={row['q_wit_p8']}(k={row['k_wit_p8']}), "
            f"wit_rob={row['q_wit_p13b_cp95_robust']}(k={row['k_wit_p13b_cp95_robust']}), "
            f"ref={row['q_scalar_ref']}, neon={row['q_scalar_p7_neon']}, opus={row['q_scalar_p7_opus']} | "
            f"ratios={row['ratio_ref_over_wit_p8']}x / {row['wall_ratio_ref_over_wit_p8_p10med']}x(wall) / "
            f"{row['ratio_neon_over_wit_p8']}x(neon) / {row['ratio_opus_over_wit_p8']}x(opus)"
        )


if __name__ == "__main__":
    main()
