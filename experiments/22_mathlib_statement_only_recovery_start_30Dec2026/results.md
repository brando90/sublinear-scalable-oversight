# Experiment 22 · Reconstructing failed files from headers (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/22_mathlib_statement_only_recovery_start_30Dec2026/results.md>

**TLDR:** The second route recovered 16/40 failures, bringing coverage to 76/100 files. On 9/13 tasks all three unchanged programs fit the native interface.

**Status:** COMPLETE (started 12-30-2026 17:22 CST)

**Last updated:** 12-30-2026 18:04 CST

[Evidence and failure analysis](RESULTS_headers.md) · [Frozen plan](PREREG.md) · [Companion document](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit)

## Registered decisions

| Decision | Pass / all | Tasks | 95% interval | Minimum passes | Verdict |
|---|---:|---:|---:|---:|---|
| H22a · Recovery among failures | 16/40 | 18 | 24.4–56.5% | 20 | `NOT_SUPPORTED` |
| H22b · Either route reconstructs | 76/100 | 25 | 65.0–86.0% | 80 | `NOT_SUPPORTED` |
| H22c · Three programs fit after either route | 9/13 | 13 | 46.2–92.3% | 11 | `NOT_SUPPORTED` |

All seven endpoints are binary, higher is better. Each threshold applies to the count on the fixed test panel. The 95% intervals are percentile ranges over 10,000 whole-task bootstrap draws with replacement, weighted by the number of files, with sorted task IDs, linear quantiles and NumPy seed 20261230 reset per metric. These describe sensitivity to task mix. They exclude uncertainty about compiler load and target choice. No significance tests or multiple-comparison adjustments apply to these descriptive decisions.

## Run record

We designed this follow-up after 12 of the first 24 originals passed Experiment 21. The [second plan](https://github.com/brando90/sublinear-scalable-oversight/commit/79bcd6b) preceded all follow-up measurements. The method used every original failure exactly once in the final analysis. There was no independent holdout. A parser correction after [five provisional rows](results/initial/recovery.jsonl) added support for scoped commands and distinguished generated lemmas from rewritten declarations. We retained the [diff](results/initial/fix.patch), added a scoped fixture and reran the [controls](results/census/controls.txt). Only corrected rows enter the ledger.

Including the original passes, 28/40 P11 files were recovered. No P13b exports enter the follow-up.

[Failure rows](results/census/recovery.jsonl) · [Additional type checks](results/census/types.jsonl) · [Decision receipt](results/census/summary.json) · [Checkpoint](CKPT_headers.md)

Lean 4.22.0 with Mathlib `79e94a093aff4a60fb1b1f92d9681e407124c2ca`, Python 3.11.6, NumPy 2.2.6, local arm64 CPU, one Lean thread per invocation, 120 seconds each. The theorem library stays on Lean 4.36.0. No model inference, training, scheduler or GPU use. New paid spend was $0.00.

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] The second route recovered 16/40 failures, bringing coverage to 76/100 files. On 9/13 tasks all three unchanged programs fit the native interface.
