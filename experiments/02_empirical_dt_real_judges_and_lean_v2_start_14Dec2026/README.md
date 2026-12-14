# Experiment 02: Empirical Differential Testing (DT) on Real Frontier Judges and Lean 4 v2 Two-Sided Auditor

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/README.md>
**Date:** 12-14-2026 (started `14Dec2026`, `America/Los_Angeles`)
**Status:** Active (`$0.00` paid API spend; read-only reuse of three frozen public local datasets)

## Research Question

When we apply Differential Testing (DT) to the formal assumptions (`A2, A4, A5, A6`) of Experiment 01's Lean 4 v1 theorems ([`../../lean/SublinearOversight/Core.lean`](../../lean/SublinearOversight/Core.lean)) against **real AI agent outputs, real human ratings, and real frontier Large Language Model (LLM) judges**, which assumptions fail—and can we immediately close the DT $\to$ Lean loop by machine-checking Lean 4 v2 theorems that survive those real-world failures?

## Deliverables & Navigation

- Reusable worker prompt: [`PROMPT.md`](PROMPT.md)
- Pre-registered protocol: [`PROTOCOL.md`](PROTOCOL.md)
- Empirical DT & held-out sublinear backtest script: [`scripts/run_empirical_dt.py`](scripts/run_empirical_dt.py)
- Input SHA-256 provenance & empirical receipts: [`results/input_provenance.json`](results/input_provenance.json), [`results/empirical_dt_results.json`](results/empirical_dt_results.json)
- 3-panel empirical figure: [`figures/empirical_dt_and_lean_v2.png`](figures/empirical_dt_and_lean_v2.png)
- Lean 4 v2 two-sided threshold proofs & axiom receipt: [`../../lean/SublinearOversight/TwoSided.lean`](../../lean/SublinearOversight/TwoSided.lean), [`results/lean_v2_check_receipt.json`](results/lean_v2_check_receipt.json)
- Deterministic unit tests: [`tests/test_exp02_empirical_dt_and_lean_v2.py`](tests/test_exp02_empirical_dt_and_lean_v2.py)
- Full results & verdicts: [`results.md`](results.md)
