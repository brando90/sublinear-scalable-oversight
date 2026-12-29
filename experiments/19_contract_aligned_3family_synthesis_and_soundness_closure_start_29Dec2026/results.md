# Experiment 19 Results — Contract-Aligned Multi-Family Wild Semantic Synthesis & Verifier Soundness Closure

- **Date:** 12-29-2026 | **Pre-Registration Commit:** [`9159583`](https://github.com/brando90/sublinear-scalable-oversight/commit/9159583) (frozen BEFORE any live inference per ICML 2027 Scientific Rigor 12; see [PREREG.md](PREREG.md)) | **Seed:** `20261229` (`B = 2,000` task-block bootstrap draws) | **Spend:** `$0.00` (isolated `/tmp/exp19_blind_cwd`, API keys stripped; `52` Part A items completed on attempt 1 = `52` total invocations, `100%` full untruncated per-attempt receipts, `0/52` offline Lean 4.36.0 replay discrepancies)
- **Dataset:** `P13b` (`wild_multithm_26_strict.json`, pinned SHA-256 `74082a452035b5accb8db793557951241a762b85ec33d839689f0c16dcaa089e`; 26 unseen wild multi-theorem Lean files across 13 tasks, 461 theorems, `0/26` file overlap with `P11`, `3/13` task-disjoint, Exp 16 AST `0/13`).

## Pre-Registered Hypothesis Verdicts

- **H19a (Zero-FP Soundness Under Full Contract Visibility):** **SUPPORTED** — **`0/13` (`0.0%`, CP95 `20.58%`)** verified clean FP on BOTH `gemini4_neon_med` and `gpt6_astra` (even raw predictions `0/13` on both families = `0/26` clean evaluations with `SpecPre`/`SpecPred` exposed verbatim in the prompt), AND **`25/25` (`0` bypasses)** adversarial red-team exploits deterministically rejected by hardened `verifier19.py` (including pre-JSON `tuple`-vs-`list` & `bool`-vs-`int` type checks, pre-elaborated `trusted_x`/`trusted_y` blocking `OfNat` `instance` hijacks, single-`def` + banned `private`/`protected`/`where`, `x_lean` decoupling, and universal clean lookup-table mutants).
- **H19b (Proof-Interface Mismatch Removal Lift vs. Exp 18 File-Only):** **SUPPORTED** — Removing Stage 7D Codex Major #1's hidden `SpecPred` interface lifts BOTH frontier families to **`13/13 (100.0%, task-boot [100.0%, 100.0%], CP95 s_lo = 79.42%)`** Lean 4.36.0-verified recall:
  - `gpt6_astra`: **`6/13 (46.2%) -> 13/13 (100.0%)`** (`+7` gained, `0` lost; exact one-sided paired McNemar $p = 0.007812$, **Holm-Bonferroni $m = 2$ adjusted $p_{\mathrm{Holm}} = 0.015624 < 0.05$**).
  - `gemini4_neon_med`: **`11/13 (84.6%) -> 13/13 (100.0%)`** (`+2` gained [`task_04_integer_string_sequence`, `task_22_shell_quoting`], `0` lost; exact one-sided paired McNemar $p = 0.25$, $p_{\mathrm{Holm}} = 0.25$).
  - Pooled Part A discordant test (secondary descriptive): **`+9` gained / `0` lost** (`17/26 -> 26/26`, exact one-sided $p = 0.001953$).
- **H19c (Third-Family Replication — Anthropic `claude-opus-5-5`):** **PENDING / QUOTA-GATED** (`vals-claude` 5-hour window resets `13:40 CST`; `stanford-claude` resets `14:00 CST`; will execute if unlocked before close, else remains `NOT_ESTABLISHED_QUOTA_GATED` per `PREREG.md`).
- **H19d (Full Untruncated Receipt & Offline Replay Integrity):** **SUPPORTED** — `52/52` completed rows retain full untruncated `attempt_history`, verified `prompt_sha256`, exact `attempts_used = 1` (`52` total calls), and **`0/52` offline Lean 4.36.0 replay discrepancies**.

## Part A: Paired File-Only (Exp 18) vs. Contract-Aligned (Exp 19) on `P13b` (`26` Unseen Files, `461` Theorems)

| Model | Prompting Mode | Clean FP (Raw $\to$ Ver.) | Def. Recall (13) | Paired $\Delta$ ($p_{\mathrm{Holm}}$) | Wall Ratio (Bal / $\varepsilon=1\%$ Rewt) | Char Ratio | $q_{\mathrm{wr}}$ ($\varepsilon=10\%$ / $1\%$, CP95 / pt) | $q_{\mathrm{hyp}}$ ($10^4, 1\%$, CP95 / pt) | Modeled CP95 Wall Savings vs. `9,776` (Bal / Rewt) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 | Plain Scalar (Exp 18) | 0/13 | 13/13 (100.0%) | --- | 1.000$\times$ / 1.000$\times$ | 1.000$\times$ | Infeas. (box) | Infeas. (box) | Infeas. |
| Gemini 4 | File-Only Witness (Exp 18) | 1/13 $\to$ 0/13 | 11/13 (84.6%) | ref | 1.642$\times$ / 1.205$\times$ | 1.240$\times$ | 50 / 34 ; 507 / 353 | 499 / 348 | 11.93$\times$ / 16.25$\times$ |
| **Gemini 4** | **Contract-Aligned Witness (Exp 19)** | **0/13 $\to$ 0/13** | **13/13 (100.0%)** | **+2 (`p=0.25`)** | **1.251$\times$ / 0.790$\times$** | **0.931$\times$** | **37 / 29 ; 376 / 299** | **371 / 294** | **21.06$\times$ / 33.34$\times$** |
| GPT-6 Astra | Plain Scalar (Exp 18) | 1/13 (7.7%) | 12/13 (92.3%) | --- | 1.000$\times$ / 1.000$\times$ | 1.000$\times$ | Infeas. (box) | Infeas. (box) | Infeas. |
| GPT-6 Astra | File-Only Witness (Exp 18) | 0/13 $\to$ 0/13 | 6/13 (46.2%) | ref | 3.205$\times$ / 0.490$\times$ | 1.460$\times$ | 133 / 64 ; 1,337 / 648 | 1,317 / 639 | 2.32$\times$ / 15.16$\times$ |
| **GPT-6 Astra** | **Contract-Aligned Witness (Exp 19)** | **0/13 $\to$ 0/13** | **13/13 (100.0%)** | **+7 (`p=0.0156`)** | **1.776$\times$ / 0.674$\times$** | **1.111$\times$** | **37 / 29 ; 376 / 299** | **371 / 294** | **14.83$\times$ / 39.07$\times$** |

## Scope & Honest Caveats
1. **Modeled wall-cost extrapolation:** Balanced (`1.251x` Gemini 4, `1.776x` GPT-6 Astra) and $\varepsilon=1\%$ class-reweighted (`0.790x` Gemini 4, `0.674x` GPT-6 Astra) wall ratios are modeled extrapolations from benchmark timings (mean Lean 4.36.0 kernel time `0.197s` / `0.179s` per item), not measured $10^4$-item deployment fleet timings.
2. **Template projection scope:** `P13b` compiles pure `Init`+`Std` `SpecPre`/`SpecPred` templates projected from each file's universal `Post_prop`/theorem clauses; automatically extracting `SpecPred` from arbitrary Mathlib-heavy repositories without manual projection remains open future work.
3. **Missed items:** Zero missed defective items on Part A (`0/13` Gemini 4, `0/13` GPT-6 Astra).
