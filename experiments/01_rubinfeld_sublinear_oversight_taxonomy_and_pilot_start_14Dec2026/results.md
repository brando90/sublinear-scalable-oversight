# Experiment 01 Results: Rubinfeld Taxonomy, Lean 4 Vertical Slice, and Differential Testing Pilot

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/results.md>
**Date:** 12-14-2026 (`America/Los_Angeles`)
**Spend:** `$0.00` paid API spend (CPU + local Lean 4 + public course HTTP fetches)
**Protocol:** [`PROTOCOL.md`](PROTOCOL.md)

## 1. Rubinfeld Course Ingestion & 10-Family Oversight Mapping (**Empirical/Literature — Fetched Primary Notes**)

- **Outcome:** Passed (`42/42` course files returned `HTTP 200`; `42/42` yielded extracted text via `pdftotext` or `.tex`; `0` failures; `0` image-only scans).
- **Command:** `python3 experiments/01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/sources/fetch_rubinfeld_manifest.py`
- **Artifacts:** [`sources/course_manifest.json`](sources/course_manifest.json), [`sources/extracted_lecture_index.md`](sources/extracted_lecture_index.md), and the canonical 10-family mapping in [`../../paper_latex_and_notes/rubinfeld_sublinear_oversight_map.md`](../../paper_latex_and_notes/rubinfeld_sublinear_oversight_map.md).
- **Key finding:** Tel Aviv University (TAU) Fall 2014 Lecture 12 (`LECS/lec12scribe.pdf`, *Testing approximate correctness of delegated computations*) directly studies a computationally bounded verifier auditing an untrusted server in $O(1/\varepsilon)$ queries via server-supplied locally checkable witness tables—the closest direct theoretical ancestor of Regime B $\to$ Regime A error-amplified scalable oversight. Meanwhile, Massachusetts Institute of Technology (MIT) 6.5240 Fall 2026 Lectures 5–8 and 12 (Parnas–Ron reductions and Local Computation Algorithms [LCAs]) formalize the exact parallelism bottleneck: non-adaptive testers run in 1 parallel round, whereas local graph checks incur an $O(\Delta^r)$ neighborhood blowup with maximum degree $\Delta$ and causal radius $r$.

## 2. Lean 4 Formalization (**Lean-checked — Passed**)

