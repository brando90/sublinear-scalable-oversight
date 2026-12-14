# Pre-Registered Protocol: Experiment 02 (`02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026`)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/PROTOCOL.md>
**Frozen date:** 12-14-2026 (`America/Los_Angeles`) — written prior to running empirical DT scripts or Lean 4 v2 verification.
**Budget:** `$0.00` paid API spend (read-only reuse of three frozen public local datasets + CPU + local Lean 4.36.0).

## 1. Frozen Public Data Sources (Read-Only, SHA-256 Audited)

1. **D1 (`CINT10` — Lean-verified probes graded by 2 frontier LLM judges):**
   - `/Users/brandomiranda/correlation-is-not-trust/experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results/scores_astra_codex.csv` (`n = 603`, `gpt-6-astra`)
   - `/Users/brandomiranda/correlation-is-not-trust/experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results/scores_opus55_claude.csv` (`n = 585`, `claude-opus-5-5`)
   - **Pre-registered ground-truth partition:**
     - Verified-valid probes (`kind ∈ {"ID1", "ID2", "FMT", "RN_b", "RN_d", "VERB_GOLD"}`): gold references and Lean-compiled semantics-preserving perturbations (`MS_GOLD` partial subsets excluded from binary valid set).
     - Verified-defective probes (`kind ∈ {"BUG", "WEAK", "VAC", "OVERC"}`): Lean-compiler-verified semantic bugs, weakened specs, vacuous specs, and overclaims.
   - **Binary flag cutoffs (no single-cutoff cherry-picking):** primary `score_0_5 <= 3` (flags non-4/5 outputs as defective), strict sensitivity check `score_0_5 <= 4` (flags anything below perfect `5`).

2. **D2 (`TTJ28` — 175 real agent Lean files with 445 human ratings & 3 frontier judge families):**
   - `/Users/brandomiranda/trustworthy-theorem-judges/experiments/28_multi_family_distributional_judge_and_open_weight_lora_on_new_ratings_start_26Nov2026/data_11-26-2026/{human_ratings_old_11-26-2026.csv,human_ratings_new_11-26-2026.csv,judge_scores_h2_11-26-2026.csv}`
   - `/Users/brandomiranda/trustworthy-theorem-judges/experiments/28_multi_family_distributional_judge_and_open_weight_lora_on_new_ratings_start_26Nov2026/results/{h4_agy_argon_11-26-2026.jsonl,h4_agy_opus_11-26-2026.jsonl,h4_codex_astra_11-26-2026.jsonl}`
   - **Pre-registered human ground-truth labels:** Primary defective = item mean human rating `<= 2.5` (sensitivity check `< 3.0`), primary valid = item mean human rating `>= 4.5` (sensitivity check `>= 4.0`). Judge flag cutoff: primary `final_score_0_5 <= 3` (sensitivity check `<= 4`).
   - **Train/eval split integrity:** All threshold calibrations in the live sublinear fleet-audit backtest use the frozen task-disjoint `cv5_fold` column (fit $\hat{\alpha}, \hat{s}, \tau$ strictly on 4 training folds; evaluate sublinear auditing strictly on the held-out 5th fold, pooled across all 5 folds).

3. **D3 (`VB200` — 1,020 real agent outputs with mechanical Lean 4 ground truth):**
   - `/Users/brandomiranda/veribench/experiments/200_vb255_master_contract_entailment_start_09Dec2026/results/paired.csv` (`255` tasks × `4` frontier solvers: `claude_code`, `codex`, `t2_fable51`, `t2_astra`).

## 2. Pre-Registered DT Gates & Falsification Thresholds

- **DT-A2 (Defect Density on `VB200`):** Measure exact `refuted` rate (expected `< 0.05`, sparse Regime B-adjacent) vs. `non-proved` rate (expected `>= 0.40`, dense Regime A). Backtest sublinear pass-rate estimation (`|p_hat - p_true| <= 0.10`) and solver ranking (`t2_fable51 > t2_astra`) across `q ∈ {10, 20, 40, 60, 80, 120}` (`seed = 20261214`, `n = 5,000` without-replacement resamples).
- **DT-A4 (Constant Sensitivity / Zero Blind Spots on `CINT10` & `TTJ28`):** **FALSIFIED** if any defect category with `n >= 10` has sensitivity $\hat{s}_c < 0.20$ OR if category spread $\max_c \hat{s}_c - \min_c \hat{s}_c \ge 0.30$.
- **DT-A5 (One-Sided Zero False-Positive Rate on `CINT10` & `TTJ28`):** **FALSIFIED** if pooled valid-item false-positive rate $\hat{\alpha} > 0.01$ (yielding implied 1-strike false-reject probability $1 - (1 - \hat{\alpha})^{91} > 0.60$).
- **DT-A6 (Parallel Independence & Multi-Family Ensembling on `CINT10` & `TTJ28`):** **FALSIFIED** if cross-family residual error correlation $\hat{\rho} > 0.10$ or within-judge repeat correlation exceeds cross-family correlation; report whether `Majority-2/3` or `Any-of-3 (OR)` improves sensitivity / signal gap $\hat{s} - \hat{\alpha}$.
- **Live Sublinear Backtest (`TTJ28`, `seed = 20261214`, `n = 5,000` trials per `(judge, q)`):** Compare Lean v1 1-strike vs. Lean v2 two-sided midpoint threshold auditing on 100%-valid (`0%` defective) and $\varepsilon = 0.30$ defective fleets across `q ∈ {5, 10, 20, 40, 60, 91}` under strict held-out `cv5_fold` calibration. Report empirical false-reject and false-accept rates with 95% Wilson CIs.

## 3. Lean 4 v2 Acceptance Criteria

- Pure Lean 4 (`leanprover/lean4:v4.36.0`) in `lean/SublinearOversight/TwoSided.lean`.
- Must pass `lake build` and `~/agents-config/skills/proof-lean-numeric/scripts/lean_check.py` with `"outcome": "passed"`, `0` `sorry`, `0` unnamed `example`, and axioms restricted to `{propext, Classical.choice, Quot.sound}`.
