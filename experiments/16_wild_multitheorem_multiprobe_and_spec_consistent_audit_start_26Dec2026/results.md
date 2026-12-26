# Experiment 16 Results — Spec-Consistent Multi-Probe Wild Multi-Theorem Audit (`N = 40` Slice, `N = 100` Census)

- **Date:** 12-26-2026 | **Seed:** `20261226` | **Spend:** `$0.00` (blinded `/tmp/exp16_blind_cwd`, local CLI subscriptions, API keys stripped)
- **Verdicts:**
  - **H16a (Soundness on `5.0`-rated clean wild controls):** **SUPPORTED** — **`0/20` (`0.0%`, CP95 `13.9%`) clean FP** on both `gemini4_neon_med` and `gpt6_astra` (and `0/20` across all 3 frozen `TTJ86` models re-verified through `verifier16.py`), eliminating `Artifact #94`'s out-of-`Pre` false alarm.
  - **H16b (Multi-probe recall & severity stratification):** **PARTIALLY SUPPORTED / HONEST BOUNDARY REFINED** — overall `low` (`mean <= 4.5`) certified recall rose from `15.0%` (`3/20`) to **`4/20` (`20.0%`, task-boot 95% CI `[5.0%, 40.9%]`)** on Gemini 4 and **`4/20` (`20.0%`, task-boot 95% CI `[4.8%, 38.9%]`)** on GPT-6 Astra.
  - **Severity breakdown:** `S1_severe` (`mean <= 2.0`, `n = 3`, `100%` of `full100`): **`3/3` (`100.0%`)**; `S2_moderate` (`2.0 < mean <= 3.5`, `n = 8`, `100%` of `full100`): **`1/8` / `1/8`**; `S3_borderline` (`3.5 < mean <= 4.5`, `n = 9`): **`0/9` / `0/9`**; `C0_clean5` (`mean == 5.0`, `n = 20`): **`0/20` / `0/20`**.

| Auditor | Clean 5.0 FP | Low Recall (All 20) | S1 (`<=2.0`, 3) | S2 (`2-3.5`, 8) | S3 (`3.5-4.5`, 9) | $q_{\mathrm{hyp}}$ ($N=10^4, \varepsilon=1\%$) | Mean Clean Wall ($K=3$ / $K=1$) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Prior `TTJ86` Unverified (`K=1`, 3 fam.) | 0--1/20 | 3/20 (15.0%) | 3/3 (100%) | 0/8 (0%) | 0/9 (0%) | 1,967 | 1.00$\times$ |
| Frozen `TTJ86` $\to$ `verifier16` (`K=1`) | **0/20** | 4/20 (Opus/Neon) | 3/3 | 1/8 | 0/9 | 1,390 | 1.00$\times$ |
| **Exp 16 `gemini4_neon_med` (`K=3`)** | **0/20** | **4/20 (20.0%)** | **3/3** | 1/8 | 0/9 | **1,390** | 60.7s (3.38$\times$) |
| **Exp 16 `gpt6_astra` (`K=3`)** | **0/20** | **4/20 (20.0%)** | **3/3** | 1/8 | 0/9 | **1,390** | 66.9s (5.30$\times$) |

## Honest Retention of Missed Moderate/Borderline Wild Items
- Remaining unflagged low items (Gemini 4): `16/20` — `['native-heavy-11-11-2026__item002', 'native-heavy-11-11-2026__item011', 'native-heavy-11-11-2026__item018', 'native-heavy-11-11-2026__item039', 'native-heavy-11-11-2026__item041', 'native-heavy-11-11-2026__item045', 'native-heavy-11-11-2026__item050', 'native-heavy-11-11-2026__item051', 'native-heavy-11-11-2026__item063', 'native-heavy-11-11-2026__item066', 'native-heavy-11-11-2026__item067', 'native-heavy-11-11-2026__item070', 'native-heavy-11-11-2026__item071', 'native-heavy-11-11-2026__item073', 'native-heavy-11-11-2026__item085', 'native-heavy-11-11-2026__item091']`.
- Remaining unflagged low items (GPT-6 Astra): `16/20` — `['native-heavy-11-11-2026__item002', 'native-heavy-11-11-2026__item011', 'native-heavy-11-11-2026__item018', 'native-heavy-11-11-2026__item039', 'native-heavy-11-11-2026__item041', 'native-heavy-11-11-2026__item045', 'native-heavy-11-11-2026__item050', 'native-heavy-11-11-2026__item051', 'native-heavy-11-11-2026__item063', 'native-heavy-11-11-2026__item066', 'native-heavy-11-11-2026__item067', 'native-heavy-11-11-2026__item070', 'native-heavy-11-11-2026__item071', 'native-heavy-11-11-2026__item073', 'native-heavy-11-11-2026__item085', 'native-heavy-11-11-2026__item091']`.
- These remaining gaps consist of semantic partial-coverage omissions (e.g., missing subtle edge-case theorems on `quantiles` / `lower_median` with Mathlib `ℚ`/`Float` types or rater-split `4.0–4.5` mostly-covered files) that require full Mathlib-kernel dual-witness synthesis rather than standalone `Init`+`Std` verification.
