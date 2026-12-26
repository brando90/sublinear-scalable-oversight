# Experiment 15 Results: Blinded Live Prospective Witness-Auditing Benchmark & Measured Cost Pareto

**Date:** 12-25-2026 | **Spend:** `$0.00` paid API spend (frozen `TTJ80/81/85` logs + blinded locally signed-in `agy` and `codex` CLIs in `/tmp/exp15_blind_cwd` + local Lean 4.36.0 kernel)
**Scripts:** [extract_measured_costs.py](scripts/extract_measured_costs.py), [build_prospective_bank.py](scripts/build_prospective_bank.py), [run_exp15_live.py](scripts/run_exp15_live.py)
**Tests:** [test_exp15.py](tests/test_exp15.py) (`3/3` passed, including `#exit` directive bypass rejection)
**Figure:** [exp15_live_prospective_and_costs.pdf](figures/exp15_live_prospective_and_costs.pdf) | **Summary receipt:** [summary.json](results/summary.json)

## Main Findings (Stage 3A/3B Hardened, Blinded & Replayable)

1. **Per-unique-item frozen measured costs (`P8`/`P9`/`P10`, no borrowed Lean times):**
   - `P8` (`TTJ80`, `163` non-cached receipts): mean Lean verification `0.138s`.
   - `P9` (`TTJ81`, `120` unique items/model; Lean verification time unlogged in `P9` receipts): LLM wall-clock ratios `1.080×–1.164×`, output-character ratios **`2.24×–5.94×`**.
   - `P10` (`TTJ85`, `90` unique items/model, summing all retries per logical item): Opus 5.5 `19.51s` scalar vs `20.85s` witness + `1.506s` Lean = **`1.146×`** (`1.89×` chars); Neon High `24.00s` vs `28.86s + 1.130s` = **`1.249×`** (`7.18×` chars); Carbon High `125.34s` vs `176.34s + 1.082s` = **`1.416×`** (`7.22×` chars). Median `P10` total wall-clock overhead is **`1.249×`**; worst-case `P9`/`P10` output-character overhead is **`7.22×`**.
2. **Blinded, equalized, replayable live `Prospective-30` (`P12`):**
   - Executed in an isolated empty directory (`/tmp/exp15_blind_cwd`) with equalized minimal-JSON prompts, hardened Lean verifier (blocking `#`, newlines, directives, and requiring exact `#print axioms` output for `judge_unsound_cex` or both `judge_inc_sat` and `judge_inc_diff`), and full raw response + Lean output receipts saved in `preds_live_*.jsonl`.
   - Both `Gemini 4 Neon Medium` and `GPT-6 Astra` achieved **`0/10` clean FP (`0/20` evals)** and **`20/20 (100.0%)` Lean-4.36.0-verified sensitivity (`10/10` tasks)** at measured total wall-clock overhead **`1.038×`** (`14.24s` vs `14.32s + 0.461s` Lean; `2.42×` chars) and **`1.061×`** (`12.31s` vs `12.43s + 0.642s` Lean; `2.40×` chars).
   - *Explicit scalar tie disclosure:* Plain scalar judging ALSO achieved `0/10` clean FP and `20/20 (100%)` sensitivity on both models on `P12`; as on `P9`/`P10`, the decisive advantage of witness verification is **structural $\alpha_{\mathrm{cert}} = 0$** (without it, `0/10` clean FP leaves CP95 upper bound $\hat{\alpha}^{\mathrm{hi}} = 25.9\%$, rendering conservative scalar auditing infeasible!).
   - *Pilot engineering catch:* Prior to adding `gt_clean_complete` to `build_prospective_bank.py`, the live Lean witness auditor caught two real vacuous-precondition bugs (`p12_clamp_int__clean`, `p12_midpoint_nat__clean`) with zero-sorry Lean proofs.
3. **Honest Pareto across BOTH wall-clock AND worst-case output-token/char regimes ($N=10{,}000, \varepsilon=1\%$, `q_noisy=9,776`):**
   - `P10` median wall-clock (`1.249×`, `q=305`): **`380.9` units (`25.7×` cheaper)**.
   - Live `P12` max wall-clock (`1.061×`, using `P12`'s OWN hypergeometric budget: `q=342` at item CP95 `86.1%`, or `q=397` at task-cluster CP95 `74.1%`): **`362.9` units (`26.9×` cheaper)** / **`421.2` units (`23.2×` cheaper)**.
   - Worst-case `P9`/`P10` output-character/token ratio (`7.22×`, `q=305`): **`2,202.1` units (`4.44×` cheaper even under 7.22× token inflation!)**.
