# Experiment 21 · Automatic Mathlib contract extraction (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/21_mathlib_contract_extraction_start_30Dec2026/README.md>

**TLDR:** A reviewer who samples a file needs a contract that can accept an alternative implementation. We test whether Lean can build that contract from the file's named theorem statements, without a hand-written predicate.

The [plan](PREREG.md) sets four success thresholds. Recover 80/100 originals, find indirect obligations in 25/100, accept unchanged witness types for 11/13 tasks across all three families, and recover 21/26 signature exports. [Results](results.md) and [checkpoint](CKPT_extraction.md) track failures as well as successes. This folder stays live for the paper's number verifier and technical report.

## Findings on 12-30-2026

The full-file pass reconstructed 60/100 files. Unfolding linked more statements to the target in 56/100. All three earlier programs fit on 9/13 original interfaces. [Evidence and reproduction](RESULTS_extraction.md) · [Companion document](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit)
