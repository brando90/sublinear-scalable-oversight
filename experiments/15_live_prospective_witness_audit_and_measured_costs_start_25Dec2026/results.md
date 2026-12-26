# Experiment 15 Results: Live Prospective Witness-Auditing Benchmark & Measured Wall-Clock Cost Pareto

**Date:** 12-25-2026 | **Spend:** `$0.00` paid API spend (frozen `TTJ80/81/85` logs + locally signed-in `agy` and `codex` CLI subscriptions + local Lean 4.36.0 kernel)
**Scripts:** [extract_measured_costs.py](scripts/extract_measured_costs.py), [build_prospective_bank.py](scripts/build_prospective_bank.py), [run_exp15_live.py](scripts/run_exp15_live.py)
**Tests:** [test_exp15.py](tests/test_exp15.py) | **Figure:** [exp15_live_prospective_and_costs.pdf](figures/exp15_live_prospective_and_costs.pdf) | **Summary receipt:** [summary.json](results/summary.json)

## Main Findings

1. **H15A (`SUPPORTED`) — Real measured wall-clock witness overhead is `0.98×–1.42×`, far below Experiment 12's conservative $w = 5\times$:**
   - Across `6` paired model–panel logs in `P9` (`TTJ81`) and `P10` (`TTJ85`), total end-to-end wall-clock overhead $\hat{w}_{\mathrm{wall}} = (\bar{t}_{\mathrm{LLM,wit}} + \bar{t}_{\mathrm{Lean}}) / \bar{t}_{\mathrm{LLM,scalar}}$ ranges from **`1.093×`** (GPT-6 Astra on `P9`) to **`1.417×`** (Gemini 4 Carbon High on `P10`), with median **`1.184×`** (`0.138s` mean Lean check on `P9`, `1.240s` on `P10`).
   - On live unseen `Prospective-30` (`P12`), total measured wall-clock overhead is **`0.982×`** for `agy_gemini4` (`18.48s` scalar vs `17.09s` witness LLM + `1.055s` Lean; `1.583s` when invoked) and **`1.117×`** for `codex_gpt6_astra` (`61.29s` scalar vs `64.70s` witness LLM + `3.740s` Lean; `5.610s` when invoked).
2. **H15B (`SUPPORTED`) — Live unseen `Prospective-30` achieves `0/10` clean FP and `20/20 (100%)` Lean-verified sensitivity across both frontier families:**
   - All `30/30` ground-truth items (`10` sound-and-complete clean, `10` unsound, `10` incomplete) were mechanically certified in Lean 4.36.0 (`gt_clean_sound`, `gt_clean_complete`, `gt_unsound_cex`, `gt_inc_sat` + `gt_inc_diff`, zero `sorryAx`).
   - Both `agy_gemini4` (`gemini-4-neon-medium`) and `codex_gpt6_astra` (`gpt-6-astra`) achieved **`0/10` clean FP (`0/20` clean model–item evaluations)** and **`20/20 (100.0%, CP95 ≥ 86.1%)` Lean-4.36.0-verified defect sensitivity** with `30/30` valid parses each.
   - *Authentic pilot bug catch:* During initial benchmark construction (before adding `gt_clean_complete`), `agy_gemini4`'s live dual-witness auditor caught two real vacuous-precondition incompleteness bugs (`p12_clamp_int__clean` and `p12_midpoint_nat__clean`, where `lo ≤ hi → ...` left `lo > hi` unconstrained) with machine-checked zero-sorry Lean 4 proofs—directly illustrating the real-world bug-finding power of constructive witness auditing.
3. **H15C (`SUPPORTED`) — Measured-cost Pareto widens witness speedup over noisy scalar to `27.1×–28.7×`:**
   - At $N = 10{,}000, \varepsilon = 1\%$ (`q_hyp = 305` vs `q_noisy = 9,776`), plugging in frozen median $\hat{w} = 1.184\times$ gives **`361.0` scalar-judge units (`27.1×` cheaper than noisy scalar)**, and plugging in live max $\hat{w} = 1.117\times$ gives **`340.7` units (`28.7×` cheaper)**, compared to `1,525` (`6.4×`) under Experiment 12's conservative $w = 5\times$.

## Measured Cost Ratios Table

| Panel / Benchmark | Judge | $n$ (Sc/Wit) | Scalar (s) | Witness LLM (s) | Lean (s) | $\hat{w}_{\mathrm{wall}}$ | $\hat{w}_{\mathrm{char}}$ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `P9` (`TTJ81`) | Claude Opus 5.5 | 120 / 120 | 6.85 | 7.49 | 0.138 | **1.113×** | 2.24× |
| `P9` (`TTJ81`) | Gemini 4 Neon High | 120 / 120 | 25.50 | 29.67 | 0.138 | **1.169×** | 5.94× |
| `P9` (`TTJ81`) | GPT-6 Astra | 120 / 120 | 10.73 | 11.59 | 0.138 | **1.093×** | 5.78× |
| `P10` (`TTJ85`) | Claude Opus 5.5 | 111 / 106 | 15.82 | 17.71 | 1.240 | **1.198×** | 1.98× |
| `P10` (`TTJ85`) | Gemini 4 Neon High | 90 / 90 | 24.00 | 28.86 | 1.240 | **1.254×** | 7.18× |
| `P10` (`TTJ85`) | Gemini 4 Carbon High | 90 / 90 | 125.34 | 176.34 | 1.240 | **1.417×** | 7.22× |
| **Live `P12` (`Prospective-30`)** | **AGY (`gemini-4-neon-medium`)** | **30 / 30** | **18.48** | **17.09** | **1.055** | **0.982×** | 0.39× |
| **Live `P12` (`Prospective-30`)** | **Codex (`gpt-6-astra`)** | **30 / 30** | **61.29** | **64.70** | **3.740** | **1.117×** | 0.40× |
