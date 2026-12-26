# Experiment 16: Spec-Consistent Multi-Probe Wild Multi-Theorem Audit (`12-26-2026`)

## Research Question
On unconstrained wild multi-theorem Lean 4 agent files (`wild_slice40.json`, `N = 40` files, `1,137` theorems across `21` tasks; plus full `100`-file `2,731`-theorem hygiene/severity census), why did single-shot executable disagreement (`TTJ86` / `P11`) achieve only `3/20 (15.0%)` low-stratum recall and `1/20 (5.0%)` false alarm on a `5.0`-rated clean artifact (`Artifact #94`)? How much of that gap is closed by (a) **Lean-grounded mechanical verification** (statement hygiene, Lean `Pre`-domain guard, entrypoint coverage, and pure-Lean 4.36.0 kernel/eval witness checks) plus (b) **`K = 3` orthogonal multi-probe witness synthesis** (instantiating Lean 4 Module 12 `VilleAndAdaptive.multiprobe_witness_zero_fp`), versus (c) **severity stratification and epistemic human-rater ambiguity** on `3.5–4.5` mostly-covered files?

## Hypotheses & Decision Criteria
- **H16a (Soundness Restoration on `5.0`-Rated Clean Wild Controls):** Across `20` unanimous-`5.0` wild files (`C0_clean5`), Lean-grounded verification (`verifier16.py`) achieves **`0/20` clean false positives** across both frontier families (`gemini-4-neon-medium` and `gpt-6-astra`), mechanically blocking out-of-`Pre`-domain false alarms such as `Artifact #94`.
- **H16b (Multi-Probe Recall & Severity Stratification):** Combining deterministic Lean statement-hygiene screening with `K = 3` targeted witness probes strictly improves certified low-stratum recall over single-shot `15.0%` (`3/20`) while quantifying exact recall separately on **Severe (`S1`, `mean_human <= 2.0`, `n = 3`)**, **Moderate (`S2`, `2.0 < mean_human <= 3.5`, `n = 8`)**, and **Borderline / Mostly-Covered (`S3`, `3.5 < mean_human <= 4.5`, `n = 9`)**, plus exact measured wall-clock / character overhead and finite-fleet hypergeometric cost Pareto at `N = 10,000, eps = 1%`.

## Files
- `PROTOCOL.md` — Pre-registered protocol committed prior to any live model calls.
- `scripts/verifier16.py` — Hardened Lean-grounded wild witness verifier (4 sound channels + red-team self-tests).
- `scripts/run_exp16.py` — Blinded `/tmp/exp16_blind_cwd` `K = 3` multi-probe runner (`$0.00` local CLI subscriptions).
- `scripts/analyze_exp16.py` — Severity-stratified analysis, bootstrap/CP95 intervals, Pareto table, and `exp16_wild_multiprobe.pdf`.
- `results/` — Per-model receipts, `summary.json`, and `exp16_wild_multiprobe.pdf`.
- `tests/test_exp16.py` — Automated verification and anti-bypass test suite.
