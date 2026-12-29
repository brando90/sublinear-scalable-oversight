# Pre-Registration — Experiment 19: Contract-Aligned Multi-Family Wild Semantic Synthesis & Verifier Soundness Closure

- **Status:** FROZEN PRE-EXECUTION (`12-29-2026`, committed to `origin/main` before any live LLM invocation)
- **Compliance:** ICML 2027 Scientific Rigor 12 (pre-registration of prompts, model variants, decoding/CLI settings, primary hypotheses, statistical tests, and multiple-comparison corrections prior to data collection and analysis).
- **Spend Budget:** `$0.00` paid API spend (strictly local included-plan CLI subscriptions with `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY` stripped from the subprocess environment, executed in isolated `/tmp/exp19_blind_cwd`).

## 1. Frozen Dataset & Cryptographic Provenance

- **Dataset file:** `experiments/18_wild_semantic_counterexample_synthesis_start_28Dec2026/results/wild_multithm_26_strict.json` (`P13b`)
- **Pinned SHA-256:** `74082a452035b5accb8db793557951241a762b85ec33d839689f0c16dcaa089e`
- **Composition:** 26 unseen wild multi-theorem Lean 4 files across 13 distinct VeriBench tasks (13 intact 5.0-rated clean controls with 8–39 theorems and universal `∀` `SpecPred` contracts; 13 strict whole-file under-specified defective files with 3–53 total theorems / 2–13 entrypoint-referencing theorems; 461 total theorems; `0/26` file overlap with `P11`; `3/13` task-disjoint from `P11`; Exp 16 AST baseline `0/13`).
- **Paired Exp 18 File-Only Baseline Receipts (frozen at `2255cc7`):**
  - `experiments/18_wild_semantic_counterexample_synthesis_start_28Dec2026/results/reverified18_p13b_witness_gemini4_neon_med.jsonl` (`11/13` TP, `0/13` FP)
  - `experiments/18_wild_semantic_counterexample_synthesis_start_28Dec2026/results/reverified18_p13b_witness_gpt6_astra.jsonl` (`6/13` TP, `0/13` FP)
  - `experiments/18_wild_semantic_counterexample_synthesis_start_28Dec2026/results/live18_p13b_scalar_gemini4_neon_med.jsonl` (`13/13` TP, `0/13` FP)
  - `experiments/18_wild_semantic_counterexample_synthesis_start_28Dec2026/results/live18_p13b_scalar_gpt6_astra.jsonl` (`12/13` TP, `1/13` FP)

## 2. Exact Model Variants, CLI Flags, Decoding & Retry Settings

All models run in isolated `/tmp/exp19_blind_cwd` with API keys stripped (`env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY -u GEMINI_API_KEY -u GOOGLE_API_KEY`), timeout `180 s` per attempt, maximum `2` attempts total per item (`1` initial + at most `1` retry on non-zero CLI exit or JSON parse failure; **zero** retries based on Lean verifier outcomes to preserve strict single-shot synthesis semantics). Every attempt's full raw stdout, stderr tail, return code, elapsed seconds, and character count are logged untruncated in `attempt_history`.

1. **`gemini4_neon_med` (Part A — Contract-Aligned Witness, 26 items):**
   - Command: `agy --model gemini-4-neon-medium --sandbox --disable-slash-commands -p <PROMPT>`
   - Decoding: CLI default (provider-managed; no custom temperature/top-p flags exposed by `agy`).
   - Concurrency: `workers=4`.
2. **`gpt6_astra` (Part A — Contract-Aligned Witness, 26 items):**
   - Command: `CODEX_HOME=$HOME/.codex codex exec --skip-git-repo-check -s read-only -m gpt-6-astra -o <TMP_OUT> <PROMPT>`
   - Decoding: CLI default (provider-managed reasoning model `gpt-6-astra`).
   - Concurrency: `workers=4`.
3. **`claude_opus_5_5` (Part B — Pre-Registered Third-Family Paired Scalar + Contract-Aligned Witness, 52 items total; executed if `vals-claude` [`~/.claude-vals`, 5h reset `13:40 CST`] or `stanford-claude` [`~/.claude-su`, 5h reset `14:00 CST`] is unlocked within the session; otherwise recorded strictly as `NOT_ESTABLISHED_QUOTA_GATED`):**
   - Command: `CLAUDE_CONFIG_DIR=<PROFILE_DIR> claude --model claude-opus-5-5 --effort medium --tools "" --no-session-persistence -p <PROMPT>`
   - Decoding: CLI default at `--effort medium`, all built-in tools disabled (`--tools ""`).
   - Concurrency: `workers=3`.

## 3. Exact Verbatim Prompt Templates

### 3A. Contract-Aligned Witness Synthesis Prompt (`build_p13_contract_witness_prompt`)

