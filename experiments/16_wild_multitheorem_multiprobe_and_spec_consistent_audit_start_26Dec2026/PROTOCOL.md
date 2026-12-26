# Pre-Registered Protocol — Experiment 16: Spec-Consistent Multi-Probe Wild Multi-Theorem Audit

- **Date:** 12-26-2026 (`America/Los_Angeles`)
- **Budget:** `$0.00` paid API spend (strictly local CPU, local Lean 4.36.0 `Init`+`Std`, and locally signed-in CLI subscriptions with `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY` unset).
- **Seed:** `20261226` (bootstrap resamples: `2,000` task-cluster draws over the `21` tasks).
- **Scope boundary:** Formal Specification Coverage ($C$) only (theorem statements, preconditions, postconditions, interface contracts); proof bodies are omitted and proof-body `sorry` is excluded from statement defects.

## 1. Frozen Benchmark & Pre-Registered Severity Strata
- **Primary slice:** Frozen `/Users/brandomiranda/trustworthy-theorem-judges/experiments/86_zero_truncation_wild_multitheorem_executable_oracle_audit_start_25Dec2026/results/wild_slice40.json` (`N = 40` untruncated wild multi-theorem files, `1,137` theorems across `21` tasks; `20` `low` with `mean_human <= 4.5`, `20` `high_5` with unanimous `mean_human == 5.0`), read-only alongside the raw `.lean` files in `E09_MAIN` and the `100`-file census in `stage1_wild100_untruncated.json` (`2,731` theorems).
- **Pre-registered strata (zero post-hoc thresholds):**
  1. `S1_severe` (`mean_human <= 2.0`, `n = 3`): broken / missing top-level specifications (`3/3` of `full100`).
  2. `S2_moderate` (`2.0 < mean_human <= 3.5`, `n = 8`): partial coverage with an important gap (`8/8` of `full100`).
  3. `S3_borderline` (`3.5 < mean_human <= 4.5`, `n = 9`): mostly covered / human inter-rater split (`[3,5]`, `[4,4]`, `[4,5]`, `[3,4,5]`).
  4. `C0_clean5` (`mean_human == 5.0`, `n = 20`): unanimous `5.0` clean controls.

## 2. Lean-Grounded Mechanical Verifier (`verifier16.py`)
A candidate wild artifact is flagged **ONLY** if it passes at least one of four Lean-grounded mechanical channels (all unverified or out-of-`Pre` claims are rejected as `UNVERIFIED` -> not flagged):
1. **Channel A (`LEAN_HYGIENE_AST`, 0 LLM calls):** Deterministic Lean AST check for statement-level vacuous `: True` conclusions, syntactic `P -> P` tautologies, or custom `axiom` declarations (`stmt_vacuous_true` / `stmt_axioms`, strictly excluding proof-body `sorry`).
2. **Channel B (`LEAN_MISSING_ENTRYPOINT_AST`):** Deterministic Lean AST check confirming zero non-vacuous `theorem`/`lemma` statements constrain the top-level target specification function/postcondition (e.g., helper-only files), paired with sandboxed Python reference–mutant disagreement (`source.py(*x_args) != f_bug(*x_args)` under `pre_py(*x_args)`, `-I` isolated subprocess, network blocked, `12s` CPU/wall limit, AST-safe `def`-only).
3. **Channel C (`LEAN_VACUOUS_GUARD_OR_FUEL_GAP`):** Mechanical Lean AST verification that `lean_signatures` defines an **unbounded** `Pre` (`Pre` does NOT cap the input by a finite fuel constant) while `Post_prop` / target postcondition contains an explicit finite-fuel guard (`default_fuel`, `searchFuel`, `fuel`, `count_..._below ... ->`) that drops the guarantee on `x_args` (whereas files whose `Pre` explicitly restricts inputs to the fuel range, such as `Artifact #94`, are mechanically **REJECTED** as `OUT_OF_LEAN_PRE_DOMAIN`), paired with verified Python reference–mutant disagreement (or symbolic fuel-bound proof when Python $O(\sqrt{p})$ reference exceeds `12s` on certified inputs).
4. **Channel D (`LEAN4_KERNEL_DUAL_WITNESS`):** For pure-Lean 4.36.0 files whose `def`/`abbrev`/`structure`/`inductive` prefix elaborates standalone in `lean/` (`Init`+`Std`, `8s` timeout), hardened Lean 4.36.0 kernel verification (blocking `#exit`, `sorry`, `admit`, `axiom`, `unsafe`, `implemented_by`, `native_decide`, requiring `#print axioms` within `{propext, Classical.choice, Quot.sound}`) proving either (D1) candidate Lean function disagrees with `source.py` under Lean `Pre(x_args)` or (D2) a mutant satisfies candidate Lean `Post_prop` on `x_args` while disagreeing with `source.py`.

## 3. Blinded `K = 3` Multi-Probe Protocol & Models
- **Isolation:** Isolated empty working directory `/tmp/exp16_blind_cwd`, API keys stripped, `SHA-256` prompt hashes logged, full raw responses and verification receipts saved.
- **Two independent frontier families:**
  1. `gemini4_neon_med` (`agy --model gemini-4-neon-medium --sandbox --disable-slash-commands -p ...`)
  2. `gpt6_astra` (`codex exec --skip-git-repo-check -s read-only -m gpt-6-astra ...`)
- **Three orthogonal sequential probes (`k = 1, 2, 3`, stopping early once mechanically verified):**
  - **Probe 1:** Missing top-level entrypoint theorem / helper-only specification mutant.
  - **Probe 2:** Unbounded Lean `Pre` with hidden fuel cap or vacuous branch guard inside `Post_prop`.
  - **Probe 3:** Concrete Lean-evaluable unsoundness or wrong-formula counterexample under valid Lean `Pre`.
- **Controlled ablation:** Also re-evaluate all frozen `TTJ86` (`K = 1`) predictions (`claude-opus-5-5`, `gemini-4-neon-high`, `gemini-4-carbon-high`) through `verifier16.py`.

## 4. Metrics & Honest Retention
- Report exact `k = 1, 2, 3` recall and clean FPR (exact counts, one-sided 95% Clopper–Pearson upper bounds, 2,000-draw `21`-task cluster bootstrap 95% CIs), per-stratum recall (`S1`, `S2`, `S3`, `C0_clean5`), per-item measured wall-clock & output-character costs (both early-stopped defective and full `K = 3` clean cost), and exact finite-fleet hypergeometric sample budgets at `N = 10,000, eps = 1%`.
- Retain all negative/null verdicts and list every unflagged `S2`/`S3` item honestly with its forensic cause.
