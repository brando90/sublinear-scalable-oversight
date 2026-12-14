#!/usr/bin/env python3
"""Exact rational verification, seeded Monte Carlo simulation, and figure generation
for Experiment 01 (01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026).

Seed: 20261214 (deterministic).
Spend: $0.00 (CPU only).
"""

from __future__ import annotations

import json
import math
import random
from fractions import Fraction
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


def wilson_ci(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    """95% Wilson score confidence interval for binomial proportion k / n."""
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def run_exact_rational_checks() -> dict[str, Any]:
    """Verify all Lean 4 theorems over exact Fraction arithmetic across a thorough grid
    plus boundary and near-tie adversarial cases."""
    requested = 0
    executed = 0
    failed = 0
    invalid = 0
    skipped = 0
    counterexamples: list[dict[str, Any]] = []
    worst_margin_ratio = Fraction(0, 1)

    # 1. Check sublinear_noisy_audit_bound
    N_grid = [1, 2, 10, 100, 1000, 10000]
    D_grid = [1, 10, 100]
    t_grid = [0, 1, 3, 7]

    for N in N_grid:
        B_candidates = sorted({0, 1, max(1, N // 10), max(1, N // 2), N})
        for B in B_candidates:
            if B > N:
                continue
            for D in D_grid:
                s_candidates = sorted({0, 1, max(1, D // 2), (8 * D) // 10, D})
                for s in s_candidates:
                    if s > D:
                        continue
                    for t in t_grid:
                        requested += 1
                        if s * B == 0:
                            # Test blind_spot / zero-defect identity instead
                            miss = Fraction(D * N - s * B, D * N) ** max(1, t)
                            executed += 1
                            if miss != Fraction(1, 1):
                                failed += 1
                                counterexamples.append({"check": "zero_detection", "N": N, "B": B, "D": D, "s": s, "t": t})
                            continue
                        # Exact minimal m (tightest near-tie!) satisfying D * N <= m * (s * B)
                        m_min = math.ceil((D * N) / (s * B))
                        if m_min > 200:
                            # Skip huge-exponent exact Fraction powers (>1000 digits) to keep runtime bounded;
                            # all sublinear regimes (m <= 200, including eps >= 0.05 with s/D >= 0.1) are checked exactly.
                            skipped += 1
                            continue
                        for m in sorted({m_min, m_min + 1}):
                            executed += 1
                            q = t * m
                            lhs_prob = Fraction(D * N - s * B, D * N) ** q
                            rhs_bound = Fraction(1, 2 ** t)
                            if lhs_prob > rhs_bound:
                                failed += 1
                                counterexamples.append(
                                    {
                                        "check": "sublinear_noisy_audit_bound",
                                        "N": N,
                                        "B": B,
                                        "D": D,
                                        "s": s,
                                        "m": m,
                                        "t": t,
                                        "lhs": str(lhs_prob),
                                        "rhs": str(rhs_bound),
                                    }
                                )
                            else:
                                ratio = lhs_prob / rhs_bound if rhs_bound > 0 else Fraction(0, 1)
                                if ratio > worst_margin_ratio:
                                    worst_margin_ratio = ratio

    # 2. Check single_bug_linear_lower_bound (including exact boundary 2*q == N)
    for N in [1, 2, 3, 10, 100, 1000, 10000]:
        q_candidates = sorted({0, 1, N // 4, N // 2})
        for q in q_candidates:
            requested += 1
            if 2 * q > N:
                skipped += 1
                continue
            executed += 1
            # Exact integer cross-multiplication: N^q <= 2 * (N - 1)^q
            if pow(N, q) > 2 * pow(N - 1, q):
                failed += 1
                counterexamples.append(
                    {"check": "single_bug_linear_lower_bound", "N": N, "q": q}
                )

    # 3. Check noisy_judge_strictly_higher_miss
    for N in [10, 1000]:
        for B in [1, N // 10]:
            for D in [10, 100]:
                for s2, s1 in [(0, 1), (D // 2, D), ((5 * D) // 10, (8 * D) // 10)]:
                    if not (s2 < s1 <= D):
                        continue
                    for q in [1, 5, 20]:
                        requested += 1
                        executed += 1
                        p1 = Fraction(D * N - s1 * B, D * N) ** q
                        p2 = Fraction(D * N - s2 * B, D * N) ** q
                        if not (p1 < p2):
                            failed += 1
                            counterexamples.append(
                                {"check": "noisy_judge_strictly_higher_miss", "N": N, "B": B, "D": D, "s1": s1, "s2": s2, "q": q}
                            )

    return {
        "check_type": "exact_fraction_verification",
        "requested": requested,
        "executed": executed,
        "failed": failed,
        "invalid": invalid,
        "skipped": skipped,
        "worst_upper_bound_ratio_lhs_over_rhs": float(worst_margin_ratio),
        "counterexamples": counterexamples[:10],
        "outcome": "passed" if (failed == 0 and invalid == 0 and executed > 0) else "failed",
    }


def simulate_regime(
    rng: random.Random,
    regime: str,
    N: int,
    q: int,
    n_trials: int,
) -> dict[str, Any]:
    """Run deterministic Monte Carlo trials for a given oversight regime."""
    misses = 0

    if regime == "regime_a_ideal":
        # B = N // 10 (eps = 0.10), sensitivity = 1.0, uniform random queries
        B = N // 10
        p_detect = B / N
        for _ in range(n_trials):
            detected = False
            for _ in range(q):
                if rng.random() < p_detect:
                    detected = True
                    break
            if not detected:
                misses += 1
        exact_miss = (1.0 - p_detect) ** q

    elif regime == "regime_a_noisy_80":
        B = N // 10
        p_detect = (B / N) * 0.8
        for _ in range(n_trials):
            detected = False
            for _ in range(q):
                if rng.random() < p_detect:
                    detected = True
                    break
            if not detected:
                misses += 1
        exact_miss = (1.0 - p_detect) ** q

    elif regime == "regime_a_noisy_50":
        B = N // 10
        p_detect = (B / N) * 0.5
        for _ in range(n_trials):
            detected = False
            for _ in range(q):
                if rng.random() < p_detect:
                    detected = True
                    break
            if not detected:
                misses += 1
        exact_miss = (1.0 - p_detect) ** q

    elif regime == "regime_a_blindspot_50":
        # 50% of faulty outputs belong to a judge blind-spot class (s = 0);
        # remaining 50% have eps = 0.10 and s/D = 0.8.
        B = N // 10
        p_detect_visible = (B / N) * 0.8
        for _ in range(n_trials):
            if rng.random() < 0.5:
                # Blind-spot instance: judge cannot detect any defect
                misses += 1
            else:
                detected = False
                for _ in range(q):
                    if rng.random() < p_detect_visible:
                        detected = True
                        break
                if not detected:
                    misses += 1
        exact_miss = 0.5 + 0.5 * ((1.0 - p_detect_visible) ** q)

    elif regime == "regime_a_clustered_contiguous":
        # B = N // 10 defects concentrated in one contiguous block [0, B);
        # auditor inspects one random contiguous window of length q (wrap-around)
        # instead of q i.i.d. uniform indices, with noiseless judge.
        B = N // 10
        for _ in range(n_trials):
            start = rng.randrange(N)
            # Overlap with [0, B) on ring of size N happens iff start < B or start + q > N
            overlaps = (start < B) or (start + q > N)
            if not overlaps:
                misses += 1
        exact_miss = max(0.0, (N - B - q + 1) / N) if q >= 1 else 1.0

    elif regime == "regime_b_single_bug":
        # B = 1 hidden defect, noiseless judge, uniform random queries
        p_detect = 1.0 / N
        for _ in range(n_trials):
            detected = False
            for _ in range(q):
                if rng.random() < p_detect:
                    detected = True
                    break
            if not detected:
                misses += 1
        exact_miss = (1.0 - p_detect) ** q

    elif regime == "regime_b_amplified":
        # 1 root bug amplified to eps = 0.10 local check violations, noisy judge s/D = 0.8
        B = N // 10
        p_detect = (B / N) * 0.8
        for _ in range(n_trials):
            detected = False
            for _ in range(q):
                if rng.random() < p_detect:
                    detected = True
                    break
            if not detected:
                misses += 1
        exact_miss = (1.0 - p_detect) ** q
    else:
        raise ValueError(f"Unknown regime: {regime}")

    emp_miss = misses / n_trials
    ci_lo, ci_hi = wilson_ci(misses, n_trials)
    return {
        "regime": regime,
        "N": N,
        "q": q,
        "n_trials": n_trials,
        "misses": misses,
        "empirical_miss_rate": round(emp_miss, 6),
        "wilson_95_ci": [round(ci_lo, 6), round(ci_hi, 6)],
        "exact_analytical_miss_rate": round(exact_miss, 6),
        "abs_error_vs_exact": round(abs(emp_miss - exact_miss), 6),
    }


def make_figure(sim_records: list[dict[str, Any]], out_path: Path) -> None:
    """Create 2-panel comparison figure with ax.grid(True) on every subplot."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=180)

    # Panel A: Miss probability vs query budget q at N = 10,000
    ax = axes[0]
    styles = {
        "regime_b_single_bug": ("Regime B: 1 hidden bug (N=10k, ideal judge)", "#d62728", "s", "-"),
        "regime_a_clustered_contiguous": ("Assumption break: clustered block + contiguous window", "#9467bd", "^", "--"),
        "regime_a_blindspot_50": ("Assumption break: 50% judge blind-spot class", "#8c564b", "v", ":"),
        "regime_a_noisy_50": ("Regime A: eps=0.10, noisy judge (s/D=0.5)", "#ff7f0e", "D", "-."),
        "regime_a_noisy_80": ("Regime A / Amplified B: eps=0.10, noisy judge (s/D=0.8)", "#1f77b4", "o", "-"),
        "regime_a_ideal": ("Regime A: eps=0.10, ideal judge (s/D=1.0)", "#2ca02c", "x", "-"),
    }

    for reg, (label, color, marker, ls) in styles.items():
        pts = sorted(
            [r for r in sim_records if r["regime"] == reg and r["N"] == 10000],
            key=lambda r: r["q"],
        )
        qs = [p["q"] for p in pts]
        ys = [p["empirical_miss_rate"] for p in pts]
        yerr_lo = [max(0.0, p["empirical_miss_rate"] - p["wilson_95_ci"][0]) for p in pts]
        yerr_hi = [max(0.0, p["wilson_95_ci"][1] - p["empirical_miss_rate"]) for p in pts]
        ax.errorbar(
            qs,
            ys,
            yerr=[yerr_lo, yerr_hi],
            label=label,
            color=color,
            marker=marker,
            linestyle=ls,
            markersize=4.5,
            linewidth=1.6,
            capsize=2.5,
        )

    # Mark Lean 4 witness point: q=91, miss <= 1/128 = 0.0078125
    ax.axhline(1.0 / 128.0, color="#1f77b4", linestyle=":", linewidth=1.1, alpha=0.8)
    ax.annotate(
        "Lean 4 witness bound (q=91, <= 1/128)",
        xy=(91, 1.0 / 128.0),
        xytext=(38, 0.14),
        arrowprops={"arrowstyle": "->", "color": "#1f77b4", "lw": 1.0},
        fontsize=8.5,
        color="#1f77b4",
    )
    ax.set_title("A. Miss Rate vs. Query Budget q (N = 10,000, n = 5,000 trials/pt)")
    ax.set_xlabel("Queries q (1 parallel round if non-adaptive)")
    ax.set_ylabel("Empirical miss rate (lower is better; 95% Wilson CI)")
    ax.set_ylim(-0.03, 1.05)
    ax.grid(True)
    ax.legend(fontsize=7.6, loc="center right")

    # Panel B: Size-invariance of Regime A vs N-dependence of Regime B at fixed q = 91
    ax2 = axes[1]
    Ns = [1000, 10000]
    bar_regimes = [
        ("regime_a_ideal", "Regime A\nideal"),
        ("regime_a_noisy_80", "Regime A\nnoisy 0.8"),
        ("regime_b_amplified", "Regime B\namplified"),
        ("regime_a_blindspot_50", "Blind-spot\n50%"),
        ("regime_a_clustered_contiguous", "Clustered\nwindow"),
        ("regime_b_single_bug", "Regime B\n1 bug"),
    ]
    x = list(range(len(bar_regimes)))
    width = 0.36
    for idx, N in enumerate(Ns):
        vals = []
        errs_lo = []
        errs_hi = []
        for reg, _ in bar_regimes:
            rec = next(r for r in sim_records if r["regime"] == reg and r["N"] == N and r["q"] == 91)
            vals.append(rec["empirical_miss_rate"])
            errs_lo.append(max(0.0, rec["empirical_miss_rate"] - rec["wilson_95_ci"][0]))
            errs_hi.append(max(0.0, rec["wilson_95_ci"][1] - rec["empirical_miss_rate"]))
        offset = -width / 2 if idx == 0 else width / 2
        ax2.bar(
            [xi + offset for xi in x],
            vals,
            width=width,
            yerr=[errs_lo, errs_hi],
            capsize=2.5,
            label=f"N = {N:,}",
            color="#4c78a8" if idx == 0 else "#f58518",
            alpha=0.9,
        )

    ax2.set_title("B. Fixed Budget q = 91 Across Output Sizes (N = 1,000 vs. 10,000)")
    ax2.set_xticks(x)
    ax2.set_xticklabels([lbl for _, lbl in bar_regimes], fontsize=8.5)
    ax2.set_ylabel("Empirical miss rate at q = 91 (95% Wilson CI)")
    ax2.set_ylim(0.0, 1.08)
    ax2.grid(True)
    ax2.legend(fontsize=8.5, loc="upper left")

    fig.suptitle(
        f"Sublinear Scalable Oversight: Lean-Proved Guarantees vs. Regime B & Assumption Breaks (seed={SEED})",
        fontsize=11,
        fontweight="bold",
    )
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    numeric_receipt = run_exact_rational_checks()
    (RESULTS_DIR / "numeric_check_receipt.json").write_text(json.dumps(numeric_receipt, indent=2) + "\n")

    rng = random.Random(SEED)
    regimes = [
        "regime_a_ideal",
        "regime_a_noisy_80",
        "regime_a_noisy_50",
        "regime_a_blindspot_50",
        "regime_a_clustered_contiguous",
        "regime_b_single_bug",
        "regime_b_amplified",
    ]
    Ns = [1000, 10000]
    qs = [1, 5, 10, 20, 40, 60, 91, 120]

    records: list[dict[str, Any]] = []
    for reg in regimes:
        for N in Ns:
            for q in qs:
                records.append(simulate_regime(rng, reg, N, q, N_TRIALS))

    # Parallelism summary at q = 91
    parallel_summary = {
        "q": 91,
        "non_adaptive_rounds_P_eq_q": 1,
        "sequential_rounds_P_eq_1": 91,
        "wall_clock_speedup_non_adaptive": 91.0,
        "adaptive_binary_search_rounds_N10000": math.ceil(math.log2(10000)),
        "parnas_ron_local_ball_example_delta3_r2": 1 + 3 + 6,
        "parnas_ron_local_ball_example_delta10_r4": 1 + 10 + 90 + 900 + 9000,
    }

    sim_summary = {
        "seed": SEED,
        "n_trials_per_cell": N_TRIALS,
        "metric": "empirical_miss_rate (fraction of audit trials failing to detect any defect; range [0, 1]; lower is better)",
        "interval": "95% Wilson score CI (resampling unit = independent audit trial)",
        "lean_witness_q91_upper_bound": 1.0 / 128.0,
        "parallel_summary": parallel_summary,
        "records": records,
    }
    (RESULTS_DIR / "simulation_summary.json").write_text(json.dumps(sim_summary, indent=2) + "\n")

    make_figure(records, FIGURES_DIR / "sublinear_oversight_regimes.png")

    print("NUMERIC:", json.dumps(numeric_receipt))
    q91_n10k = [r for r in records if r["N"] == 10000 and r["q"] == 91]
    print("SIM_Q91_N10000:", json.dumps(q91_n10k, indent=2))


if __name__ == "__main__":
    main()
