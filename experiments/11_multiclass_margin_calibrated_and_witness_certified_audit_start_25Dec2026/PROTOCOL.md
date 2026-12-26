# Experiment 11 Protocol: Multi-Class Real Semantic-Defect Audit, Conservative Margin Calibration, and Constructive Witness-Certified Recovery

**Doc link:** <https://github.com/brandomiranda/sublinear-scalable-oversight/blob/main/experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/PROTOCOL.md>
**Date:** 12-25-2026 (`America/Los_Angeles`)
**Status:** Frozen before measurement (`$0.00` paid API spend; 100% read-only reuse of frozen local datasets).

## 1. Motivation and Open Gates Addressed

Experiments 09 and 10 reused a single 137-file human-rating panel (`TTJ28`, 46 tasks, 4–11 low-rated files per fold), leaving three critical empirical gates unresolved:
1. **Assumption A4 (multi-class semantic sensitivity):** Previously `NOT_ESTABLISHED` because file-level ratings lacked explicit semantic defect classes and no fold had two strata of $\ge 10$ defects.
2. **Calibration margin vs. distribution shift:** Experiment 10 used plug-in training point estimates with zero estimation-error margin, causing false-alarm blowup (Fold 0: 86.5%) and failing `0/5` folds on accuracy + cost.
3. **Constructive recovery of Assumption A5 ($\alpha = 0$):** Prior experiments documented assumption failures without empirically testing a constructive mechanism that enforces $\alpha_{\text{cert}} = 0$ mechanically on real frontier judge outputs.

## 2. Frozen Input Datasets (Read-Only, Zero Paid Spend)

All datasets reside under `/Users/brandomiranda/trustworthy-theorem-judges/experiments/` and are SHA-256 hashed into `results/input_provenance.json`:

### Part A & B — Multi-Class Lean-Verified Specification Panels (Plain Scalar LLM Judges)
In every panel below, ground truth is `y = 1` (valid specification) vs. `y = 0` (defective specification), and the judge outputs scalar probability `p` (or `p_sound`/`p_valid`) of validity. A file is flagged defective iff `p <= tau` (default `tau = 0.50` for fixed-threshold DT; calibrated on training split only in Part B).
1. **TTJ54** (`54_crossed_program_spec_soundness_cue_free_start_14Dec2026`, `M1L`, `n = 164`, 41 tasks): crossed program–spec soundness; judges `claude-opus-5-5`, `gpt-6-astra`, `gpt-6.1-sol`.
2. **TTJ60** (`60_symmetric_quantified_and_vacuity_soundness_start_21Dec2026`, `M1L` + `M0L` blind control, `n = 144`, 36 tasks): families `V` (vacuity) and `Q` (quantified soundness); judges `claude-opus-5-5`, `gpt-6-astra`, `gpt-6.1-sol`.
3. **TTJ62** (`62_symmetric_pure_completeness_wd_intratask_start_21Dec2026`, `m1l` + `m0l`, `n = 144`, 36 tasks): families `D` (dropped clause) and `W` (weakened completeness); judges `claude-opus-5-5`, `gpt-6-astra`, `gpt-6.1-sol`.
4. **TTJ63** (`63_hard_multifunction_nonlinear_ceiling_breaker_start_21Dec2026`, `m1l` + `m0l` blind control, `n = 144`, 36 tasks): families `T1_chain`, `T2_quad`, `T3_state` (hard nonlinear multi-function); judges `claude-opus-5-5`, `gpt-6-astra`, `gpt-6.1-sol`.
5. **TTJ68** (`68_hard_multistep_ceiling_breaker_and_abstention_under_hardness_start_23Dec2026`, `m1l`, rubric `default`, `n = 96`): hard multi-step soundness/completeness ceiling breaker; judges `claude-opus-5-5`, `gemini-4-neon-high`, `gpt-6-astra`.
6. **TTJ70** (`70_real_veribench_crossed_semantic_and_abstention_audit_start_23Dec2026`, `m1l`, rubric `default`, `n = 64`): real VeriBench crossed semantic specs; judges `claude-opus-5-5`, `gemini-4-neon-high`, `gpt-6-astra`.
7. **TTJ79** (`79_vb256_cue_free_wrong_program_certified_completeness_start_25Dec2026`, `M1_equiv`, `n = 72`, 24 tasks): cue-free wrong-program completeness; judges `claude-opus-5-5`, `gemini-4-neon-high`, `gpt-6-astra`.

### Part C — Constructive Witness-Certified Judges vs. Plain Scalar LLM Judges
8. **TTJ80** (`80_constructive_dual_witness_lean_judge_soundness_and_completeness_start_25Dec2026`, `n = 72`, 24 tasks): dual-witness Lean judge (`witness_receipts80.jsonl`); judges `claude-opus-5-5`, `gemini-4-neon-high`, `gpt-6-astra`.
9. **TTJ81** (`81_ref_free_executable_oracle_and_dual_witness_40_multidomain_vb256_start_25Dec2026`, `n = 120`, 40 multi-domain VB256 tasks): paired plain scalar (`M1_equiv`) vs. reference-free dual-witness (`M1_RefFree_DualWitness`, `witness_receipts81.jsonl`); judges `claude-opus-5-5`, `gemini-4-neon-high`, `gpt-6-astra`.
10. **TTJ85** (`85_non_scalar_hard_algorithmic_reffree_dual_witness_start_25Dec2026`, `n = 90`, 30 hard non-scalar algorithmic tasks): paired plain scalar (`M1_equiv`) vs. reference-free dual-witness (`M1_RefFree_DualWitness`, `witness_receipts85.jsonl`); judges `claude-opus-5-5`, `gemini-4-neon-high`, `gemini-4-carbon-high`.
11. **TTJ86** (`86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026`, `n = 40` wild multi-theorem VeriBench outputs, 20 low vs. 20 high-5): executable oracle wild audit (`witness_receipts86.jsonl`); judges `claude-opus-5-5`, `gemini-4-neon-high`, `gemini-4-carbon-high`.

