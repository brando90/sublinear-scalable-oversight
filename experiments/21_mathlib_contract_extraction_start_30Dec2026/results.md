# Experiment 21 · Automatic Mathlib contracts (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/21_mathlib_contract_extraction_start_30Dec2026/results.md>

**TLDR:** The full-file pass reconstructed 60/100 files. Unfolding linked more statements to the target in 56/100. All three earlier programs fit on 9/13 original interfaces.

**Status:** COMPLETE (started 12-30-2026 17:08 CST)

**Last updated:** 12-30-2026 18:04 CST

[Evidence and failure analysis](RESULTS_extraction.md) · [Frozen plan](PREREG.md) · [Companion document](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit)

## Registered decisions

| Decision | Pass / all | Tasks | 95% interval | Minimum passes | Verdict |
|---|---:|---:|---:|---:|---|
| H21a · Full-file reconstruction | 60/100 | 25 | 47.0–73.0% | 80 | `NOT_SUPPORTED` |
| H21b · Extra links after unfolding | 56/100 | 25 | 42.0–70.0% | 25 | `SUPPORTED` |
| H21c · Three programs fit the original interface | 9/13 | 13 | 46.2–92.3% | 11 | `NOT_SUPPORTED` |
| H21d · Export reconstruction | 12/26 | 13 | 26.9–65.4% | 21 | `NOT_SUPPORTED` |

All seven endpoints are binary, higher is better. Each threshold applies to the count on the fixed test panel. The 95% intervals are percentile ranges over 10,000 whole-task bootstrap draws with replacement, weighted by the number of files, with sorted task IDs, linear quantiles and NumPy seed 20261230 reset per metric. These describe sensitivity to task mix. They exclude uncertainty about compiler load and target choice. No significance tests or multiple-comparison adjustments apply to these descriptive decisions.

## Run record
The [plan](https://github.com/brando90/sublinear-scalable-oversight/commit/ceebcfd) preceded implementation and measurement. [Controls](results/census/controls.txt) verified a hidden obligation, a correct implementation and a same-type violation. Four simultaneous workers completed the first six files with two passes and four timeouts. We stopped unfinished invocations 007–010, retained all six outcomes and resumed at 007 with one worker. Results reflect competing CPU load. A timeout is an operational failure and gives no evidence of a defect in the file.

The 26 exports are derived from 26 of the 100 originals. The overlapping P11 subset passed on 18/40. The [follow-up](../22_mathlib_statement_only_recovery_start_30Dec2026/results.md) keeps these decisions fixed.

[Extraction rows](results/census/extraction.jsonl) · [Type checks](results/census/types.jsonl) · [Decision receipt](results/census/summary.json) · [Checkpoint](CKPT_extraction.md)

Lean 4.22.0 with Mathlib `79e94a093aff4a60fb1b1f92d9681e407124c2ca`, Python 3.11.6, NumPy 2.2.6, local arm64 CPU, one Lean thread per invocation, 120 seconds each. The theorem library stays on Lean 4.36.0. No model inference, training, scheduler or GPU use. New paid spend was $0.00.

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] The full-file pass reconstructed 60/100 files. Unfolding linked more statements to the target in 56/100. All three earlier programs fit on 9/13 original interfaces.
