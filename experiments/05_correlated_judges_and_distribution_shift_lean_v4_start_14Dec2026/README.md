# Experiment 05: Correlated Multi-Family Spec Judges (Closing `A6`), Distribution-Shift Auditing (Rubinfeld Family 5), and Lean 4 v4 (`Correlated.lean`)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026/README.md>
**Date:** 12-14-2026 (started `14Dec2026`, `America/Los_Angeles`)
**Status:** Active (`$0.00` paid API spend; read-only reuse of frozen `TTJ28`, `CINT10`, and `VB200` public datasets)

## Research Questions

1. **Part A (Closing Exp 02's falsified `A6`):** Given that distinct frontier Large Language Model (LLM) specification judges (`Gemini 4 Argon`, `Claude Opus 5.5`, `GPT-6 Astra`) share **`0.70–0.91` residual error correlation** on `TTJ28`, how should an overseer allocate a fixed budget of $C_{\text{calls}}$ LLM-judge calls: put all $M = 3$ correlated judges onto $C_{\text{calls}} / 3$ sampled specs, OR spread `1` judge across $C_{\text{calls}}$ distinct sampled specs?
2. **Part B (Rubinfeld Family 5 — Distribution Testing):** How many sublinear draws $q \ll N$ are needed to detect real distributional shifts in agent specification-coverage scores (`TTJ28`, `CINT10`, `VB200`) using $L_1$/$L_2$ closeness testing?
3. **Part C (Lean 4 v4 `Correlated.lean`):** Machine-check the irreducible covariance variance floor and the exact theorem proving that spreading fixed judge calls across distinct specs strictly beats ensembling positively correlated judges on the same spec.
