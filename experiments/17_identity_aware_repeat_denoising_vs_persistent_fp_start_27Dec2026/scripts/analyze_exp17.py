#!/usr/bin/env python3
"""Analyze Experiment 17: Identity-Aware Repeat Denoising vs. Persistent Clean FP."""
from __future__ import annotations

from fractions import Fraction
import json
import math
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42
import numpy as np
from scipy.stats import beta as beta_dist, binom

EXP17_DIR = Path(__file__).resolve().parents[1]
RES_DIR = EXP17_DIR / "results"
SEED = 20261227


def cp95_upper(k: int, n: int) -> float:
    return 1.0 if (n == 0 or k >= n) else float(beta_dist.ppf(0.95, k + 1, n - k))


def exact_binomial_two_sided_m(alpha: float, sens: float, eps: float = 0.01, max_m: int = 200000) -> int | None:
    """Exact minimum m in [1, max_m] via exhaustive ascending vectorized scan
    (handling discrete threshold non-monotonicity; never assuming failure at max_m
    implies infeasibility) clearing F(m,k;alpha) <= 0.05 and D(m,k;alpha+eps*(sens-alpha)) >= 0.95."""
    p0 = alpha
    p1 = alpha + eps * (sens - alpha)
    if p1 <= p0 + 1e-12:
        return None
    if p0 <= 1e-12:
        p1_exact = Fraction(str(alpha)) + Fraction(str(eps)) * (Fraction(str(sens)) - Fraction(str(alpha)))
        if p1_exact <= 0:
            return None
        if p1_exact >= Fraction(19, 20):
            return 1 if 1 <= max_m else None
        q_exact = 1 - p1_exact
        m0 = max(1, int(math.floor(math.log(0.05) / math.log(float(q_exact)))))
        while m0 > 1 and q_exact ** (m0 - 1) <= Fraction(1, 20):
            m0 -= 1
        while q_exact ** m0 > Fraction(1, 20):
            m0 += 1
            if m0 > max_m:
                return None
        return m0 if m0 <= max_m else None

    chunk = 10000
    for start in range(1, max_m + 1, chunk):
        end = min(max_m, start + chunk - 1)
        ms = np.arange(start, end + 1, dtype=np.int64)
        ks = binom.ppf(0.95, ms, p0).astype(np.int64) + 1
        while True:
            dec = (ks > 0) & (binom.sf(ks - 2, ms, p0) <= 0.05)
            if not np.any(dec):
                break
            ks[dec] -= 1
        while True:
            inc = binom.sf(ks - 1, ms, p0) > 0.05
            if not np.any(inc):
                break
            ks[inc] += 1
        ok = (ks <= ms) & (binom.sf(ks - 1, ms, p1) >= 0.95)
        if np.any(ok):
            return int(ms[int(np.argmax(ok))])
    return None


def one_way_icc(mat: np.ndarray) -> float:
    """One-way random-effects ICC(1,1) across K repeats for N items (shape N x K)."""
    n, k = mat.shape
    if n <= 1 or k <= 1:
        return 0.0
    grand = float(np.mean(mat))
    item_means = np.mean(mat, axis=1)
    ss_between = float(k * np.sum((item_means - grand) ** 2))
    ss_within = float(np.sum((mat - item_means[:, None]) ** 2))
    ms_b = ss_between / (n - 1)
    ms_w = ss_within / (n * (k - 1))
    denom = ms_b + (k - 1) * ms_w
    if denom <= 1e-15:
        return 1.0 if float(np.var(item_means)) == 0.0 and grand in (0.0, 1.0) else 0.0
    return (ms_b - ms_w) / denom


def load_model_matrix(path: Path) -> tuple[dict[str, list[int]], dict[str, list[int]], dict[str, str], list[float]]:
    by_item: dict[str, dict[int, int]] = {}
    y_by_item: dict[str, int] = {}
    task_by_item: dict[str, str] = {}
    times: list[float] = []
    for ln in path.read_text().splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        if r.get("status") != "ok" or r.get("flagged_defective") is None:
            continue
        iid = r["item_id"]
        rep = int(r["rep"])
        by_item.setdefault(iid, {})[rep] = int(bool(r["flagged_defective"]))
        y_by_item[iid] = int(r["y"])
        task_by_item[iid] = r["task_id"]
        if r.get("meta", {}).get("elapsed_s") is not None:
            times.append(float(r["meta"]["elapsed_s"]))
    clean = {}
    defective = {}
    for iid, reps in sorted(by_item.items()):
        assert sorted(reps.keys()) == [1, 2, 3, 4, 5], f"Incomplete reps for {iid}: {reps.keys()}"
        vec = [reps[k] for k in range(1, 6)]
        if y_by_item[iid] == 1:
            clean[iid] = vec
        else:
            defective[iid] = vec
    assert len(clean) == 24 and len(defective) == 24
    return clean, defective, task_by_item, times


