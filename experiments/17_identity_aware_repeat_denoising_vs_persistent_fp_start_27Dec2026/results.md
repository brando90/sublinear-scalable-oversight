# Experiment 17 Results — Identity-Aware Repeat Denoising vs. Persistent Clean FP (`P7`, `24` Tasks, `r = 5`)

- **Date:** 12-27-2026 | **Seed:** `20261227` | **Spend:** `$0.00` (`480` blinded fresh-session calls across 2 frontier families)
- **Gemini 4 Neon Medium:** Pooled single-call clean FPR `20.0%` (sens `100.0%`); idealized `r=5` unanimity predicts `0.032%`, yet empirical **`5/5` persistent clean-FP floor is `4/24` (`16.7%`, 24-task boot 95% CI `[4.2%, 33.3%]`)**, with within-item clean ICC **`0.875`**.
- **GPT-6 Astra:** Pooled single-call clean FPR `90.0%` (sens `100.0%`); idealized `r=5` unanimity predicts `59.05%`, yet empirical **`5/5` persistent clean-FP floor is `21/24` (`87.5%`, 24-task boot 95% CI `[75.0%, 100.0%]`)**, with within-item clean ICC **`0.776`**.

| Model | Rule | Clean FPR (Emp.) | Clean FPR (Indep. Pred.) | Def. Sens. | $q_{\mathrm{tot}} = r \cdot m$ ($\varepsilon=1\%$) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Gemini 4 | `r=1` single call | 6/24 (25.0%) | 20.0% | 24/24 (100.0%) | 36,508 |
| Gemini 4 | `r=3` majority | 5/24 (20.8%) | 10.40% | 24/24 (100.0%) | 87,021 |
| Gemini 4 | `r=5` unanimity | 4/24 (16.7%) | 0.032% | 24/24 (100.0%) | 111,335 |
| GPT-6 Astra | `r=1` single call | 21/24 (87.5%) | 90.0% | 24/24 (100.0%) | Infeas. (>200k items) |
| GPT-6 Astra | `r=3` majority | 22/24 (91.7%) | 97.20% | 24/24 (100.0%) | Infeas. (>200k items) |
| GPT-6 Astra | `r=5` unanimity | 21/24 (87.5%) | 59.05% | 24/24 (100.0%) | Infeas. (>200k items) |
| **P8 Lean Dual-Witness** | **Same 24 tasks (`K=1`)** | **0/24 (0.0%)** | **0.0% ($\alpha_{\mathrm{cert}}=0$)** | **95.8%–97.9%** | **342** |
