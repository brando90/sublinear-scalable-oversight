# Experiment 21 checkpoint (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/21_mathlib_contract_extraction_start_30Dec2026/CKPT_extraction.md>

Created: 12-30-2026 17:08 CST
Last updated: 12-30-2026 18:04 CST

## Goal
Reconstruct contracts from original Mathlib statements and check witness type portability.

## What ran
The preregistered CPU run and deterministic checks have finished. Codex owns the run and notification. No active jobs. New spend was $0.00.

## Results
The full-file pass reconstructed 60/100 files. Unfolding linked more statements to the target in 56/100. All three earlier programs fit on 9/13 original interfaces. See the [decision table](results.md) and [failure analysis](RESULTS_extraction.md).

## Stuck / blocked
None. A well-typed program still needs a proof of satisfaction.

## Next steps
Verify the receipts with `python3 experiments/22_mathlib_statement_only_recovery_start_30Dec2026/scripts/verify_numbers.py`. The next scientific test needs task-disjoint omissions with independently checked native contracts.

## Brando to-do
None for this run.

## Log
12-30-2026 17:08 CST -- Recorded the pre-run plan.
12-30-2026 17:16 CST -- Controls passed. Reduced concurrency after four 120-second timeouts. Single writer, $0.00 spent.
12-30-2026 17:36 CST -- The full-file check passed on 25 of the first 50 originals. In 23 of those, unfolding local definitions revealed additional links.
12-30-2026 18:01 CST -- Full-file reconstruction passed on 60/100 originals. Unfolding added links in 56/100. Separately, 12/26 exports passed. Candidate checks are running.
12-30-2026 18:04 CST -- Final receipts verified. Retained all failures and the original decisions.
