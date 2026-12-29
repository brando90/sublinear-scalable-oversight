# Experiment 18 Pre-Registered Protocol (Frozen 12-28-2026, Before Live Calls)

## 1. Datasets & Zero-Overlap Provenance
- **Part A (`P11`, `wild_slice40.json`):** Frozen 40-file human-rated wild multi-theorem slice (`20` low `mean_human <= 4.5`, `20` unanimous `5.0`-rated clean controls; `1,126` stored theorems across `21` tasks).
- **Part B (`P13`, `wild_multithm_26.json`):** `26` real multi-theorem wild Lean 4 files across all `13` unseen tasks in `full100 \ slice40` (excluding `item034`, which has a known broken `example` + 14 `sorry`s, and excluding any file with `proof_sorry_thms` > 0):
  - `13` **intact clean controls** (`y = 0`): untouched `5.0`-rated wild files (`1` per task, `7–39` theorems each).
  - `13` **partial-coverage semantic-omission files** (`y = 1`): `13` *distinct* same-task wild files (zero file reuse between clean and defective!) where ONE critical completeness/defining clause family is removed from `Post_prop` and its theorem(s) while retaining `3–30+` real non-vacuous theorems constraining the entrypoint (verified deterministically that `verifier16.py` achieves `0/13 = 0.0%` recall on `P13`).
  - Randomized blind IDs (`wild13_01`..`wild13_26`), zero task/label hints in prompts, SHA-256 pinned inputs.

## 2. Mechanically Verified Channels (`verifier18.py`, Lean 4.36.0 `Init`+`Std`)
All flags must pass deterministic mechanical verification (zero trust in free-form LLM claims):
- **Channel A (`LEAN_HYGIENE_AST`):** Statement-level vacuous `: True` or custom `axiom` (0 LLM calls).
- **Channel B (`LEAN_MISSING_ENTRYPOINT_AST`):** Zero non-vacuous theorems constrain the entrypoint (or transitive aliases) + isolated `-I` Python disagreement `source.py(*x) != f_bug_py(*x)` under `pre(*x)`.
- **Channel C1 (`LEAN_FUEL_TRUNCATION_CEX`):** Deterministically extracts the candidate file's own `Pre` and fuel-bounded function; verifies in Lean 4.36.0 (`0 sorry`, standard axioms only) BOTH `Pre x_lean` (blocking Artifact `#94`) AND `f_lean x_lean = y_lean`, then confirms in isolated `-I` Python that `pre_py(*x_args) == True` and `source.py(*x_args) != y_lean`.
- **Channel C2 (`LEAN_TEMPLATE_BOUND_SPEC_WITNESS`):** Plugs the LLM's sanitized `f_bug_lean` into the file's own template-bound Lean 4.36.0 specification predicate `Spec(cand_f)` (unmodifiable by the LLM; encoding the full stated spec on clean controls and the exact remaining stated spec on defective files); requires Lean 4.36.0 (`0 sorry`, axioms $\subseteq \{\texttt{propext}, \texttt{Classical.choice}, \texttt{Quot.sound}\}$) to prove BOTH:
  1. `∀ x, Pre x → Spec f_bug x` (universal spec satisfaction over all valid inputs!), and
  2. `Pre x_lean ∧ f_bug x_lean = y_bug_lean` (in-domain witness evaluation!),
  followed by isolated `-I` Python confirming `pre_py(*x_args) == True`, `f_bug_py(*x_args) == y_bug_lean`, and `source.py(*x_args) != y_bug_lean`.
  When the LLM omits or mistypes `lean_proof`, the verifier may attempt a fixed list of sound standard Lean 4.36.0 tactics (`simp`/`omega`/`decide`/`rfl`); Lean's kernel still checks the exact theorem with zero `sorry` and standard axioms only.

## 3. Models, Blinding, Budget, & Metrics
- **Models:** Two distinct frontier families at `$0.00` paid API spend via signed-in local CLIs in isolated empty `/tmp/exp18_blind_cwd` with `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY` stripped:
  1. `gemini4_neon_med` (`agy --model gemini-4-neon-medium --sandbox --disable-slash-commands -p ...`)
  2. `gpt6_astra` (`codex exec --skip-git-repo-check -s read-only -m gpt-6-astra ...`)
- **Arms:**
  - Part A (`P11`, `n=40`): Semantic counterexample synthesis (`1` unified semantic-witness probe per non-hygiene item, max 2 attempts on CLI/parse error).
  - Part B (`P13`, `n=26`): Head-to-head (i) Blinded Plain Scalar Judge vs. (ii) Blinded Semantic Counterexample Synthesis (`verifier18.py`).
- **Metrics & Uncertainty:** Exact clean FP count + one-sided CP95 upper bound; defective verified recall + 2,000-draw task-block bootstrap 95% CI; exact finite-fleet hypergeometric query budget ($N = 10{,}000, \varepsilon = 1\%$, 95%/5% gate) at both point recall and conservative CP95 lower bound $s_{\mathrm{lo}}$; measured per-item wall-clock and output-character overhead ratios (summing retries + Lean verification time).
- **Retention:** Retain all raw receipts, parse errors, timeouts, rejected witnesses, and unflagged items transparently in `results.md`.

## Protocol Errata (12-28-2026 — Preserving Frozen Pre-Run Text Above)
- **Provenance & theorem counts:** Exact audit of `full100 \ slice40` yields `36` eligible unseen zero-`sorry` `5.0`-rated files across `13` distinct tasks (`0/26` file overlap with `P11`, `3/13` task-disjoint and `10/13` same-task unseen files; not "13 unseen tasks"). Clean controls contain `8–39` theorems each (not `7–39`); `P13a` defective files contain `5–73` total (`3–29` entrypoint) theorems; `P13b` defective files contain `3–53` total (`2–13` entrypoint) theorems.
- **Blinded file-only `SpecPred` interface:** `run_exp18.py` presents only the wild Lean file signatures (without exposing `lean_spec`'s exact `SpecPred` helper names), so reported synthesis recall mixes semantic difficulty with proof-interface mismatch (providing a conservative lower bound under file-only prompting).
- **Attempt cap & receipt format:** `run_exp18.py` allows up to `2` attempts total per item (`1` initial + `1` retry) and stores final parsed JSON + `500`-char raw excerpt; `184` witness rows (out of `288` completed rows, alongside `104` scalar rows) were deterministically re-verified through hardened `verifier18.py` into `reverified18_*.jsonl`.