- **Label & outcome:** **Lean-checked — Passed** (`12/12` named declarations, `0` problems, `0` `sorry`, `0` extra axioms).
- **Toolchain:** `leanprover/lean4:v4.36.0` (`Lean version 4.36.0, arm64-apple-darwin24.6.0, commit 611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9, Release`).
- **Axioms verified:** `blind_spot_zero_detection` depends only on `[propext]`; all other 11 theorems and concrete satisfiability witnesses depend only on `[propext, Quot.sound]` (zero `Classical.choice`, zero `sorryAx`).
- **Receipt:** [`results/lean_check_receipt.json`](results/lean_check_receipt.json)
- **Source:** [`../../lean/SublinearOversight/Core.lean`](../../lean/SublinearOversight/Core.lean)
- **Proved declarations:**
  - Helpers: `bernoulli_succ_pow`, `one_sub_inv_pow_le_half`, `one_sub_inv_pow_le_inv_pow2`, `bernoulli_sub_one_lb`.
  - Main theorems: `sublinear_noisy_audit_bound` (H1: $q = t \cdot m$ independent of $N$ achieves miss prob $\le 2^{-t}$), `single_bug_linear_lower_bound` (H2: $B = 1$ with $2q \le N$ implies miss prob $\ge 1/2$), `error_amplification_restores_sublinear` (H3: $E \cdot B' \ge N'$ restores $O(1)$-in-$N'$ auditing), `blind_spot_zero_detection` (H4a), `noisy_judge_strictly_higher_miss` (H4b).
  - Satisfiability witnesses: `witness_sublinear_noisy_audit` ($N=10{,}000, B=1{,}000, s/D=8/10, q=91 \Rightarrow \text{miss} \le 1/128$), `witness_single_bug_lb` ($N=10{,}000, q=5{,}000 \Rightarrow \text{miss} \ge 1/2$), `witness_error_amplification`.
- **What the Lean check does not cover:** It models idealized uniform i.i.d. random access, one-sided error (zero false positives), and constant sensitivity $s/D$ across defects; those assumptions are tracked in [`dt_assumption_registry.md`](dt_assumption_registry.md) for empirical Differential Testing (DT) in Experiment 02.

## 3. Exact Rational Verification & Seeded Monte Carlo Simulation (**Numerically checked — Passed**)

- **Command:** `python3 experiments/01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/scripts/run_numeric_and_sim.py`
- **Exact rational check ([`results/numeric_check_receipt.json`](results/numeric_check_receipt.json)):** `1,701` exact `Fraction`/integer cases executed (`1,246` requested grid cells; `97` skipped where `m_min > 200` to avoid multi-million-digit `Fraction` exponents), `0` failed, `0` invalid, `worst_upper_bound_ratio = 1.0`, `outcome = passed`.
- **Seeded Monte Carlo simulation ([`results/simulation_summary.json`](results/simulation_summary.json)):**
  - **Setup:** Synthetic audit simulator (`Python 3`, `random.Random(20261214)`), `n = 5,000` independent audit trials per `(regime, N, q)` cell across `N ∈ {1,000, 10,000}` and `q ∈ {1, 5, 10, 20, 40, 60, 91, 120}`.
  - **Metric:** **Empirical miss rate** (fraction of trials failing to detect any defect; range `[0, 1]`, lower is better for defective outputs), with **95% Wilson score confidence intervals** (resampling unit = independent audit trial, `n = 5,000`).
  - **Key slice at $N = 10{,}000$, $q = 91$ (Lean 4 witness upper bound $= 1/128 = 0.0078125$):**

| Regime | $N$ | $q$ | Misses / $n$ | Empirical Miss Rate | 95% Wilson CI | Exact Analytical | Status vs. Lean Bound |
|---|---:|---:|---:|---:|---:|---:|---|
| `regime_a_ideal` ($\varepsilon=0.10, s/D=1.0$) | 10,000 | 91 | 0 / 5,000 | `0.0000` | `[0.0000, 0.0008]` | `0.000069` | $\le 1/128$ (**SUPPORTED**) |
| `regime_a_noisy_80` ($\varepsilon=0.10, s/D=0.8$) | 10,000 | 91 | 4 / 5,000 | `0.0008` | `[0.0003, 0.0021]` | `0.000507` | $\le 1/128$ (**SUPPORTED**) |
| `regime_b_amplified` (1 bug $\to \varepsilon=0.10, s/D=0.8$) | 10,000 | 91 | 1 / 5,000 | `0.0002` | `[0.0000, 0.0011]` | `0.000507` | $\le 1/128$ (**SUPPORTED**) |
| `regime_a_noisy_50` ($\varepsilon=0.10, s/D=0.5$) | 10,000 | 91 | 53 / 5,000 | `0.0106` | `[0.0081, 0.0138]` | `0.009394` | Higher noise needs larger $m$ (**H4b SUPPORTED**) |
| `regime_a_blindspot_50` (50% blind-spot class) | 10,000 | 91 | 2,535 / 5,000 | `0.5070` | `[0.4931, 0.5208]` | `0.500253` | **Breaks Lean i.i.d. bound** (**H4c SUPPORTED**) |
| `regime_a_clustered_contiguous` (block + contiguous window) | 10,000 | 91 | 4,458 / 5,000 | `0.8916` | `[0.8827, 0.8999]` | `0.891000` | **Breaks Lean i.i.d. bound** (**H4c SUPPORTED**) |
| `regime_b_single_bug` ($B=1$, ideal judge) | 10,000 | 91 | 4,947 / 5,000 | `0.9894` | `[0.9862, 0.9919]` | `0.990941` | Confirms $\Omega(N)$ barrier (**H2 SUPPORTED**) |

- **Figure:** [`figures/sublinear_oversight_regimes.png`](figures/sublinear_oversight_regimes.png) (both subplots include `ax.grid(True)`, 95% Wilson CI error bars, exact `N`, `n = 5,000`, and `seed = 20261214`).
- **Parallelism takeaway:** At $q = 91$, non-adaptive Regime A and error-amplified Regime B execute in **1 parallel wall-clock round** with $P = 91$ parallel judges ($91\times$ wall-clock speedup over sequential auditing), whereas binary-search adaptive auditing requires $\lceil \log_2(10{,}000) \rceil = 14$ sequential rounds and Parnas–Ron local balls grow from $10$ nodes ($\Delta=3, r=2$) to $9{,}911$ nodes ($\Delta=10, r=4$).

## 4. Differential Testing (DT) Assumption Registry for Experiment 02

All 6 formal hypotheses (`A1`–`A6`) in `SublinearOversight.Core` are registered with falsification thresholds, zero-cost local dataset reuse paths (`/Users/brandomiranda/veribench`, `/Users/brandomiranda/trustworthy-theorem-judges`, `/Users/brandomiranda/correlation-is-not-trust`), and concrete Lean v2 revisions in [`dt_assumption_registry.md`](dt_assumption_registry.md).
