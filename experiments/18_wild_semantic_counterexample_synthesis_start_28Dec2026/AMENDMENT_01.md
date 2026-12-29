# Experiment 18 Protocol Amendment 01 (`P13b`: Whole-File Strict Semantic Omission)

**Date:** 12-28-2026 (recorded immediately after inspecting Run 1 `P13a` receipts; Run 1 `P11` and `P13a` receipts are retained 100% intact and reported transparently alongside `P13b`).

## Scientific Finding from Run 1 (`P13a`)
In Run 1 (`wild_multithm_26.json`, hereafter `P13a`), omitting defining clauses from `Post_prop` and their matching `*_thm` declarations left behind auxiliary defining lemmas and `functional_eq_imperative` equivalence theorems elsewhere in the wild multi-theorem files (e.g., `is_prime_eq_true_iff_nat_prime`, `escape_spec`, `string_sequence_succ`, `functional_imperative_equivalence_thm`).
- Under a **`Post_prop`-contract reading**, `gemini4_neon_med` achieved **`0/13` clean FP** (blocking `1` raw clean FP in Lean 4.36.0) and **`8/13 (61.5%)` Lean-verified recall** (`7.35x` CP95 / `12.75x` point wall-clock savings vs. noisy scalar `9,776`).
- Under a **whole-file reading**, `gpt6_astra` explicitly observed on `8/13` defective files (*"Although `Post_prop` alone is weak, `equivalence_thm` / helper theorem pins the target"*), yielding `0/13` clean FP and `0/13` witness flags (`3/13` scalar recall, `1/13` scalar clean FP).

## Amendment (`P13b`: `wild_multithm_26_strict.json`)
To eliminate whole-file helper/equivalence redundancy and test **strict whole-file semantic incompleteness** cleanly across BOTH frontier families:
1. Keep the exact same `13` untouched intact clean `5.0`-rated wild controls (`y = 0`).
2. On the `13` distinct defective files (`y = 1`), strip all leftover defining/equivalence helper theorems (`*_equiv*`, `functional_eq_imperative`, `is_prime_eq_true_iff_nat_prime`, `escape_spec`, `string_sequence_succ`, `power_eq_pow`, `maxElement_cons`, `spec_unique_thm`, etc.) so **ZERO theorems anywhere in the file constrain the target beyond the remaining `Post_prop`**, while every defective file still retains `3–34` real non-vacuous theorems constraining the entrypoint (verified deterministically: Exp 16 AST baseline remains **`0/13 = 0.0%`**).
3. Re-run blinded `P13b` (`scalar` + `witness`) across `gemini4_neon_med` and `gpt6_astra` under identical `$0.00` blinded conditions and report BOTH `P13a` (contract-only omission) and `P13b` (whole-file strict omission) side by side.
