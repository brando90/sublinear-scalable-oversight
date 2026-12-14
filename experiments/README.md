# Experiment index

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/README.md>

Each new study goes in `experiments/NN_<descriptive_setup>_start_<DDMonYYYY>/` on `main`, starting at `01_`; unstarted proposals go in [`ideas/`](ideas/). Add a row here in the same commit as any new folder.

| Experiment | Setup | Status |
|---|---|---|
| [`01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026`](01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/README.md) | Rubinfeld MIT 6.5240 / TAU F14 / MIT S07 10-family oversight taxonomy (`42/42` files indexed), Lean 4 (`v4.36.0`) Regime A/B + error-amplification + noisy-judge proofs (`12/12` decls passed), exact rational + seeded Monte Carlo checks (`$0.00` spend), and Experiment 02 DT assumption registry | Active (initial vertical slice complete `12-14-2026`) |
| [`02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026`](02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/README.md) | Zero-spend empirical Differential Testing (DT) of Lean v1 assumptions `A2/A4/A5/A6` on 3 frozen public datasets (`CINT10`, `TTJ28`, `VB200`), held-out 5-fold sublinear fleet-audit backtest, and DT $\to$ Lean 4 v2 loop closure (`TwoSided.lean`, `14/14` decls passed) | Active (complete `12-14-2026`) |
| [`03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026`](03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/README.md) | Spec-only (proof-bodies-stripped) Parnas–Ron dependency-radius audit on `1,264` public VeriBench Lean 4 files (`896` gold + `368` agent) testing `A1` + Lean 4 v3 `LocalBall.lean` (`9/9` decls passed) | Active (complete `12-14-2026`) |
| [`04_delegated_spec_witness_amplification_start_14Dec2026`](04_delegated_spec_witness_amplification_start_14Dec2026/README.md) | TAU F14 Lec 12 delegated-computation spec-witness prototypes on `50` multi-theorem VeriBench Lean files (bidirectional pointer table) + `16` real pure-Python VeriBench tasks (`160` mutants, `62.5%` amplification on 1 dropped clause) | Active (complete `12-14-2026`) |
| [`05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026`](05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026/README.md) | Equal-budget correlated spec-judge allocation on `TTJ28` (`DEFF=2.55`, `M_eff=1.18`), Rubinfeld Family 5 sublinear distribution-shift audit, and Lean 4 v4 `Correlated.lean` (`7/7` decls passed) | Active (complete `12-14-2026`) |
| [`06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026`](06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/README.md) | Anarres allocation under partial prompt and environment audits, robust winner bounds and formal-verification readiness | Pre-registered 12-14-2026 |