## 3. Pre-Registered Gates and Statistical Protocol

- **Seed:** `20261225` (deterministic).
- **Uncertainty:** 2,000 task-block bootstrap resamples within each split (keeping all sibling items of a task together) for pointwise 95% percentile intervals; exact Clopper–Pearson 95% upper bounds for zero-count false-positive cells.
- **Primary accuracy targets:** Detection $D \ge 95\%$ (at $\varepsilon = 30\%$ defect mixture), False-alarm rate $F \le 5\%$ (on clean fleets), Balanced error $W = (1 - D + F)/2 \le 5\%$.

### Gate 11A — Multi-Class Differential Testing of A4, A5, A6
- Stratify every panel by explicit semantic defect class (requiring $n_c \ge 10$ defects per class).
- Compute sensitivity $\hat{s}_c$, false-positive rate $\hat{\alpha}_c$, signal gap $\hat{s}_c - \hat{\alpha}_c$, and inter-family residual correlation $\hat{\rho}$ (Pearson correlation of $(p - y)$ across judge pairs).
- **Falsification criteria (matching Experiment 01 registry):**
  - `A4` violated if any real defect class with $n_c \ge 10$ has $\hat{s}_c < 0.20$ OR cross-class sensitivity range $\max_c \hat{s}_c - \min_c \hat{s}_c \ge 0.25$.
  - `A5` violated if any panel has $\hat{\alpha} > 0.01$.
  - `A6` violated if inter-family residual correlation $\hat{\rho} > 0.10$.

### Gate 11B — Conservative Margin Calibration vs. Plug-in Calibration
- **Plug-in rule (Exp 10 baseline):** Fit threshold $\tau \in \{0.1, 0.2, \dots, 0.9\}$ and minimum integer budget $q \in [1, 512]$ + cutoff $k$ on training folds using plug-in rates $(\hat{a}_0, \hat{s})$ so exact binomial $D(\varepsilon=0.30) \ge 95\%$ and $F \le 5\%$.
- **Conservative Margin rule (Clopper–Pearson UCB/LCB):** On training folds, compute exact one-sided 95% Clopper–Pearson upper bound $\hat{a}_0^{\text{hi}}$ on clean FPR and lower bound $\hat{s}^{\text{lo}}$ on defect sensitivity. If $\hat{s}^{\text{lo}} \le \hat{a}_0^{\text{hi}}$ (no certified positive gap), **abstain**; otherwise pick the threshold $\tau$ and minimum $q \in [1, 512]$ + cutoff $k$ clearing $D \ge 95\%$ and $F \le 5\%$ under $(\hat{a}_0^{\text{hi}}, \hat{s}^{\text{lo}})$.
- **Regime 1 (In-distribution task-disjoint 5-fold CV):** Evaluate on each of the 6 large panels (`TTJ54`, `TTJ60 M1L`, `TTJ62 m1l`, `TTJ63 m1l`, `TTJ68 m1l`, `TTJ70 m1l`). **SUPPORTED** if conservative margin calibration achieves strictly fewer false-alarm failures and higher fold pass rate than plug-in calibration across the 6 panels.
- **Regime 2 (Cross-panel / cross-defect-class shift):** Train on panel $A$, evaluate unchanged on unseen panel $B$ for all ordered pairs $(A, B)$ sharing a judge (`opus-5-5`, `gpt-6-astra`, `gemini-4-neon-high`). Report exact transfer pass rate, failure rate, and abstention rate.

### Gate 11C — Constructive Witness-Certified Zero-FP Recovery
- On `TTJ80`, `TTJ81`, `TTJ85`, and wild `TTJ86`:
  - Compare certified witness $(\hat{\alpha}_{\text{cert}}, \hat{s}_{\text{cert}})$ against plain scalar `M1_equiv` $(\hat{\alpha}_{\text{plain}}, \hat{s}_{\text{plain}})$ across all 3 frontier model families.
  - Compute exact required query budgets $q(\varepsilon, \delta = 0.05)$ for $\varepsilon \in \{0.01, 0.02, 0.05, 0.10, 0.20, 0.30\}$ under (i) 1-strike witness-certified audit, (ii) exact binomial two-sided plain scalar audit, and (iii) conservative-margin plain scalar audit.
  - **SUPPORTED** on structured panels (`TTJ81`, `TTJ85`) if certified $\hat{\alpha}_{\text{cert}} = 0$ across all 3 families AND 1-strike witness auditing requires strictly fewer queries than two-sided plain scalar auditing at $\varepsilon \le 0.05$ with zero threshold calibration.
  - **Wild reality boundary (`TTJ86`):** Report exact low-stratum recall, high-5 flag count, and full receipt inspection of any flagged high-5 item without smoothing or hiding failures.