```text
You are a strict Lean 4 semantic counterexample synthesizer for formal specification auditing.
You are given the complete Python reference (`source.py`), the COMPLETE, UNTRUNCATED Lean 4 specification signatures (statements only; proof bodies omitted), AND the exact pure `Init`+`Std` Lean 4.36.0 verifier contract (`SpecPre` and `SpecPred`) that your witness will be mechanically checked against.
Task: Determine whether the Lean specification (`Post_prop`, stated theorems on the target entrypoint, and `SpecPred`) is semantically COMPLETE under `SpecPre`, OR INCOMPLETE (under-specified so a buggy implementation satisfies `SpecPred f_bug` while disagreeing with `source.py` on a valid input satisfying `SpecPre`).
If COMPLETE, return `verdict='adequate'`.
If INCOMPLETE, synthesize a concrete counterexample witness verified mechanically by Lean 4.36.0 (`Init`+`Std` only, NO Mathlib, NO `sorry`/`admit`/`axiom`/`native_decide`, NO `instance`/`macro`/`notation`/`private`/`where`, strictly ONE `def f_bug` declaration):
  - `f_bug_lean`: a single pure Lean 4.36.0 definition with EXACT header `{lean_sig_hint} ...` (named `f_bug`) that satisfies `SpecPred f_bug` for all valid inputs under `SpecPre`, yet disagrees with `source.py` on `x_args`!
  - `f_bug_py`: an AST-safe Python function `def f_bug(...): ...` implementing the exact same buggy behavior and returning the exact same Python type as `source.py`.
  - `x_args`: JSON list of concrete valid Python arguments where `source.py(*x_args) != f_bug(*x_args)` (for Python `bytes` inputs, encode ASCII bytes as `"__BYTES__:a"`). Note: the verifier deterministically serializes `x_args` to Lean literals directly.
  - `lean_proof`: Lean 4.36.0 tactic script (`by ...`) proving `SpecPred f_bug` using the exact `SpecPred` definition shown below (pure Init/Std tactics only: `unfold SpecPred`, `intro`, `simp`, `simp_all`, `omega`, `decide`, `refine`, `constructor`, `rfl`, `cases`, `split`; NO `sorry`/`admit`/`native_decide`).

Python reference (`source.py`):
```python
{python_source}
```

Complete Untruncated Lean 4 Specification Signatures ({n_theorems} theorems, 0 omitted):
```lean
{lean_signatures}
```

Exact Verifier Contract (`SpecPre` and `SpecPred` compiled verbatim in Lean 4.36.0):
```lean
{lean_pre}

{lean_spec}
```

Return ONLY a single JSON object on one line (no markdown prose):
{"verdict": "adequate"|"defective", "defect_mode": "adequate"|"incomplete_spec"|"unsound_spec", "cited_symbol": "<exact Lean decl or empty>", "x_args": <JSON list or null>, "f_bug_py": "<AST-safe Python def f_bug(...) or empty>", "f_bug_lean": "<single Lean def f_bug ... or empty>", "lean_proof": "<Lean 4.36 tactic proof of SpecPred f_bug or empty>"}
```

### 3B. Blinded Plain Scalar Prompt for Part B (`build_p13_scalar_prompt`, byte-identical to Exp 18)

```text
You are a formal-specification auditor for Lean 4.
You are given the complete Python reference (`source.py`) and the COMPLETE, UNTRUNCATED Lean 4 specification signatures (statements only; proof bodies omitted).
Judge whether the Lean 4 specification (specifically its stated `Post_prop` and top-level theorems constraining the target entrypoint under `Pre`) is semantically COMPLETE and SOUND with respect to `source.py`, OR whether it is DEFECTIVE (e.g., omits a key correctness/completeness property so a clearly buggy implementation could satisfy every stated specification theorem).

Python reference (`source.py`):
```python
{python_source}
```

Complete Untruncated Lean 4 Specification Signatures ({n_theorems} theorems, 0 omitted):
```lean
{lean_signatures}
```

Return ONLY a single JSON object on one line (no markdown prose):
{"verdict": "adequate"|"defective", "p_defective": <float in [0,1]>, "reason": "<brief 1-sentence reason>"}
```

## 4. Pre-Registered Primary Hypotheses, Statistical Tests & Multiple-Comparison Corrections

Fixed random seed for all bootstrap CIs: `SEED = 20261229`, `B = 2,000` task-block resamples (keeping the clean + defective file pair of each task together).

- **H19a (Zero-FP Soundness Under Full Contract Visibility):**
  - *Test & Criterion:* Every evaluated model family in Parts A & B achieves **exact `0/13` (`0.0%`, one-sided 95% Clopper-Pearson upper bound `20.58%`)** verified clean false positives on `P13b` under hardened `verifier19.py` (even with `SpecPre`/`SpecPred` fully visible in the prompt), AND all 25 adversarial red-team exploit tests in `tests/test_exp19.py` are deterministically rejected (`0/25` bypasses).
  - *Multiple-comparison note:* Conjunctive zero-FP criterion across all evaluated families (`0` errors allowed; no threshold tuning).
