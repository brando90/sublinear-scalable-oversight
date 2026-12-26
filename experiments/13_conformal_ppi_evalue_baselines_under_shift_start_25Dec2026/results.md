# Experiment 13 Results: Modern Statistical Calibration and Sequential Baselines Under Shift

**Date:** 12-25-2026 | **Seed:** `20261225` | **Spend:** `$0.00` (local CPU replay on frozen datasets; `N_MC = 5,000` draws)
**Script:** [run_exp13.py](scripts/run_exp13.py) | **Tests:** [test_exp13.py](tests/test_exp13.py) (`3/3` passed)
**Figure:** [exp13_modern_baselines.pdf](figures/exp13_modern_baselines.pdf) | **Summary receipt:** [summary.json](results/summary.json)

## Protocol Amendments (Recorded Following Stage 3A/3B QA)

1. Method M3 is accurately named **Task-Clustered RCPS / Learn-Then-Test (LTT) + Bonferroni** (Bates et al., 2021; Hoeffding–KL bounds over task-cluster means) with proper $\delta$-splitting: $\delta_{\mathrm{cal}} = 0.025 / (3 \times 9)$ across 9 candidate thresholds and 3 simultaneous bounds $(\hat{a}_0^{\mathrm{hi}}, \hat{a}_0^{\mathrm{lo}}, \hat{s}^{\mathrm{lo}})$, and $\delta_{\mathrm{dep}} = 0.025$ for deployment risk (total $\le 0.05$).
2. Method M4 is accurately named **Clean-Centered Task-Clustered Score-Rectifier $t$-Test** (a PPI-style continuous score rectifier centered on clean training tasks using finite-sample Student-$t$ critical value $t_{0.95, m_{\mathrm{tasks}}-1}$, rather than claiming target-distribution labeled PPI).
3. Method M5 (**Sequential Anytime-Valid E-Value**) uses the same $\delta$-split ($\delta_{\mathrm{cal}} = 0.025/27$, stopping threshold $E_t \ge 1/0.025 = 40$) and `5,000` Monte Carlo draws per fold/transfer.

## Main Findings (Gate: $\varepsilon = 0.30$, $D \ge 95\%$, $F \le 5\%$, $W \le 5\%$, $q_{\max} = 512$)

1. **Rigorous $\delta$-split task-clustered RCPS/LTT + Bonferroni exposes a severe finite-task feasibility cliff:**
   On 80% in-distribution training folds (`~12–32` tasks per fold), enforcing simultaneous task-cluster $\delta$-split calibration forces **`90/90` abstentions** at $q_{\max} = 512$ (`task_rcps_bonf`), while **Sequential E-Values** decide `12/90` folds with **`12/12 (100%)` pass (`0` FP fails, mean $F = 0.00\%$, mean $D = 99.94\%$, mean $\mathbb{E}[\tau] = 146.1$)** and honestly abstain on `78/90`.
2. **Every black-box statistical baseline still fails `18.8%–61.8%` of decided cross-class shifts:**
   Across the 90 ordered cross-class transfers (7 Lean-verified panels, 3 frontier families), Task-Clustered RCPS + Bonferroni decides `48/90` (mean $q = 451.5$) and **fails `12/48` (`25.0%`, mean $F = 16.67\%$)**; Sequential E-Values decide `48/90` (defective-fleet mean $\mathbb{E}[\tau] = 115.2$, `3.92×` faster than RCPS on defective fleets; clean fleets run to $q_{\max} = 512$) and **fail `9/48` (`18.8%`, mean $F = 8.48\%$)**; and the Score-Rectifier $t$-Test fails **`47/76` (`61.8%`, mean $F = 44.85\%$)**. On `P0` human ratings (`15` judge-folds), all three finite-sample methods honestly abstain `15/15`, while plug-in (`6/15`) and score-rectifier $t$-test (`6/15`) fail `60%` of folds.

## Summary Table

| Regime | Method | Pass / Decided | Abstain | Fail / Decided | FP Fails | Mean $F$ | Mean $D$ | Mean $q$ / $\mathbb{E}[\tau]$ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Multi-class ID (90) | Plug-in | 82/90 (91.1%) | 0/90 | 8/90 (8.9%) | 3 | 2.10% | 95.78% | 9.57 |
| Multi-class ID (90) | Item CP | 85/90 (94.4%) | 0/90 | 5/90 (5.6%) | 3 | 0.63% | 96.77% | 47.33 |
| Multi-class ID (90) | Task RCPS + Bonf. ($\delta$-split) | 0/0 | 90/90 | 0/0 | 0 | — | — | — |
| Multi-class ID (90) | Score-Rectifier $t$-Test | 68/90 (75.6%) | 0/90 | 22/90 (24.4%) | 17 | 8.17% | 98.88% | 31.78 |
| Multi-class ID (90) | **E-Value (Seq., $\delta$-split)** | **12/12 (100.0%)** | 78/90 | **0/12 (0.0%)** | **0** | **0.00%** | **99.94%** | **146.13** |
| Cross-class (90) | Plug-in | 56/84 (66.7%) | 6/90 | 28/84 (33.3%) | 20 | 17.72% | 91.25% | 12.19 |
| Cross-class (90) | Item CP | 57/76 (75.0%) | 14/90 | 19/76 (25.0%) | 14 | 18.27% | 96.49% | 34.63 |
| Cross-class (90) | Task RCPS + Bonf. ($\delta$-split) | 36/48 (75.0%) | 42/90 | **12/48 (25.0%)** | 8 | 16.67% | 94.73% | 451.50 |
| Cross-class (90) | Score-Rectifier $t$-Test | 29/76 (38.2%) | 14/90 | **47/76 (61.8%)** | 38 | 44.85% | 95.33% | 31.18 |
| Cross-class (90) | E-Value (Seq., $\delta$-split) | 39/48 (81.3%) | 42/90 | **9/48 (18.8%)** | 5 | 8.48% | 91.72% | 115.21 |
| P0 Human (15) | Plug-in / Score-Rect. $t$ | 6/15 / 6/15 | 0/15 | 9/15 / 9/15 | 2 / 2 | 11.1% / 3.7% | 74.6% / 84.9% | 78.2 / 57.7 |
| P0 Human (15) | Item CP / RCPS / E-Val | 0/0 | 15/15 | 0/0 | 0 | — | — | — |
