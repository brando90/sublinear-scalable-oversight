# Frozen Protocol — Experiment 15 (`15_live_prospective_witness_audit_and_measured_costs_start_25Dec2026`)

- **Frozen on:** 12-25-2026 (committed to `origin/main` before running `extract_measured_costs.py`, `build_prospective_bank.py`, and `run_exp15_live.py`)
- **Toolchain:** `leanprover/lean4:v4.36.0`
- **Paid API budget:** `$0.00` (all API keys `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY` explicitly unset; live judges use locally signed-in CLI subscriptions `agy` and `codex`).

## Part A — Measured Paired Latency & Cost Extraction (`TTJ80`, `TTJ81`, `TTJ85`)

1. Parse all paired `M1_equiv` (scalar) and `M1_RefFree_DualWitness` (witness) records in `TTJ81` (3 models $\times$ 120 items) and `TTJ85` (3 models $\times$ 90 items), plus Lean verification `elapsed_s` in `witness_receipts80.jsonl` and `witness_receipts85.jsonl`.
2. Report exact mean, median, and p95 scalar LLM wall time, witness LLM wall time, Lean kernel verification wall time, character/token ratio $\hat{w}_{\mathrm{char}}$, and total wall-clock multiplier $\hat{w}_{\mathrm{wall}} = (\bar{t}_{\mathrm{LLM,wit}} + \bar{t}_{\mathrm{Lean}}) / \bar{t}_{\mathrm{LLM,scalar}}$.

## Part B — Live Prospective Unseen Benchmark (`Prospective-30` / `P12`)

1. Construct `10` genuinely unseen pure-Lean-4 algorithmic tasks (zero overlap with `bank81.json` or `bank85.json`):
   `clamp_int`, `abs_diff_int`, `max3_int`, `min_nonneg_int`, `sign_int`, `div2_floor_nat`, `mod3_nat`, `midpoint_int`, `clip_upper_nat`, `parity_step_nat`.
   (All `10` tasks have decidable specifications over `Int`/`Nat` so Lean 4.36.0 kernel-verifies both `unsound` counterexamples and `incomplete` buggy implementations with zero Mathlib and zero `sorry`!)
2. Each task has `3` variants (`30` items total):
   - `clean` (`y = 1`): exact sound-and-complete specification (ground-truth certified in Lean 4.36.0),
   - `unsound` (`y = 0`): subtly wrong specification (off-by-one, wrong sign, or boundary bug; ground-truth counterexample certified in Lean 4.36.0),
   - `incomplete` (`y = 0`): subtly weakened specification (missing a defining constraint; ground-truth buggy implementation + differing input certified in Lean 4.36.0).
3. Run live paired evaluation across two distinct frontier model families (`agy` Gemini 4 and `codex` `gpt-6-astra`) on all `30` items in BOTH `scalar` and `dual_witness` modes, logging exact per-call wall-clock seconds (`time.perf_counter()`), prompt/response character counts, and live `lean` 4.36.0 verification seconds and axiom receipts.
4. Retain every error, timeout, or unverified witness transparently (never drop failures). Recompute Experiment 12's finite-fleet cost Pareto frontier using the measured cost multipliers $\hat{w}_{\mathrm{wall}}$ and $\hat{w}_{\mathrm{live}}$.
