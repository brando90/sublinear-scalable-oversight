# Experiment 22 checkpoint (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/22_mathlib_statement_only_recovery_start_30Dec2026/CKPT_headers.md>

Created: 12-30-2026 17:22 CST
Last updated: 12-30-2026 18:04 CST

## Goal
Test statement-only recovery on the original files Experiment 21 could not process.

## What ran
The preregistered CPU run and deterministic checks have finished. Codex owns the run and notification. No active jobs. New spend was $0.00.

## Results
The second route recovered 16/40 failures, bringing coverage to 76/100 files. On 9/13 tasks all three unchanged programs fit the native interface. See the [decision table](results.md) and [failure analysis](RESULTS_headers.md).

## Stuck / blocked
None. A well-typed program still needs a proof of satisfaction.

## Next steps
Verify the receipts with `python3 experiments/22_mathlib_statement_only_recovery_start_30Dec2026/scripts/verify_numbers.py`. The next scientific test needs task-disjoint omissions with independently checked native contracts.

## Brando to-do
None for this run.

## Log
12-30-2026 17:22 CST -- Recorded failure selection and the recovery protocol.
12-30-2026 17:29 CST -- Preserved the initial implementation diff and five rows. The corrected single worker is running locally.
12-30-2026 17:36 CST -- The corrected method recovered 9 of the 25 failures among the first 50 originals. All timeouts remain in the recovery denominator.
12-30-2026 18:01 CST -- The corrected pass recovered 16/40 originals, bringing combined coverage to 76/100. The six additional candidate attempts are complete. Awaiting the other type checks.
12-30-2026 18:04 CST -- Final receipts verified. Retained all failures and the original decisions.
