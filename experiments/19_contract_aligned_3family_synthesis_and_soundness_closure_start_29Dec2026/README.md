# Experiment 19 — Contract-Aligned Multi-Family Wild Semantic Synthesis & Verifier Soundness Closure

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/19_contract_aligned_3family_synthesis_and_soundness_closure_start_29Dec2026/README.md>

**As of 12-29-2026** (Pre-registered BEFORE live execution per ICML 2027 Scientific Rigor 12; see [PREREG.md](PREREG.md) and [PROTOCOL.md](PROTOCOL.md)).

## Research Question

In Experiment 18 (`P13b`, 26 unseen wild multi-theorem Lean files across 13 VeriBench tasks, 461 theorems), file-only prompting asked models to supply a Lean proof of `SpecPred f_bug` *without showing* the verifier's `SpecPre`/`SpecPred` definitions. As flagged by Stage 7D Codex QA (Major #1), this confounded semantic synthesis capability with a proof-interface mismatch (Gemini 4 `11/13 = 84.6%`, GPT-6 Astra `6/13 = 46.2%`, both `0/13` clean FP).

Experiment 19 isolates and resolves this confound cleanly while adversarial-stress-testing soundness under **full contract visibility**:
1. **Part A (Primary Paired Contract-Aligned Ablation, 2 Matched Frontier Families):** Re-run blinded `P13b` witness synthesis on `gemini4_neon_med` and `gpt6_astra` with the exact verifier `SpecPre`/`SpecPred` contract definitions supplied verbatim in the prompt alongside `source.py` and the complete untruncated wild Lean signatures.
2. **Part B (Pre-Registered Third-Family Replication — Anthropic `claude-opus-5-5`):** Run paired blinded Plain Scalar + Contract-Aligned Witness Synthesis on `P13b` using `claude-opus-5-5` (`vals-claude` / `stanford-claude` after 5-hour quota reset) to evaluate 3/3 independent frontier model companies on `P13b`.
3. **Full Untruncated Receipts & 26-Exploit Soundness Suite:** Store complete untruncated per-attempt receipts (`attempt_history`, full stdout, exact attempt count, prompt/input SHA-256) and verify 26 adversarial payloads against `verifier18.py`/`verifier19.py` (the 25 pre-registered exploits plus `atk26_subprocess_json_forge` added post-Stage-8B under two-subprocess separation).

## Files

- [PREREG.md](PREREG.md) — Pre-execution pre-registration (ICML 2027 Scientific Rigor 12, OSF/AsPredicted draft, exact prompts/settings/tests)
- [PROTOCOL.md](PROTOCOL.md) — Frozen protocol and decision criteria
- [scripts/verifier19.py](scripts/verifier19.py) — Hardened Lean 4.36.0 verifier wrapper & 25-exploit red-team self-test
- [scripts/run_exp19.py](scripts/run_exp19.py) — Blinded `/tmp/exp19_blind_cwd` live runner with full untruncated per-attempt receipts
- [scripts/analyze_exp19.py](scripts/analyze_exp19.py) — Paired McNemar + Holm-Bonferroni, Clopper-Pearson 95%, task-block bootstrap, modeled wall-cost Pareto, and vector figure generator
- [tests/test_exp19.py](tests/test_exp19.py) — Deterministic unit, adversarial soundness, dataset SHA-256, and Lean 151-declaration verification tests
- [results.md](results.md) — Live experimental results (populated only after execution)
