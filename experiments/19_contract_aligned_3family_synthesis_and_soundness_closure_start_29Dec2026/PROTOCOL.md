# Protocol — Experiment 19 (Frozen Pre-Execution `12-29-2026`)

See [PREREG.md](PREREG.md) for the full ICML 2027 Scientific Rigor 12 pre-registration (verbatim prompts, model flags, dataset SHA-256 `74082a452035b5accb8db793557951241a762b85ec33d839689f0c16dcaa089e`, exact statistical tests, and OSF/AsPredicted draft).

## Frozen Execution Rules

1. **Zero paid API spend (`$0.00`):** Strip `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY` from every subprocess; execute in isolated `/tmp/exp19_blind_cwd`.
2. **Single-shot verification:** At most `2` CLI attempts total ONLY on CLI error or JSON parse failure; **zero** retries conditioned on Lean verifier output.
3. **Full untruncated receipts:** Record full raw stdout and stderr tail for every attempt in `attempt_history`, along with `prompt_sha256`, `input_sha256`, exact `attempts_used`, `elapsed_s`, `lean_s`, and `output_chars`.
4. **Verifier immutability:** Every Exp 19 row is verified through hardened `verifier19.py` (wrapping `verifier18.py` with pre-JSON exact Python type checking, pre-elaborated `trusted_x`/`trusted_y` defs before single-`def` `f_bug`, banned `instance`/`private`/`protected`/`where`/macro/syntax tokens, universal `∀` clean `SpecPred`s, generic standard Lean 4.36.0 tactics only, and `#print axioms` restricted to `{propext, Classical.choice, Quot.sound}`).
5. **Pre-registered gates:**
   - `H19a`: `0/13` verified clean FP per family AND `0/25` adversarial exploit bypasses.
   - `H19b`: Paired exact one-sided McNemar test vs. Exp 18 file-only receipts with Holm-Bonferroni (`m = 2`, `alpha = 0.05`).
   - `H19c`: Third-family `claude-opus-5-5` replication (`0/13` clean FP, `>= 10/13` recall, `>= 5x` CP95 balanced modeled wall savings) if Anthropic 5-hour quota unlocks in-session; else `NOT_ESTABLISHED_QUOTA_GATED`.
   - `H19d`: `100%` untruncated receipt retention and `0` offline replay discrepancies.
