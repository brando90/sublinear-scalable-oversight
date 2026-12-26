# Frozen Protocol — Experiment 13 (`13_conformal_ppi_evalue_baselines_under_shift_start_25Dec2026`)

- **Frozen on:** 12-25-2026 (committed to `origin/main` before running `scripts/run_exp13.py`)
- **Seed:** `20261225`
- **Paid API budget:** `$0.00` (frozen local datasets only)
- **Target audit gate:** $\varepsilon = 0.30$ defective fleet prevalence, detection $D \ge 0.95$, clean false-alarm rate $F \le 0.05$, balanced error $W = (1 - D + F)/2 \le 0.05$, maximum budget $q_{\max} = 512$.

## Datasets & Splits

1. **Multi-class Lean-verified panels (`TTJ54`, `TTJ60`, `TTJ62`, `TTJ63`, `TTJ68`, `TTJ70`, `TTJ79`):**
   - **In-distribution 5-fold task-disjoint CV (90 folds):** `6` panels (`TTJ54/60/62/63/68/70`) $\times$ `3` frontier judge families $\times$ `5` task-disjoint folds.
   - **Cross-class transfer (90 ordered pairs):** `6` panels $\times$ `5` unseen target panels $\times$ `3` shared judge families (including `TTJ79` wrong-program completeness).
2. **Human-rated VeriBench specifications (`P0`, Exp 09/10 `137` extreme files across `46` tasks, `5` task-disjoint folds):**
   - Evaluated across `gemini-4-argon`, `claude-opus-5-5`, and `gpt-6-astra` (`15` judge-fold cells).

## Five Methods Compared Head-to-Head

1. **`plugin`:** Exp 11B training point-rate calibration over $\tau \in \{0.1, \dots, 0.9\}$.
2. **`item_cp`:** Exp 11B item-level one-sided 95% Clopper–Pearson conservative calibration.
3. **`task_crc_bonf` (Task-Clustered Conformal Risk Control + Bonferroni):**
   - Aggregates binary flags at the **task cluster** level (one average clean-FPR and defect-TPR score per task cluster, eliminating within-task item dependence).
   - Computes finite-sample task-cluster upper bound on clean risk $\hat{a}_0^{\mathrm{hi}}$ (Hoeffding–Bentkus / Clopper–Pearson at level $\delta' = 0.05 / 9$ for Bonferroni multiplicity across 9 thresholds $\tau$) and lower bound on defect recall $\hat{s}^{\mathrm{lo}}$ (and clean lower bound $\hat{a}_0^{\mathrm{lo}}$) at level $\delta' = 0.05 / 9$.
   - Selects minimum $(q, k)$ with $q \le 512$ clearing $F(q, k; \hat{a}_0^{\mathrm{hi}}) \le 0.05$ and $D(q, k; \varepsilon \hat{s}^{\mathrm{lo}} + (1-\varepsilon)\hat{a}_0^{\mathrm{lo}}) \ge 0.95$; abstains if infeasible.
4. **`ppi_ci` (Prediction-Powered Inference, Angelopoulos et al. 2023):**
   - Uses continuous judge defect score $f(x) = 1 - p(x) \in [0, 1]$ as the ML prediction for true defect indicator $Y_{\mathrm{def}} = 1 - y \in \{0, 1\}$.
   - On the labeled calibration split (grouped by task cluster), estimates the rectifier mean $\hat{\Delta}_{\mathrm{rect}} = \bar{Y}_{\mathrm{def}} - \bar{f}$ and task-clustered standard error $\hat{\sigma}_{\mathrm{rect}}$.
   - Evaluates on clean ($\varepsilon = 0$) and defective ($\varepsilon = 0.30$) test fleets of size $q$ (choosing $q \le 512$ needed for 95% power under training variance, or abstaining if rectifier variance alone exceeds $\varepsilon / (z_{0.95} + z_{0.95})$): forms the one-sided 95% PPI lower confidence bound $\hat{\varepsilon}_{\mathrm{PPI}} - z_{0.95} \sqrt{\hat{\sigma}_{\mathrm{rect}}^2 + \hat{\sigma}_f^2 / q}$ and rejects clean iff the lower bound $> 0$ (evaluated via 2,000 deterministic Monte Carlo fleet draws per fold/transfer).
5. **`evalue_seq` (Sequential Anytime-Valid Betting Martingale / E-Value, Waudby-Smith & Ramdas 2024):**
   - Uses the task-clustered CP bounds $(\hat{a}_0^{\mathrm{hi}}, p_{\mathrm{mix}}^{\mathrm{lo}})$ (abstaining if $p_{\mathrm{mix}}^{\mathrm{lo}} \le \hat{a}_0^{\mathrm{hi}}$).
   - Runs the nonnegative betting e-process $E_t = \prod_{i=1}^t (1 + \lambda (Z_i - \hat{a}_0^{\mathrm{hi}}))$ with optimal Kelly-clipped bet $\lambda = \min\bigl(\frac{p_{\mathrm{mix}}^{\mathrm{lo}} - \hat{a}_0^{\mathrm{hi}}}{\hat{a}_0^{\mathrm{hi}}(1 - \hat{a}_0^{\mathrm{hi}}) + 0.05},\, \frac{0.9}{\max(\hat{a}_0^{\mathrm{hi}}, 10^{-6})}\bigr)$ so $E_t \ge 0$ and $\mathbb{E}_{H_0}[E_t] \le 1$ at every stopping time.
   - Stops and rejects immediately when $E_t \ge 1/\delta = 20$; accepts if $t = 512$ is reached without crossing $20$. Evaluated over 2,000 deterministic Monte Carlo fleet draws per fold/transfer, reporting exact $F$, $D$, $W$, pass rate, abstain rate, and mean stopping time $\mathbb{E}[\tau]$.
