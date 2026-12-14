# Pre-Registered Protocol: Experiment 05 (`05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026`)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026/PROTOCOL.md>
**Frozen date:** 12-14-2026 (`America/Los_Angeles`) — written prior to running scripts or Lean 4 v4 checks.
**Budget:** `$0.00` paid API spend (`seed = 20261214`, `n_trials = 5,000`).

## Part A: Equal-Budget Correlated Spec-Judge Allocation (`TTJ28` Real 3-Family Panel)

- **Data (read-only):** `TTJ28` (`175` real agent Lean files, `445` human ratings, 3 frontier LLM spec judges `Gemini 4 Argon`, `Claude Opus 5.5`, `GPT-6 Astra`; primary split `n = 41` defective `human_mean <= 2.5` vs. `n = 96` valid `human_mean >= 4.5`; held-out 5-fold `cv5_fold` threshold calibration; $\varepsilon = 0.30$ defective spec fleet vs. `0%` valid fleet).
- **Fixed call budgets:** $C_{\text{calls}} \in \{15, 30, 60, 90, 150\}$.
  - **Strategy 1 (`Ensemble-3x`, `Majority-2/3`):** Uses $M = 3$ correlated frontier judges on $q = C_{\text{calls}} / 3$ specs.
  - **Strategy 2 (`Spread-1x`, each single frontier judge):** Uses `1` judge on $q = C_{\text{calls}}$ distinct specs (two-sided midpoint threshold).
- **Metric:** Balanced audit error `0.5 * (false_reject + false_accept)` (range `[0, 1]`, lower is better), plus separate false-reject and false-accept rates with 95% Wilson CIs, and empirical Design Effect $\text{DEFF} = 1 + (M - 1)\bar{\rho}$ and $M_{\text{eff}} = M / \text{DEFF}$.

## Part B: Sublinear Distribution-Shift Auditing (Rubinfeld Family 5)

- **Three real specification-score distribution pairs:**
  1. `CINT10` (`gpt-6-astra` 6-bin discrete `{0..5}` score distribution on verified-valid specs [$n=148$] vs. 30%-defective mixture [$0.70 \cdot P_{\text{valid}} + 0.30 \cdot P_{\text{defect}}$]).
  2. `TTJ28` (`gemini-4-argon` 6-bin `{0..5}` score distribution on `old` cohort [$n=75$] vs. `new` cohort [$n=100$]).
  3. `VB200` (3-bin mechanical outcome distribution `{proved, unresolved, refuted}`: `t2_fable51` [$n=255$] vs. `t2_astra` [$n=255$]).
- **Tester:** Total variation ($L_1 / 2$) empirical closeness statistic calibrated via `5,000` null draws to $\le 5\%$ false-alarm rate; measure detection power across $q \in \{5, 10, 20, 40, 60, 90\}$ (`n_trials = 5,000`, `seed = 20261214`).

## Part C: Lean 4 v4 Acceptance Criteria (`lean/SublinearOversight/Correlated.lean`)

Pure Lean 4 (`leanprover/lean4:v4.36.0`), zero `sorry`/`admit`, zero unnamed `example`, `lake build` + `lean_check.py` exit `0` with `"outcome": "passed"` and axioms within `{propext, Classical.choice, Quot.sound}`.
