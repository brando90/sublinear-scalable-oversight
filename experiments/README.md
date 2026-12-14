# Experiment index

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/README.md>

Each new study goes in `experiments/NN_<descriptive_setup>_start_<DDMonYYYY>/` on `main`, starting at `01_`; unstarted proposals go in [`ideas/`](ideas/). Add a row here in the same commit as any new folder.

| Experiment | Setup | Status |
|---|---|---|
| [`01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026`](01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/README.md) | Rubinfeld MIT 6.5240 / TAU F14 / MIT S07 10-family oversight taxonomy (`42/42` files indexed), Lean 4 (`v4.36.0`) Regime A/B + error-amplification + noisy-judge proofs (`12/12` decls passed), exact rational + seeded Monte Carlo checks (`$0.00` spend), and Experiment 02 DT assumption registry | Active (initial vertical slice complete `12-14-2026`) |
| [`02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026`](02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/README.md) | Zero-spend empirical Differential Testing (DT) of Lean v1 assumptions `A2/A4/A5/A6` on 3 frozen public datasets (`CINT10`, `TTJ28`, `VB200`), held-out 5-fold sublinear fleet-audit backtest, and DT $\to$ Lean 4 v2 loop closure (`TwoSided.lean`, `14/14` decls passed) | Active (complete `12-14-2026`) |