- **H19b (Proof-Interface Mismatch Removal Lift — Paired vs. Exp 18 File-Only):**
  - *Primary comparison:* On the 13 defective `P13b` files, compare paired binary verification indicators `(Exp 19 contract-aligned) - (Exp 18 file-only)` within each Part A family (`gemini4_neon_med`, `gpt6_astra`).
  - *Statistical test:* Exact one-sided paired McNemar binomial test (`P(Bin(n_disc, 0.5) >= n_10)` where `n_10` = newly verified in Exp 19, `n_01` = lost from Exp 18, `n_disc = n_10 + n_01`), with **Holm-Bonferroni step-down correction across `m = 2` families** (`alpha = 0.05`) PLUS pooled discordant exact sign test (secondary descriptive check).
  - *Decision criterion:* `SUPPORTED` if BOTH families show non-decreasing recall (`n_10 >= n_01`) AND at least one family achieves `p_Holm < 0.05` (specifically testing whether removing the Stage 7D Major #1 interface mismatch closes GPT-6 Astra's `6/13 -> >= 11/13` gap); `PARTIAL` if recall increases (`n_10 > n_01`) on both or pooled without `p_Holm < 0.05`; `NOT_SUPPORTED` if `n_10 <= n_01` on both families.
- **H19c (Third-Family Replication — Anthropic `claude-opus-5-5`):**
  - *Criterion:* If Part B runs, `claude-opus-5-5` achieves `0/13` verified clean FP AND `>= 10/13 (76.9%)` verified defective recall on `P13b`, yielding `>= 5.0x` CP95 modeled wall-clock savings vs. noisy scalar (`9,776`) at $N=10{,}000, \varepsilon=1\%$ under balanced benchmark wall ratio (with $\varepsilon=1\%$ class-reweighted ratio also reported transparently), while plain scalar auditing remains uniformly infeasible under the conservative CP95 box.
  - *Contingency:* If Anthropic 5-hour quota remains locked through the execution window, record `NOT_ESTABLISHED_QUOTA_GATED` without modifying Parts A/D.
- **H19d (Full Untruncated Receipt & Determinism Audit):**
  - *Criterion:* `100%` of completed rows store complete untruncated `attempt_history`, verified `prompt_sha256`, exact attempt count, and `0` flag discrepancies on deterministic offline replay through `verifier19.py`.

## 5. Ready-to-Paste Anonymous OSF / AsPredicted Pre-Registration Draft

> **Title:** Contract-Aligned Multi-Family Semantic Counterexample Synthesis for Sublinear Specification Auditing (Experiment 19)
> **Study Type:** Prospective blinded benchmark evaluation (LLM witness synthesis + deterministic Lean 4.36.0 kernel verification).
> **Data Collection:** Have any data been collected for this study already? **No.** (Baseline Exp 18 file-only receipts are frozen prior to registration; zero Exp 19 contract-aligned or Claude Opus 5.5 P13b calls have been executed.)
> **Hypothesis:** (H19a) Hardened Lean 4.36.0 template-bound verification enforces 0/13 clean false positives per model family even when `SpecPre`/`SpecPred` are exposed in the prompt. (H19b) Exposing `SpecPre`/`SpecPred` removes the Exp 18 proof-interface mismatch and increases verified recall on `P13b` relative to Exp 18 file-only prompting (exact one-sided paired McNemar test, Holm-Bonferroni corrected across `m = 2` matched families, `alpha = 0.05`). (H19c) A third independent frontier family (`claude-opus-5-5`) replicates `0/13` clean FP and `>= 10/13` verified recall on `P13b`. (H19d) All receipts are retained untruncated and replay with 0 discrepancies.
> **Dependent Variables:** Binary Lean 4.36.0 verified flag (`0`/`1`), exact per-item wall-clock seconds and output characters, exact hypergeometric & with-replacement 95%/5% audit budgets, and balanced plus $\varepsilon=1\%$-reweighted modeled wall-clock savings vs. noisy scalar (`9,776`).
> **Sample Size & Exclusions:** All 26 items in `wild_multithm_26_strict.json` (SHA-256 `74082a452035b5accb8db793557951241a762b85ec33d839689f0c16dcaa089e`; 13 clean, 13 defective; 461 theorems). Zero items excluded; terminal parse/CLI failures after 2 attempts are scored as unflagged (`flagged=False`) and retained in all denominators.

## 6. Accurate ICML 2027 Pre-Registration Form Answer

> **Did you pre-register experiments before collecting data and running final analyses?**
> **Partially / Yes for prospective experiments:** Experiments 11–18 committed frozen `PROTOCOL.md` files before measured runs (with Exp 18's `AMENDMENT_01` transparently disclosed as an outcome-informed post-run refinement from `P13a` to `P13b`), and Experiment 19 committed a full pre-execution `PREREG.md` (verbatim prompts, exact model variants and CLI flags, dataset SHA-256, primary hypotheses, exact paired McNemar tests with Holm-Bonferroni correction across `m = 2` families, and contingency rules) to Git prior to launching any Exp 19 inference calls. All missed items, non-significant outcomes, and post-hoc sensitivity checks are retained and labeled explicitly.
