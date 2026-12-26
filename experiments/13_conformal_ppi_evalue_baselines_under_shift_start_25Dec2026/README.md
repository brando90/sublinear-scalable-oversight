# Experiment 13: Modern Statistical Calibration and Sequential Baselines Under Multi-Class Shift

**Date:** 12-25-2026
**Status:** Pre-registered (`PROTOCOL.md` frozen before execution)
**Spend:** `$0.00` (local CPU replay on frozen real-judge datasets; fixed seed `20261225`)

## Question

Do modern finite-sample statistical calibration, inference, and sequential testing baselines—specifically **Task-Clustered Conformal Risk Control (CRC) with Bonferroni threshold adjustment**, **Prediction-Powered Inference (PPI)**, and **Sequential Anytime-Valid Betting Martingale (E-Value) auditing**—overcome the cross-class distribution-shift failures observed for plug-in and item-level Clopper–Pearson (CP) calibration in Experiment 11B?

## Hypothesis

- **H13A (In-distribution validity):** Task-clustered CRC + Bonferroni and sequential e-value auditing match or improve clean false-alarm control over plug-in and item-level CP across 90 task-disjoint in-distribution folds (`6` Lean-verified panels $\times$ `3` frontier judge families $\times$ `5` folds) and `P0` human ratings (`5` folds).
- **H13B (Cross-class shift vulnerability):** Because CRC, PPI, and e-value auditors all rely on exchangeability between the labeled calibration split and the test fleet, **all five** statistical baselines still suffer substantial failure or abstention rates across the 90 ordered cross-class transfers (failing when unseen defect classes shift outside calibration support), confirming that statistical calibration alone cannot substitute for mechanical $\alpha_{\mathrm{cert}} = 0$ witness verification under semantic shift.
- **H13C (Sequential stopping speedup):** On in-distribution defective fleets ($\varepsilon = 0.30$), anytime-valid e-value sequential auditing reduces average stopping time $\mathbb{E}[\tau]$ relative to fixed-budget conservative CP while maintaining $\le 5\%$ clean false alarms.

## Decision Criterion

Report exact pass / abstain / fail rates, clean false-alarm rate ($F$), defective detection rate ($D$), balanced error ($W = (1 - D + F)/2$), and mean query / stopping budget across all 5 methods on (i) 90 in-distribution folds, (ii) 90 ordered cross-class transfers, and (iii) `P0` human-rated VeriBench files (`5` folds). Retain all counterevidence prominently.
