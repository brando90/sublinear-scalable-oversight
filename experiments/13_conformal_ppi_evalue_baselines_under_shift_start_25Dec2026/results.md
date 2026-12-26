# Experiment 13 Results: Modern Statistical Calibration and Sequential Baselines Under Shift

**Date:** 12-25-2026 | **Seed:** `20261225` | **Spend:** `$0.00` (local CPU replay on frozen datasets)
**Script:** [run_exp13.py](scripts/run_exp13.py) | **Tests:** [test_exp13.py](tests/test_exp13.py) (`3/3` passed)
**Figure:** [exp13_modern_baselines.pdf](figures/exp13_modern_baselines.pdf) | **Summary receipt:** [summary.json](results/summary.json)

## Main Findings (Gate: $\varepsilon = 0.30$, $D \ge 95\%$, $F \le 5\%$, $W \le 5\%$, $q_{\max} = 512$)

1. **H13A (`SUPPORTED`) — Task-Clustered CRC + Bonferroni and Sequential E-Values achieve `100%` (`56/56`) in-distribution validity:**
   Eliminating within-task dependence and applying Bonferroni multiplicity control over the 9 candidate thresholds removes all `3/90` false-positive failures and all `5/90` total failures of item-level Clopper–Pearson on decided folds (`mean F = 0.00%`, `mean D = 99.90%–100.00%`, abstaining honestly on `34/90` low-task-count folds).
2. **H13C (`SUPPORTED`) — Sequential E-Values cut in-distribution stopping time by `3.75×`:**
   Against fixed-budget Task-Clustered CRC + Bonferroni (`mean q = 218.61`), the anytime-valid Kelly-betting e-process stops in `mean E[tau] = 58.34` queries on defective fleets while maintaining `0/56` false-positive failures and `mean D = 100.00%`.
3. **H13B (`SUPPORTED`) — Every black-box statistical baseline still fails `24.1%–61.8%` of decided cross-class shifts:**
   Across the exact 90 ordered cross-class transfers (7 Lean-verified panels, 3 frontier judge families), Task-Clustered CRC + Bonferroni still fails `12/48` (`25.0%`, `mean F = 16.67%`), Sequential E-Values fail `13/54` (`24.1%`, `mean F = 11.42%`), and clean-centered Prediction-Powered Inference (PPI) fails `47/76` (`61.8%`, `mean F = 45.22%`). On `P0` human ratings (`15` judge-folds), all three finite-sample methods honestly abstain `15/15`, while plug-in (`6/15`) and PPI (`7/15`) fail over half of folds.

## Summary Table

| Regime | Method | Pass / Decided | Abstain | Fail / Decided | FP Fails | Mean $F$ | Mean $D$ | Mean $q$ / $\mathbb{E}[\tau]$ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Multi-class ID (90) | Plug-in | 82/90 (91.1%) | 0/90 | 8/90 (8.9%) | 3 | 2.10% | 95.78% | 9.57 |
| Multi-class ID (90) | Item CP | 85/90 (94.4%) | 0/90 | 5/90 (5.6%) | 3 | 0.63% | 96.77% | 47.33 |
| Multi-class ID (90) | **Task CRC + Bonf.** | **56/56 (100.0%)** | 34/90 | **0/56 (0.0%)** | **0** | **0.00%** | 99.90% | 218.61 |
| Multi-class ID (90) | PPI (Clean-Centered) | 70/90 (77.8%) | 0/90 | 20/90 (22.2%) | 17 | 8.71% | 98.96% | 31.07 |
| Multi-class ID (90) | **E-Value (Seq.)** | **56/56 (100.0%)** | 34/90 | **0/56 (0.0%)** | **0** | **0.00%** | **100.00%** | **58.34** |
| Cross-class (90) | Plug-in | 56/84 (66.7%) | 6/90 | 28/84 (33.3%) | 20 | 17.72% | 91.25% | 12.19 |
| Cross-class (90) | Item CP | 57/76 (75.0%) | 14/90 | 19/76 (25.0%) | 14 | 18.27% | 96.49% | 34.63 |
| Cross-class (90) | Task CRC + Bonf. | 36/48 (75.0%) | 42/90 | **12/48 (25.0%)** | 8 | 16.67% | 96.30% | 103.75 |
| Cross-class (90) | PPI (Clean-Centered) | 29/76 (38.2%) | 14/90 | **47/76 (61.8%)** | 38 | 45.22% | 95.45% | 30.71 |
| Cross-class (90) | E-Value (Seq.) | 41/54 (75.9%) | 36/90 | **13/54 (24.1%)** | 9 | 11.42% | 93.83% | 70.44 |
| P0 Human (15) | Plug-in | 6/15 (40.0%) | 0/15 | 9/15 (60.0%) | 2 | 11.10% | 74.60% | 78.20 |
| P0 Human (15) | PPI (Clean-Centered) | 7/15 (46.7%) | 0/15 | 8/15 (53.3%) | 2 | 3.68% | 85.86% | 50.27 |
| P0 Human (15) | Item CP / CRC / E-Val | 0/0 | 15/15 | 0/0 | 0 | — | — | — |
