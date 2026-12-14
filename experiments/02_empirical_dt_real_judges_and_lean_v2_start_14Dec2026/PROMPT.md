# Prompt: Experiment 02 — Empirical Differential Testing on Real Judges and Lean 4 v2 Closure

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/PROMPT.md>

**TLDR:** Execute Experiment 02 in `/Users/brandomiranda/sublinear-scalable-oversight` directly on `main` at `$0.00` spend by running empirical Differential Testing (DT) of Experiment 01's Lean 4 assumptions (`A2, A4, A5, A6`) against three frozen public datasets (`CINT10`, `TTJ28`, `VB200`), backtesting 1-strike vs. two-sided threshold sublinear auditing under 5-fold task-disjoint cross-validation, closing the DT $\to$ Lean 4 v2 loop in `lean/SublinearOversight/TwoSided.lean`, and verifying all proofs and tests before pushing to `origin/main`.

## Objective

Carry out `experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/` in `/Users/brandomiranda/sublinear-scalable-oversight` directly on `main` (never create branches or pull requests). Read `AGENTS.md`, `experiments/01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/dt_assumption_registry.md`, and `experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/PROTOCOL.md` first.

## Required Work

1. **Empirical Differential Testing (DT) on 3 frozen public datasets (read-only, record SHA-256 provenance, zero edits to sibling repos):**
   - **D1 (`CINT10`):** `/Users/brandomiranda/correlation-is-not-trust/experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results/{scores_astra_codex.csv,scores_opus55_claude.csv}` (`603` GPT-6 Astra + `585` Claude Opus 5.5 judgments on Lean-compiler-verified probes). Measure per-category sensitivity $\hat{s}_c$ on `BUG`, `WEAK`, `VAC`, `OVERC` (DT of `A4`), false-positive rate $\hat{\alpha}$ on verified-valid probes `ID1, ID2, FMT, RN_b, RN_d, VERB_GOLD` (DT of `A5`), implied 1-strike false-reject blowup at $q=91$, and cross-family correlation/ensembles (DT of `A6`) at cutoffs `score <= 3` (primary) and `score <= 4` (strict).
   - **D2 (`TTJ28`):** `/Users/brandomiranda/trustworthy-theorem-judges/experiments/28_multi_family_distributional_judge_and_open_weight_lora_on_new_ratings_start_26Nov2026/` (`175` real agent Lean files, `445` human ratings, 3 frontier LLM families `Gemini 4 Argon`, `Claude Opus 5.5`, `GPT-6 Astra`, plus `1,950` repeat-scoring rows in `judge_scores_h2_11-26-2026.csv`). Measure $\hat{s}$, $\hat{\alpha}$, within-judge repeat stability vs. cross-family residual correlation $\hat{\rho}$, and run a **live held-out 5-fold (`cv5_fold`) sublinear fleet-audit backtest** (`seed = 20261214`, `n = 5,000` trials) comparing Lean v1 1-strike vs. Lean v2 two-sided threshold auditing on 100%-valid and 30%-defective fleets across `q ∈ {5, 10, 20, 40, 60, 91}`.
   - **D3 (`VB200`):** `/Users/brandomiranda/veribench/experiments/200_vb255_master_contract_entailment_start_09Dec2026/results/paired.csv` (`1,020` real agent outputs = `255` tasks × `4` solvers). Measure real mechanical defect densities (`refuted` vs. `non-proved`, DT of `A2`) and backtest sublinear pass-rate estimation and solver ranking (`t2_fable51` vs. `t2_astra`) at `q ∈ {10, 20, 40, 60, 80, 120}`.
2. **Close the DT $\to$ Lean 4 v2 Loop (`lean/SublinearOversight/TwoSided.lean`):**
   - Prove `one_strike_false_reject_blowup` (showing why Lean v1 1-strike collapses on valid fleets whenever $\alpha > 0$).
   - Define exact integer binomial expectation `binomSumInt`, prove exact variance `binomSumInt_var`, Chebyshev inequality `binomSumInt_chebyshev`, and the two-sided midpoint threshold bounds (`two_sided_threshold_false_reject_bound`, `two_sided_threshold_false_accept_bound`, `two_sided_threshold_uniform_bound`) plus named concrete satisfiability witnesses.
   - Verify with `lake build` and `~/agents-config/skills/proof-lean-numeric/scripts/lean_check.py` (pinned `leanprover/lean4:v4.36.0`, zero `sorry`, core axioms only, save `results/lean_v2_check_receipt.json`).
3. **Artifacts, Verification & Push:**
   - Generate 3-panel figure `figures/empirical_dt_and_lean_v2.png` (`ax.grid(True)` on every subplot, 95% Wilson CIs, exact `n`, `seed = 20261214`).
   - Write deterministic `pytest` suite (`tests/test_exp02_empirical_dt_and_lean_v2.py`), `results.md`, update `experiments/README.md`, run all `pytest` suites, `cmp -s AGENTS.md CLAUDE.md`, local Markdown link checks, `git diff --check`, commit with explicit pathspecs, `git pull --rebase origin main`, and `git push origin main`.

## Binding Constraints

- `$0.00` paid API spend; read sibling repositories read-only and never modify them.
- Report `FALSIFIED` / `NOT_SUPPORTED` gates with the same prominence as `SUPPORTED` gates; never fabricate numbers.
- Commit straight to `main` (no branches or PRs), stage explicit paths only, and never commit secrets.

TL;DR: Runs zero-spend empirical Differential Testing of Lean v1 assumptions `A2/A4/A5/A6` on three real frozen datasets (`CINT10`, `TTJ28`, `VB200`), backtests 1-strike vs. two-sided sublinear auditing under held-out 5-fold CV, proves Lean 4 v2 exact Chebyshev two-sided bounds in `lean/SublinearOversight/TwoSided.lean` verified by `lean_check.py` and `pytest`, and pushes directly to `origin/main` using Codex `gpt-6-astra` (`ultra`) or Claude Code `claude-fable-5-1` (`max`).
