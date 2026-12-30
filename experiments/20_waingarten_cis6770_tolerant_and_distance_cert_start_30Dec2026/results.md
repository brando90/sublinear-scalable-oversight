# Experiment 20 Results: Tolerant Specification Auditing, Certified Distance Bounds, and Judge-Consistency Diagnostics

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/20_waingarten_cis6770_tolerant_and_distance_cert_start_30Dec2026/results.md>
**Date:** 12-30-2026 (`America/Los_Angeles`)
**Study type:** Deterministic retrospective analysis (`$0.00` spend, exact ascending binomial enumeration, Lean 4.36.0 proofs, and frozen Exp 11/15/17/19 receipt replay; seed `20261230`).
**Course Context:** [`../../paper_latex_and_notes/waingarten_cis6770_sublinear_llm_map.md`](../../paper_latex_and_notes/waingarten_cis6770_sublinear_llm_map.md) (Erik Waingarten, UPenn CIS 6770 Fall 2026).

## Gate Summary

| Gate | Criterion | Outcome | Exact Evidence |
|---|---|---|---|
| **H20a** | Lean 4.36.0 Module 14 (`TolerantAudit.lean`) verified with standard axioms only | **SUPPORTED** | `12/12` decls verified (`163/163` total across 14 modules via `check_theorems_17.py`, `lean/receipts/tolerant_audit_lean_check.json`) |
| **H20b (fixed-rate)** | Exact global-min single-threshold witness vs. noisy scalar across 7 cells ($\delta=0.05$) | **SUPPORTED** | Vanilla 1-strike exceeds 5% FR on `7/7` cells (`25.72%–77.08%`); fixed-rate `P8` witness beats scalar ref `2.34x–18.57x` (`1.87x–14.87x` wall-adjusted), `P7` Neon `5.27x–68.75x`, `P7` Opus `11.92x–172.76x` |
| **H20b (interval-robust)** | Conservative $s_w \in [0.7942, 1.0]$ witness beats fixed-rate $\alpha=5\%$ ref on all 7 cells | **NOT_SUPPORTED** (`6/7` ref, `7/7` `P7`) | Beats fixed-rate ref on `6/7` cells where $\varepsilon_0 < \alpha$ (`1.97x–15.38x`) and `P7` Neon/Opus on `7/7` cells, but flips at $\varepsilon_0 = \alpha = 5\%$ (`763` vs. `728`, `0.95x`) because $n=13$ sensitivity uncertainty shrinks the witness gap |
| **H20c** | Separate one-sided 95% Clopper–Pearson coverage across 10,000 MC draws (seed `20261230`) | **SUPPORTED** | `4/4` regimes strictly $\le 0.05$ (`lower_cert_err` `0.0000–0.0288`, `upper_cert_err` `0.0000–0.0352`) |
| **H20d (descriptive)** | Judge self-consistency $\neq$ soundness on frozen Exp 17 `P7` ($n=24$ clean, $r=5$) | **SUPPORTED** | Both Gemini 4 and GPT-6 Astra are **`22/24 (91.7%)`** 5/5 unanimously self-consistent on clean items, yet **`4/22 (18.2%)`** (Gemini 4) and **`21/22 (95.5%)`** (Astra) of unanimous clean verdicts are false positives |

## 1. Tolerant Specification Auditing ($\varepsilon_0 > 0$ vs. $\varepsilon_1$, $\delta = 0.05$, Exact Global Minima)

All budgets below are **exact global-minimum single-threshold two-sided binomial budgets** computed by provably complete ascending enumeration (`scripts/run_exp20.py`), separate from `TolerantAudit.lean`'s conservative 23-block Chebyshev+majority construction (which proves an asymptotic unconditional separation against all deterministic 95%/5% fixed-length i.i.d. noisy scalar rules once `h_cross` holds, e.g., at $\varepsilon_0=0.01\%, \varepsilon_1=0.05\%, \alpha=46\%, c_w=2$).
Rates come from committed receipts: `P8` dual-witness sensitivity $s_w = 46/48 = 95.83\%$ ($\alpha_{\mathrm{cert}}=0$), `P13b` Exp 19 CP95 lower bound $s_{\mathrm{lo}} = 79.42\%$ ($13/13$; interval-robust test enforces $\le 5\%$ FP at $s_w = 100\%$ and $\ge 95\%$ detection at $s_w = 79.42\%$), reference noisy scalar ($\alpha=5\%, s=80\%$), real `P7` Gemini 4 Neon ($\alpha=25\%, s=100\%$), real `P7` Claude Opus 5.5 ($\alpha=45.83\%, s=100\%$), and Exp 15 `P10` median wall overhead `1.249x`.

