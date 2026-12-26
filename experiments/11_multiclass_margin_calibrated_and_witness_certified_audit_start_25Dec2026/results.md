# Multi-Class Semantic-Defect Audit, Margin Calibration, and Witness-Certified Recovery · Experiment 11 · 12-25-2026

**Doc link:** <https://github.com/brandomiranda/sublinear-scalable-oversight/blob/main/experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/results.md>

**Real semantic defect classes decisively violate Assumptions A4, A5, and A6 across 7 Lean-verified panels ($n = 826$ unique items on Opus), conservative Clopper–Pearson calibration improves in-distribution transfer (`85/90` vs. `82/90` folds, tying on FP-fail folds `3/90` each) while still failing `19/76` cross-class shifts, and constructive dual-witness verification mechanically restores $\alpha_{\text{cert}} = 0$ (`0/94` unique clean items; `0/282` clean model–item evaluations across 3 frontier families) for a `31.5x–47.6x` query reduction.** On wild multi-theorem VeriBench outputs (`TTJ86`), however, executable witness recall drops to `15.0%–15.8%` (`3/20`–`3/19`), exposing the exact precision–recall boundary of constructive oversight.

As of 12-25-2026 · [Pre-registered protocol (19cc1ac)](https://github.com/brandomiranda/sublinear-scalable-oversight/commit/19cc1ac) · [Run instructions](README.md) · [Input provenance](results/input_provenance.json)

| Registered Gate | Verdict | Decisive Evidence |
|---|---|---|
| **11A · Assumption A4 (multi-class sensitivity)** | **FALSIFIED (violation SUPPORTED)** | On `TTJ68_hard_multistep`, Claude Opus 5.5 sensitivity dropped from `16/16` (`100%`) on `H3_rare_cex` to `1/16` (`6.25%` `[0.0, 18.8]`) on `H2_list_fold` ($n_c = 16 \ge 10$; `93.75` pp gap). |
| **11A · Assumption A5 (zero false positives)** | **FALSIFIED (violation SUPPORTED)** | `6/21` panel–judge cells exceeded 1% FPR; on `TTJ79_wrong_program`, FPR reached `91.7%` (Astra `22/24`), `45.8%` (Opus `11/24`), and `25.0%` (Neon `6/24`). |
| **11A · Assumption A6 (independent errors)** | **FALSIFIED (violation SUPPORTED)** | `9/21` judge pairs exceeded residual Pearson $\hat{\rho} > 0.10$, reaching `0.33–0.56` on `TTJ68` and `0.52–0.83` on `TTJ79`. |
| **11B · Conservative CP vs. plug-in (ID 5-fold CV)** | **PARTIALLY SUPPORTED** | Conservative CP passed `85/90` folds (`94.4%`) vs. plug-in `82/90` (`91.1%`), raising `TTJ68` Neon from `1/5` to `4/5` (`F`: `12.25% → 2.43%`), but tied on FP-fail fold count (`3/90` each). |
| **11B · Cross-defect-class shift transfer** | **NOT_SUPPORTED (as universal transfer)** | Conservative CP passed `57/76` decided pairs (`75.0%`, abstaining on `14/90`) vs. plug-in `56/84` (`66.7%`), still failing `19/76` (`25.0%`) under severe unseen class shift. |
| **11C · Constructive witness zero-FP recovery (`TTJ80/81/85`)** | **SUPPORTED** | `0/94` unique clean items (`0/282` model–item evaluations) across all 3 frontier families on `TTJ80/81/85` with `95.8%–100%` verified sensitivity (`46/48` Opus on `TTJ80`, excluding 1 unverified `sorryAx` receipt; `47/48` Neon/Astra; `80/80` `TTJ81`; `60/60` `TTJ85`); `47.6x` fewer queries at $\varepsilon = 10\%$ vs. plain scalar CP95 (`30` vs. `1,429`) and `31.5x` vs. noisy scalar at $\varepsilon = 1\%$ (`310` vs. `9,776`). |
| **11C · Wild multi-theorem witness recall (`TTJ86`)** | **LOW RECALL BOUNDARY** | `3/20` (`15.0%`) low-stratum recall for Opus/Neon and `3/19` (`15.8%`) for Carbon; `0/20` high-5 flags on Opus and `1/20` on Neon/Carbon (`item094`, verified executable divergence `2971215073` vs. `0` on a file rated `5.0` by humans). |

![Multi-class signal gaps, ID vs. cross-class calibration pass rates, and O(1/eps) vs. O(1/eps^2) witness query scaling](figures/exp11_multiclass_and_witness.png)

## Method, Data, and Uncertainty

All analyses use local Python CPU replay (`$0.00` paid spend, seed `20261225`) on 11 frozen real-judge datasets in `/Users/brandomiranda/trustworthy-theorem-judges/experiments/`. Detection $D$ is exact binomial rejection on an $\varepsilon = 30\%$ defective mixture (range `[0, 1]`, higher better); false alarm $F$ is exact binomial rejection on a clean fleet (`[0, 1]`, lower better); balanced error $W = (1 - D + F)/2$ (`[0, 1]`, lower better). Intervals in [multiclass_dt.csv](results/multiclass_dt.csv) are pointwise 95% percentile intervals from 2,000 task-block bootstrap resamples; zero-count FPR upper bounds use exact one-sided 95% Clopper–Pearson intervals. For conservative Clopper–Pearson calibration (`conservative_cp`), clean false alarms are bounded at the upper bound $\hat{a}_0^{\text{hi}}$ while defective mixture detection is bounded at the worst-case lower bound $\varepsilon \hat{s}^{\text{lo}} + (1 - \varepsilon)\hat{a}_0^{\text{lo}}$, matching Lean 4 theorem `SublinearOversight.ChernoffAndWitness.margin_transfer_sound`.

## Part A · Multi-Class Differential Testing (`A4`, `A5`, `A6`)

Summary of key panel-level and class-level contrasts at fixed $\tau = 0.50$ ([full table](results/multiclass_dt.csv) · [correlations](results/correlations_a6.csv)):

| Panel / Defect Class | Judge | Tasks | Sensitivity ($s$, `[95% CI]`) | FPR ($\alpha$, `[95% CI]`) | CP95 $\alpha^{\text{hi}}$ | Gap ($s - \alpha$) |
|---|---|---:|---|---|---:|---:|
| `TTJ54_soundness` (`ALL`) | Opus / Astra / Sol | 41 | `82/82` = 100% `[100, 100]` | `0/81`–`0/82` = 0.0% `[0, 0]` | 3.59%–3.63% | 1.000 |
| `TTJ60_quant_vacuity` (`Q`, `V`) | Opus / Astra / Sol | 36 | `72/72` = 100% `[100, 100]` | `0/72` = 0.0% `[0, 0]` | 4.08% | 1.000 |
| `TTJ62_completeness` (`D`, `W`) | Opus / Astra / Sol | 36 | `72/72` = 100% `[100, 100]` | `0/72` = 0.0% `[0, 0]` | 4.08% | 1.000 |
| `TTJ63_nonlinear` (`ALL`) | GPT-6.1 Sol | 36 | `72/72` = 100% `[100, 100]` | `1/72` = 1.4% `[0.0, 4.2]` | 6.42% | 0.986 |
| `TTJ68_hard_multistep` (`H2_list_fold`) | Claude Opus 5.5 | 8 | **`1/16` = 6.25% `[0.0, 18.8]`** | `0/16` = 0.0% `[0, 0]` | 17.07% | **0.0625** |
| `TTJ68_hard_multistep` (`H3_rare_cex`) | Claude Opus 5.5 | 8 | `16/16` = 100% `[100, 100]` | `1/16` = 6.25% `[0.0, 18.8]` | 26.40% | 0.9375 |
| `TTJ68_hard_multistep` (`ALL`) | Gemini 4 Neon High | 24 | `47/48` = 97.9% `[93.8, 100]` | `1/48` = 2.08% `[0.0, 6.25]` | 9.51% | 0.9583 |
| `TTJ70_real_veribench` (`ALL`) | Opus / Neon / Astra | 15–16 | `29/29`–`31/31` = 100% | `0/30`–`0/32` = 0.0% | 8.94%–9.50% | 1.000 |
| `TTJ79_wrong_program` (`ALL`) | Claude Opus 5.5 | 24 | `48/48` = 100% `[100, 100]` | **`11/24` = 45.8% `[25.0, 66.7]`** | 64.24% | 0.5417 |
| `TTJ79_wrong_program` (`ALL`) | Gemini 4 Neon High | 24 | `48/48` = 100% `[100, 100]` | **`6/24` = 25.0% `[8.3, 41.7]`** | 43.47% | 0.7500 |
| `TTJ79_wrong_program` (`ALL`) | GPT-6 Astra | 24 | `48/48` = 100% `[100, 100]` | **`22/24` = 91.7% `[79.2, 100]`** | 98.50% | **0.0833** |

## Part B · Conservative Margin Calibration vs. Plug-in Calibration

- **In-distribution 5-fold task-disjoint CV** ([margin_calibration_id.csv](results/margin_calibration_id.csv)): Across 90 folds (6 panels $\times$ 3 judges $\times$ 5 folds), conservative CP passed **`85/90` (`94.4%`)** vs. plug-in **`82/90` (`91.1%`)**. On the hardest noisy cell (`TTJ68` Gemini 4 Neon High), conservative CP improved fold pass rate from `1/5` to `4/5`, reducing mean false-alarm rate from `12.25%` to `2.43%` and mean balanced error $W$ from `8.39%` to `2.20%` (at mean budget $q = 45.0$ vs. $9.2$). On `TTJ68` Claude Opus 5.5, both rules passed only `2/5` folds due to the `H2_list_fold` blind spot (`1/16`).
- **Cross-panel / cross-defect-class transfer** ([margin_calibration_shift.csv](results/margin_calibration_shift.csv)): Across 90 ordered train$\to$test panel pairs, plug-in passed `56/84` decided pairs (`66.7%`, 6 abstentions), while conservative CP passed `57/76` decided pairs (`75.0%`, 14 abstentions). Neither rule prevents failures when an unseen defect class shifts outside the training confidence box (e.g., training on `TTJ54` and testing on `TTJ79` where clean FPR jumps from `0%` to `25%–91.7%`).

## Part C · Constructive Witness-Certified Zero-FP Recovery & Wild Boundary

Full results in [witness_recovery.csv](results/witness_recovery.csv) and [witness_scaling.csv](results/witness_scaling.csv):

| Panel | Auditor | Clean FP (unique / 3-family) | Defect Sensitivity | $q$ ($\varepsilon = 10\%$, CP95 / pt) | $q$ ($\varepsilon = 1\%$, CP95 / pt) |
|---|---|---:|---:|---:|---:|
| `TTJ80` (24 tasks, Lean dual witness) | Witness-certified | **`0/24`** (`0/72`) | `46/48` (`95.8%` Opus) / `47/48` (`97.9%` Neon/Astra) | `33 / 30` | `342 / 312` |
| `TTJ81` (40 VB256 tasks, multi-domain) | Witness-certified | **`0/40`** (`0/120`) | `80/80` (`100%`) each | **`30 / 29`** | **`310 / 299`** |
| `TTJ81` (same 40 VB256 tasks) | Plain scalar (`M1_equiv`, CP95) | `0/40` (`0/120`, no $\alpha=0$ proof) | `80/80` (`100%`) each | **`1,429`** (`47.6x` more) | **Infeasible** ($\alpha^{\text{hi}} = 7.22\% > \varepsilon s_{\text{lo}}$) |
| `TTJ85` (30 hard non-scalar alg. tasks) | Witness-certified | **`0/30`** (`0/90`) | `60/60` (`100%`) each | `30 / 29` | `314 / 299` |
| Noisy scalar reference ($\alpha = 0.05, s = 0.80$) | Two-sided exact binomial | `5.0%` | `80.0%` | `152` (`5.1x` more) | **`9,776`** (`31.5x` more) |
| `TTJ86` (40 wild VeriBench files) | Executable oracle (wild) | Opus `0/20`; Neon/Carbon `1/20` | `3/20`–`3/19` (`15.0%–15.8%`) | `709 / 199` | `7,103 / 1,996` |

**Protocol amendment & calibration notes:** Compared to the initial protocol wording, `conservative_cp` uses the lower bound $\hat{a}_0^{\text{lo}}$ (not $\hat{a}_0^{\text{hi}}$) in the worst-case mixture rate $\varepsilon \hat{s}^{\text{lo}} + (1 - \varepsilon)\hat{a}_0^{\text{lo}}$ so clean items are not assumed to contribute false-alarm flags to detection. `calibrate_rule` uses item-level Clopper–Pearson intervals without multiplicity correction across the 9 thresholds $\tau \in \{0.1, \dots, 0.9\}$. Dropped/non-ok judge items were `1/164` (`TTJ54` Opus), `4/63` (`TTJ70` Neon), and `1/20` (`TTJ86` Carbon). Note also that `TTJ79` and `TTJ80` share the exact same 24 tasks, where plain scalar FPR (`25.0%–91.7%`) collapses to `0/24` under dual-witness verification across all three frontier families.

**Why plain scalar CP95 becomes infeasible at $\varepsilon \le 5\%$ even with `0/40` observed false positives:** Without a mechanical soundness verifier, observing `0/40` clean false positives only certifies $\alpha \le 1 - 0.05^{1/40} = 7.22\%$, which exceeds the worst-case mixture flag rate $\varepsilon s_{\text{lo}}$ whenever $\varepsilon \le 0.0722$. By contrast, a Lean/executable witness verifier enforces $\alpha_{\text{cert}} = 0$ structurally (Lean theorem `witness_zero_fp_sublinear`), restoring shift-invariant 1-strike $O(1/\varepsilon)$ auditing with zero threshold calibration.

**Wild `TTJ86` `item094` audit:** The sole `high_5` file flagged by Gemini 4 Neon High and Gemini 4 Carbon High (`native-heavy-11-11-2026__item094`, `task_15_prime_fibonacci_search`, `mean_human = 5.0`) produced `PY_DISAGREE_VERIFIED` (`symbol_match = true`, `src_out = "2971215073"`, `bug_out = "0"`). Because the wild executable sandbox checks source–mutant disagreement without formally verifying in Lean that the mutant satisfies the candidate specification, this receipt establishes an executable disagreement rather than a formal proof of a human-missed specification defect. Together with `15.0%–15.8%` recall on wild multi-theorem files, this shows that sound witness synthesis remains the practical bottleneck on unconstrained agent outputs.

**TLDR-end:** [sublinear-scalable-oversight: Experiment 11] Multi-class real panels falsify A4/A5/A6; conservative CP improves ID CV (`85/90`, tying `3/90` FP fails) but fails `19/76` cross-class shifts; constructive dual-witness auditing achieves `0/94` unique (`0/282`) FP and `31.5x–47.6x` query reductions on structured tasks, with `15.0%` recall on wild VeriBench files.
