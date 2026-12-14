# Experiment 05 Results: Correlated Multi-Family Spec Judges, Distribution-Shift Auditing, & Lean 4 v4

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026/results.md>
**Date:** 12-14-2026 (`America/Los_Angeles`)
**Spend:** `$0.00` paid API spend (`seed = 20261214`, `n = 5,000` trials per point)
**Protocol:** [`PROTOCOL.md`](PROTOCOL.md) | **Receipt:** [`results/exp05_correlated_and_dist_results.json`](results/exp05_correlated_and_dist_results.json) | **Figure:** [`figures/exp05_correlated_and_dist_shift.png`](figures/exp05_correlated_and_dist_shift.png)

## 1. Part A: Equal-Budget Correlated Spec-Judge Allocation (`TTJ28` Real 3-Family Panel)

- **Measured correlation & Design Effect (`n = 175` real agent Lean files):** Mean cross-family residual correlation $\bar{\rho} = \mathbf{0.775}$ (`Argon`, `Opus`, `Astra`) $\Rightarrow$ Design Effect $\text{DEFF}(M=3) = \mathbf{2.550}$ $\Rightarrow$ effective sample size of 3 frontier judges on the same spec is only **$M_{\text{eff}} = 1.176$**.
- **Equal-budget held-out 5-fold (`cv5_fold`) balanced error `0.5*(FR + FA)`** (lower is better; $\varepsilon = 0.30$ defective spec fleet vs. `0%` valid fleet):

| Total Judge Calls $C$ | `Ensemble-3x` (`Majority-2/3`, $q = C/3$) | `Spread-1x` (`Gemini 4 Argon`, $q = C$) | `Spread-1x` (`Claude Opus 5.5`, $q = C$) | `Spread-1x` (`GPT-6 Astra`, $q = C$) |
|---:|---:|---:|---:|---:|
| 30 | `0.225` | **`0.137`** | `0.142` | `0.212` |
| 90 | `0.141` | **`0.101`** | `0.112` | `0.157` |
| 150 | `0.117` | **`0.100`** | `0.108` | `0.140` |

- **Finding + counterevidence:** Spreading fixed judge calls across more distinct specs strictly beats ensembling 3 correlated judges on fewer specs for low-FPR judges (`Argon` `0.101` and `Opus` `0.112` vs. `Ensemble-3x` `0.141` at `C = 90`). Conversely, for `GPT-6 Astra` (higher `4.2%` valid FPR), `Ensemble-3x` (`0.141`) slightly edges out `Spread-1x Astra` (`0.157`), confirming that ensembling is useful for taming high-FPR judges while spreading calls wins whenever single-judge calibration is clean.

## 2. Part B: Rubinfeld Family 5 Sublinear Distribution-Shift Auditing ($\alpha \le 0.05$ Null Cap)

| Distribution Pair | True TV ($L_1 / 2$) | Power at $q = 40$ | Power at $q = 90$ |
|---|---:|---:|---:|
| `TTJ28` Argon `old` ($n=75$) vs. `new` ($n=100$) | `0.593` | **`1.000`** | **`1.000`** |
| `CINT10` Astra valid ($n=148$) vs. 30%-defective mix | `0.138` | **`0.962`** | **`1.000`** |
| `VB200` `t2_fable51` vs. `t2_astra` ($n=255$ each) | `0.106` | `0.241` | `0.478` |

## 3. DT $\to$ Lean 4 v4 Loop Closure (**Lean-checked — Passed**)

- **Module:** [`../../lean/SublinearOversight/Correlated.lean`](../../lean/SublinearOversight/Correlated.lean) (`leanprover/lean4:v4.36.0`, `7/7` declarations passed `lean_check.py`, `0` `sorry`, axioms `[propext, Quot.sound]` only; receipt [`results/lean_v4_check_receipt.json`](results/lean_v4_check_receipt.json)).
- **Proved declarations:** `correlated_variance_floor`, `correlated_variance_strictly_above_iid`, `spread_calls_beats_correlated_ensemble`, `design_effect_factorization`, plus 3 witnesses calibrated to `TTJ28` (`M = 3, v = 100, c = 78`).