| $\varepsilon_0$ | $\varepsilon_1$ | 1-Strike FR@$\varepsilon_0$ | Wit `P8` $q$ ($k$) | Wit Robust $q$ ($k$) | Scalar Ref $q$ | `P7` Neon $q$ | `P7` Opus $q$ | Ref/P8 | Ref/P8 (wall) | Ref/Rob | Neon/P8 | Opus/P8 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `0.1%` | `1.0%` | `25.85%` | **655** (3) | **791** (3) | 12,165 | 45,033 | 113,161 | **18.57x** | **14.87x** | **15.38x** | **68.75x** | **172.76x** |
| `0.2%` | `1.0%` | `45.04%` | **953** (5) | **1,489** (7) | 15,495 | 57,057 | 143,243 | **16.26x** | **13.02x** | **10.41x** | **59.87x** | **150.31x** |
| `0.2%` | `2.0%` | `25.72%` | **327** (3) | **395** (3) | 3,252 | 11,392 | 28,324 | **9.94x** | **7.96x** | **8.23x** | **34.84x** | **86.62x** |
| `0.5%` | `2.0%` | `52.50%` | **546** (6) | **906** (9) | 4,774 | 16,428 | 40,805 | **8.74x** | **7.00x** | **5.27x** | **30.09x** | **74.73x** |
| `1.0%` | `5.0%` | `44.96%` | **189** (5) | **262** (6) | 806 | 2,389 | 5,760 | **4.26x** | **3.41x** | **3.08x** | **12.64x** | **30.48x** |
| `2.0%` | `10.0%` | `44.04%` | **93** (5) | **130** (6) | 256 | 627 | 1,454 | **2.75x** | **2.20x** | **1.97x** | **6.74x** | **15.63x** |
| `5.0%` | `10.0%` | `77.08%` | **311** (22) | 763 (49) | 728 | 1,639 | 3,707 | **2.34x** | **1.87x** | 0.95x | **5.27x** | **11.92x** |

**Key takeaway:** For fixed $\varepsilon_0 \tilde{s}_w > 0$, 1-strike false rejection blows up exponentially as $q \to \infty$ (and reaches `25.72%–77.08%` on all 7 tested cells; note that if $\varepsilon_0$ is tiny relative to $1/q$, e.g. $\varepsilon_0=0.01\%$ at $q=312$, finite-$q$ 1-strike can still stay below 5%). Switching to exact two-sided witness counting preserves **`16.26x–18.57x`** query (**`13.02x–14.87x`** wall-adjusted) savings over the $\alpha=5\%$ reference scalar judge and **`59.87x–172.76x`** over real `P7` scalar judges at $\varepsilon_1 = 1\%$. Even under conservative interval-robust calibration $s_w \in [0.7942, 1.0]$ from only $n=13$ tasks, witness auditing beats the fixed-rate $\alpha=5\%$ scalar judge on all `6/7` cells with $\varepsilon_0 < \alpha$ (`1.97x–15.38x`) and loses only at $\varepsilon_0 = \alpha = 5\%$ (`0.95x`).

## 2. Separate One-Sided 95% Certified Distance Bounds ($q = 300, \delta = 0.05$)

Table values use exact Clopper–Pearson binomial tail inversion (tight numerical counterpart to Lean Module 14's exact integer Chernoff tail bounds). Each tail individually guarantees $\ge 95\%$ coverage (combining both one-sided 95% bounds gives $\ge 90\%$ joint coverage; use $\delta/2=0.025$ per tail for simultaneous 95% two-sided bands).

| Observed witnesses $k$ | $k/q$ | 1-Sided 95% Lower (sens.-free) | 1-Sided 95% Upper ($s_w=100\%$) | 1-Sided 95% Upper ($s_w=95.8\%$) | 1-Sided 95% Upper ($s_{\mathrm{lo}}=79.4\%$) |
|---:|---:|---:|---:|---:|---:|
| 0 | `0.00%` | `0.00%` | `0.99%` | `1.04%` | `1.25%` |
| 1 | `0.33%` | `0.02%` | `1.57%` | `1.64%` | `1.98%` |
| 2 | `0.67%` | `0.12%` | `2.08%` | `2.17%` | `2.62%` |
| 5 | `1.67%` | `0.66%` | `3.47%` | `3.62%` | `4.37%` |
| 10 | `3.33%` | `1.82%` | `5.59%` | `5.83%` | `7.04%` |
| 15 | `5.00%` | `3.11%` | `7.59%` | `7.93%` | `9.56%` |

Across 10,000 seeded Monte Carlo draws (seed `20261230`) spanning true $\varepsilon \in \{0.5\%, 1\%, 2\%, 5\%\}$ and $s_w \in \{50\%, 85\%, 95.83\%\}$, sensitivity-free lower error stays in `0.00%–2.88%` ($\le 5\%$) and FPR-free upper error stays in `0.00%–3.52%` ($\le 5\%$).

## 3. Judge Self-Consistency $\neq$ Ground-Truth Soundness (Frozen Exp 17 `P7` Receipts)

On the 24 clean `P7` specifications queried $r=5$ times in fresh blinded sessions (Exp 17, `480` total calls):
- **Gemini 4 Neon Medium:** `18/24` unanimously 0/5 clean (correct) + `4/24` unanimously 5/5 flagged (FP) = **`22/24 (91.7%)` 5/5 self-consistent** (ICC `0.875`), yet **`4/22 (18.2%)`** of its unanimous clean judgments are false positives.
- **GPT-6 Astra:** `1/24` unanimously 0/5 clean (correct) + `21/24` unanimously 5/5 flagged (FP) = **`22/24 (91.7%)` 5/5 self-consistent** (ICC `0.776`), yet **`21/22 (95.5%)`** of its unanimous clean verdicts are false positives.

## Artifacts

- [`results/summary.json`](results/summary.json), [`results/tolerant_grid.csv`](results/tolerant_grid.csv), [`results/distance_certs.csv`](results/distance_certs.csv)
- [`results/exp20_tolerant_and_consistency.pdf`](results/exp20_tolerant_and_consistency.pdf)
- [`../../lean/SublinearOversight/TolerantAudit.lean`](../../lean/SublinearOversight/TolerantAudit.lean) & [`../../lean/receipts/tolerant_audit_lean_check.json`](../../lean/receipts/tolerant_audit_lean_check.json)
