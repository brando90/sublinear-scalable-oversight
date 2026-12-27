# Experiment 17 Results — Identity-Aware Repeat Denoising vs. Persistent Clean FP (`P7`, `24` Tasks, `r = 5`)

- **Date:** 12-27-2026 | **Seed:** `20261227` | **Spend:** `$0.00` (`480` blinded fresh-session calls across 2 frontier families)
- **Gemini 4 Neon Medium:** Pooled single-call clean FPR `20.0%` (sens `100.0%`); homogeneous independent `r=5` unanimity predicts `0.032%`, yet empirical **`5/5` clean-FP rate is `4/24` (`16.7%`, 24-task boot 95% CI `[4.2%, 33.3%]`)**, with within-item clean ICC **`0.875`**.
- **GPT-6 Astra:** Pooled single-call clean FPR `90.0%` (sens `100.0%`); homogeneous independent `r=5` unanimity predicts `59.05%`, yet empirical **`5/5` clean-FP rate is `21/24` (`87.5%`, 24-task boot 95% CI `[75.0%, 100.0%]`)**, with within-item clean ICC **`0.776`**.
- **Note on budgets, theory & persistence:** Under homogeneous independent repeats (`0 < \alpha < \tilde{s} \le 1`), $(\tilde{s}/\alpha)^r \ge 200/\varepsilon$ is sufficient for simultaneous 95%/5% feasibility (`identity_aware_indep_joint_95` with $k=\lceil 1/(\varepsilon \tilde{s}^r)\rceil, m=5k$), analytically yielding $O(\varepsilon^{-(1+\gamma)}\log(1/\varepsilon))$ calls with $\gamma = \log(1/\tilde{s})/\log(\tilde{s}/\alpha)$ ($O((1/\varepsilon)\log(1/\varepsilon))$ at $\tilde{s}=1$). Empirical total-call budgets $q_{\mathrm{tot}} = r \cdot m$ are exact with-replacement binomial model budgets at $\varepsilon = 1\%$ (exceeding $N=10{,}000$, i.e., non-sublinear on a 10k fleet) compared against `P8` with-replacement CP95 (`342` pooled `46/48`, `322.9x`; `393` matched wrong-program `22/24`, `281.0x`). Five repeats falsify homogeneous independent repeats ($\hat{\alpha}_1^5 = 0.032\%$) over the $r=5$ horizon rather than proving an exact $p_i = 1$ limit as $r \to \infty$.

| Model | Rule | Clean FPR (Emp.) | Clean FPR (Indep. Pred.) | Def. Sens. | With-Repl. $q_{\mathrm{tot}} = r \cdot m$ ($\varepsilon=1\%$) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Gemini 4 | `r=1` single call | 6/24 (25.0%) | 20.0% | 24/24 (100.0%) | 36,461 |
| Gemini 4 | `r=3` majority | 5/24 (20.8%) | 10.40% | 24/24 (100.0%) | 86,670 |
| Gemini 4 | `r=5` unanimity | 4/24 (16.7%) | 0.032% | 24/24 (100.0%) | 110,435 |
| GPT-6 Astra | `r=1` single call | 21/24 (87.5%) | 90.0% | 24/24 (100.0%) | Infeas. (>200k items) |
| GPT-6 Astra | `r=3` majority | 22/24 (91.7%) | 97.20% | 24/24 (100.0%) | Infeas. (>200k items) |
| GPT-6 Astra | `r=5` unanimity | 21/24 (87.5%) | 59.05% | 24/24 (100.0%) | Infeas. (>200k items) |
| **P8 Lean Dual-Witness** | **Same 24 tasks (`K=1`)** | **0/24 (0.0%)** | **0.0% ($\alpha_{\mathrm{cert}}=0$)** | **95.8%–97.9% (22/24 matched WP)** | **342 (393 matched WP)** |