def analyze_model(model_key: str, rng: np.random.Generator) -> dict[str, Any]:
    clean, defective, task_by_item, times = load_model_matrix(RES_DIR / f"repeats17_{model_key}.jsonl")
    c_ids = sorted(clean.keys())
    d_ids = sorted(defective.keys())
    c_mat = np.array([clean[i] for i in c_ids], dtype=float)
    d_mat = np.array([defective[i] for i in d_ids], dtype=float)

    # Pooled single-call rates across all 24*5=120 calls
    a1 = float(np.mean(c_mat))
    s1 = float(np.mean(d_mat))

    # Empirical r-of-r unanimity and majority on prefix 1..r across r=1..5
    by_r: dict[str, Any] = {}
    for r in range(1, 6):
        c_sub = c_mat[:, :r]
        d_sub = d_mat[:, :r]
        c_unan = np.all(c_sub == 1, axis=1)
        d_unan = np.all(d_sub == 1, axis=1)
        c_maj = (np.sum(c_sub, axis=1) > (r / 2.0))
        d_maj = (np.sum(d_sub, axis=1) > (r / 2.0))

        a_unan = float(np.mean(c_unan))
        s_unan = float(np.mean(d_unan))
        a_maj = float(np.mean(c_maj))
        s_maj = float(np.mean(d_maj))

        # Idealized independent repeat predictions from pooled a1, s1
        a_indep_unan = a1 ** r
        s_indep_unan = s1 ** r
        k_maj = (r // 2) + 1
        a_indep_maj = float(binom.sf(k_maj - 1, r, a1))
        s_indep_maj = float(binom.sf(k_maj - 1, r, s1))

        # Exact binomial total calls q_tot = r * m at eps=1%
        m_emp_unan = exact_binomial_two_sided_m(a_unan, s_unan, eps=0.01)
        m_emp_maj = exact_binomial_two_sided_m(a_maj, s_maj, eps=0.01)
        m_indep_unan = exact_binomial_two_sided_m(a_indep_unan, s_indep_unan, eps=0.01)

        by_r[f"r{r}"] = {
            "r": r,
            "clean_unan_count": int(np.sum(c_unan)),
            "clean_unan_fpr": round(a_unan, 4),
            "def_unan_count": int(np.sum(d_unan)),
            "def_unan_sens": round(s_unan, 4),
            "clean_maj_count": int(np.sum(c_maj)),
            "clean_maj_fpr": round(a_maj, 4),
            "def_maj_count": int(np.sum(d_maj)),
            "def_maj_sens": round(s_maj, 4),
            "indep_unan_fpr": round(a_indep_unan, 6),
            "indep_unan_sens": round(s_indep_unan, 4),
            "indep_maj_fpr": round(a_indep_maj, 6),
            "indep_maj_sens": round(s_indep_maj, 4),
            "q_tot_emp_unan_eps1": (r * m_emp_unan) if m_emp_unan is not None else None,
            "q_tot_emp_maj_eps1": (r * m_emp_maj) if m_emp_maj is not None else None,
            "q_tot_indep_unan_eps1": (r * m_indep_unan) if m_indep_unan is not None else None,
        }

    # Persistent clean-FP floor (5/5 repeats flag) + 2,000-draw 24-task bootstrap CI
    c_sums = np.sum(c_mat, axis=1).astype(int)
    hist_clean = {str(k): int(np.sum(c_sums == k)) for k in range(6)}
    pers_vec = (c_sums == 5).astype(float)
    alpha_pers = float(np.mean(pers_vec))
    boot_pers = []
    for _ in range(2000):
        idx = rng.integers(0, 24, size=24)
        boot_pers.append(float(np.mean(pers_vec[idx])))
    icc_clean = one_way_icc(c_mat)

    return {
        "n_clean": 24,
        "n_defective": 24,
        "n_calls": 240,
        "mean_call_s": round(float(np.mean(times)), 3),
        "pooled_r1_clean_fpr": round(a1, 4),
        "pooled_r1_def_sens": round(s1, 4),
        "persistent_5of5_count": int(np.sum(pers_vec)),
        "persistent_5of5_fpr": round(alpha_pers, 4),
        "persistent_5of5_boot_95ci": [round(float(np.percentile(boot_pers, 2.5)), 4), round(float(np.percentile(boot_pers, 97.5)), 4)],
        "clean_within_item_icc": round(icc_clean, 4),
        "clean_flag_count_hist": hist_clean,
        "by_r": by_r,
    }


def make_figure(summary: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 3.85))
    rs = [1, 2, 3, 4, 5]

    # Panel A: Clean FPR vs Repeat Count r (Empirical Unanimity vs Idealized Independent a1^r)
    ax = axes[0]
    g = summary["models"]["gemini4_neon_med"]
    c = summary["models"]["gpt6_astra"]
    ax.plot(rs, [100 * g["by_r"][f"r{r}"]["clean_unan_fpr"] for r in rs], "o-", color="#1f77b4", lw=2.2, label="Gemini 4 Emp. Unan.")
    ax.plot(rs, [100 * g["by_r"][f"r{r}"]["indep_unan_fpr"] for r in rs], "o:", color="#1f77b4", lw=1.6, alpha=0.7, label="Gemini 4 Indep. ($\\hat{\\alpha}_1^r$)")
    ax.plot(rs, [100 * c["by_r"][f"r{r}"]["clean_unan_fpr"] for r in rs], "s-", color="#d62728", lw=2.2, label="GPT-6 Astra Emp. Unan.")
    ax.plot(rs, [100 * c["by_r"][f"r{r}"]["indep_unan_fpr"] for r in rs], "s:", color="#d62728", lw=1.6, alpha=0.7, label="GPT-6 Astra Indep. ($\\hat{\\alpha}_1^r$)")
    ax.axhline(0.0, color="#2ca02c", ls="--", lw=1.5, label="P8 Lean Witness (0/24)")
    ax.set_xticks(rs)
    ax.set_xlabel("Repeats per Item ($r$)")
    ax.set_ylabel("Clean FPR (%)")
    ax.set_ylim(-4, 105)
    ax.set_title("(A) Empirical vs. Independent $r$-Unanimity FPR")
    ax.grid(True, alpha=0.35)
    ax.legend(fontsize=6.8, loc="center left", framealpha=0.92)

    # Panel B: Per-Item Clean Flag Count Distribution (0/5 .. 5/5 across 24 clean items)
    ax2 = axes[1]
    bins = np.arange(6)
    w = 0.36
    gh = [g["clean_flag_count_hist"][str(k)] for k in range(6)]
    ch = [c["clean_flag_count_hist"][str(k)] for k in range(6)]
    ax2.bar(bins - w / 2, gh, width=w, color="#1f77b4", label="Gemini 4")
    ax2.bar(bins + w / 2, ch, width=w, color="#d62728", label="GPT-6 Astra")
    ax2.set_xticks(bins)
    ax2.set_xticklabels([f"{k}/5" for k in range(6)])
    ax2.set_xlabel("Flags Across 5 Fresh Calls (24 Clean Specs)")
    ax2.set_ylabel("Number of Clean Specifications")
    ax2.set_ylim(0, max(max(gh), max(ch)) + 4)
    ax2.set_title("(B) Bimodal 5-Repeat Clean Flag Counts")
    ax2.grid(True, alpha=0.35)
    ax2.legend(fontsize=7.6, loc="upper center")

    # Panel C: Exact with-replacement binomial total judge calls q_tot = r * m at eps=1% (log scale)
    ax3 = axes[2]
    g_ind = g["by_r"]["r5"]["q_tot_indep_unan_eps1"]
    g_r1 = g["by_r"]["r1"]["q_tot_emp_unan_eps1"]
    g_r5 = g["by_r"]["r5"]["q_tot_emp_unan_eps1"]
    c_r5 = c["by_r"]["r5"]["q_tot_emp_unan_eps1"]
    raw_vals = [342, g_ind, g_r1, g_r5, c_r5]
    cap_val = 1000000
    vals = [v if v is not None else cap_val for v in raw_vals]
    lbls = ["P8 Lean\nWitness", "G4 Indep.\n(r=5 pred.)", "G4 Emp.\n(r=1)", "G4 Emp.\n(r=5 unan.)", "Astra Emp.\n(r=5 unan.)"]
    cols = ["#2ca02c", "#7f7f7f", "#4c78a8", "#1f77b4", "#d62728"]
    bx = np.arange(len(vals))
    bars = ax3.bar(bx, vals, width=0.56, color=cols, alpha=0.9)
    for i, rv in enumerate(raw_vals):
        if rv is None:
            bars[i].set_hatch("//")
            bars[i].set_edgecolor("black")
    ax3.set_yscale("log")
    ax3.set_ylim(100, cap_val * 5.0)
    for i, (rv, v) in enumerate(zip(raw_vals, vals)):
        txt = f"{rv:,}" if rv is not None else ">1M\n(Infeas.)"
        ax3.text(i, v * 1.18, txt, ha="center", va="bottom", fontsize=7.0, fontweight="bold")
    ax3.set_xticks(bx)
    ax3.set_xticklabels(lbls, fontsize=7.2)
    ax3.set_ylabel("With-Repl. Binomial Calls $q_{\\mathrm{tot}} = r \\cdot m$ (log)")
    ax3.set_title("(C) Exact $\\varepsilon=1\\%$ Binomial Model Calls")
    ax3.grid(True, which="both", alpha=0.35)

    fig.tight_layout()
    fig.subplots_adjust(wspace=0.32)
    fig.savefig(RES_DIR / "exp17_identity_aware_repeats.pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    rng = np.random.default_rng(SEED)
    models_out = {}
    for m in ("gemini4_neon_med", "gpt6_astra"):
        models_out[m] = analyze_model(m, rng)

    summary = {
        "seed": SEED,
        "panel": "P7_TTJ79_balanced48",
        "repeats": 5,
        "n_tasks": 24,
        "models": models_out,
        "p8_dual_witness_same_24_tasks": {
            "clean_fp": "0/24",
            "q_wr_eps1_cp95": 342,
            "q_wr_eps1_cp95_matched_wp": 393,
            "matched_wp_note": "Opus 22/24 on exact same 24 wrong_prog_incomplete items -> CP95 s_lo=0.7602 -> 393 with-replacement calls (281.0x vs Gemini 4 r=5 110,435); pooled P8 46/48 -> 342 (322.9x).",
        },
    }
    (RES_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    make_figure(summary)

    def fmt_q(val: int | None) -> str:
        return f"{val:,}" if val is not None else "Infeas. (>200k items)"

    g = models_out["gemini4_neon_med"]
    c = models_out["gpt6_astra"]
    md = [
        "# Experiment 17 Results — Identity-Aware Repeat Denoising vs. Persistent Clean FP (`P7`, `24` Tasks, `r = 5`)",
        "",
        f"- **Date:** 12-27-2026 | **Seed:** `{SEED}` | **Spend:** `$0.00` (`480` blinded fresh-session calls across 2 frontier families)",
        f"- **Gemini 4 Neon Medium:** Pooled single-call clean FPR `{100*g['pooled_r1_clean_fpr']:.1f}%` (sens `{100*g['pooled_r1_def_sens']:.1f}%`); homogeneous independent `r=5` unanimity predicts `{100*g['by_r']['r5']['indep_unan_fpr']:.3f}%`, yet empirical **`5/5` clean-FP rate is `{g['persistent_5of5_count']}/24` (`{100*g['persistent_5of5_fpr']:.1f}%`, 24-task boot 95% CI `[{100*g['persistent_5of5_boot_95ci'][0]:.1f}%, {100*g['persistent_5of5_boot_95ci'][1]:.1f}%]`)**, with within-item clean ICC **`{g['clean_within_item_icc']:.3f}`**.",
        f"- **GPT-6 Astra:** Pooled single-call clean FPR `{100*c['pooled_r1_clean_fpr']:.1f}%` (sens `{100*c['pooled_r1_def_sens']:.1f}%`); homogeneous independent `r=5` unanimity predicts `{100*c['by_r']['r5']['indep_unan_fpr']:.2f}%`, yet empirical **`5/5` clean-FP rate is `{c['persistent_5of5_count']}/24` (`{100*c['persistent_5of5_fpr']:.1f}%`, 24-task boot 95% CI `[{100*c['persistent_5of5_boot_95ci'][0]:.1f}%, {100*c['persistent_5of5_boot_95ci'][1]:.1f}%]`)**, with within-item clean ICC **`{c['clean_within_item_icc']:.3f}`**.",
        f"- **Note on budgets, theory & persistence:** Under homogeneous independent repeats (`0 < \\alpha < \\tilde{{s}} \\le 1`), $(\\tilde{{s}}/\\alpha)^r \\ge 200/\\varepsilon$ is sufficient for simultaneous 95%/5% feasibility (`identity_aware_indep_joint_95` with $k=\\lceil 1/(\\varepsilon \\tilde{{s}}^r)\\rceil, m=5k$), analytically yielding $O(\\varepsilon^{{-(1+\\gamma)}}\\log(1/\\varepsilon))$ calls with $\\gamma = \\log(1/\\tilde{{s}})/\\log(\\tilde{{s}}/\\alpha)$ ($O((1/\\varepsilon)\\log(1/\\varepsilon))$ at $\\tilde{{s}}=1$). Empirical total-call budgets $q_{{\\mathrm{{tot}}}} = r \\cdot m$ are exact with-replacement binomial model budgets at $\\varepsilon = 1\\%$ (exceeding $N=10{{,}}000$, i.e., non-sublinear on a 10k fleet) compared against `P8` with-replacement CP95 (`342` pooled `46/48`, `322.9x`; `393` matched wrong-program `22/24`, `281.0x`). Five repeats falsify homogeneous independent repeats ($\\hat{{\\alpha}}_1^5 = 0.032\\%$) over the $r=5$ horizon rather than proving an exact $p_i = 1$ limit as $r \\to \\infty$.",
        "",
        "| Model | Rule | Clean FPR (Emp.) | Clean FPR (Indep. Pred.) | Def. Sens. | With-Repl. $q_{\\mathrm{tot}} = r \\cdot m$ ($\\varepsilon=1\\%$) |",
        "| :--- | :--- | ---: | ---: | ---: | ---: |",
        f"| Gemini 4 | `r=1` single call | {g['by_r']['r1']['clean_unan_count']}/24 ({100*g['by_r']['r1']['clean_unan_fpr']:.1f}%) | {100*g['pooled_r1_clean_fpr']:.1f}% | {g['by_r']['r1']['def_unan_count']}/24 ({100*g['by_r']['r1']['def_unan_sens']:.1f}%) | {fmt_q(g['by_r']['r1']['q_tot_emp_unan_eps1'])} |",
        f"| Gemini 4 | `r=3` majority | {g['by_r']['r3']['clean_maj_count']}/24 ({100*g['by_r']['r3']['clean_maj_fpr']:.1f}%) | {100*g['by_r']['r3']['indep_maj_fpr']:.2f}% | {g['by_r']['r3']['def_maj_count']}/24 ({100*g['by_r']['r3']['def_maj_sens']:.1f}%) | {fmt_q(g['by_r']['r3']['q_tot_emp_maj_eps1'])} |",
        f"| Gemini 4 | `r=5` unanimity | {g['by_r']['r5']['clean_unan_count']}/24 ({100*g['by_r']['r5']['clean_unan_fpr']:.1f}%) | {100*g['by_r']['r5']['indep_unan_fpr']:.3f}% | {g['by_r']['r5']['def_unan_count']}/24 ({100*g['by_r']['r5']['def_unan_sens']:.1f}%) | {fmt_q(g['by_r']['r5']['q_tot_emp_unan_eps1'])} |",
        f"| GPT-6 Astra | `r=1` single call | {c['by_r']['r1']['clean_unan_count']}/24 ({100*c['by_r']['r1']['clean_unan_fpr']:.1f}%) | {100*c['pooled_r1_clean_fpr']:.1f}% | {c['by_r']['r1']['def_unan_count']}/24 ({100*c['by_r']['r1']['def_unan_sens']:.1f}%) | {fmt_q(c['by_r']['r1']['q_tot_emp_unan_eps1'])} |",
        f"| GPT-6 Astra | `r=3` majority | {c['by_r']['r3']['clean_maj_count']}/24 ({100*c['by_r']['r3']['clean_maj_fpr']:.1f}%) | {100*c['by_r']['r3']['indep_maj_fpr']:.2f}% | {c['by_r']['r3']['def_maj_count']}/24 ({100*c['by_r']['r3']['def_maj_sens']:.1f}%) | {fmt_q(c['by_r']['r3']['q_tot_emp_maj_eps1'])} |",
        f"| GPT-6 Astra | `r=5` unanimity | {c['by_r']['r5']['clean_unan_count']}/24 ({100*c['by_r']['r5']['clean_unan_fpr']:.1f}%) | {100*c['by_r']['r5']['indep_unan_fpr']:.2f}% | {c['by_r']['r5']['def_unan_count']}/24 ({100*c['by_r']['r5']['def_unan_sens']:.1f}%) | {fmt_q(c['by_r']['r5']['q_tot_emp_unan_eps1'])} |",
        "| **P8 Lean Dual-Witness** | **Same 24 tasks (`K=1`)** | **0/24 (0.0%)** | **0.0% ($\\alpha_{\\mathrm{cert}}=0$)** | **95.8%–97.9% (22/24 matched WP)** | **342 (393 matched WP)** |",
    ]
    (EXP17_DIR / "results.md").write_text("\n".join(md) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
