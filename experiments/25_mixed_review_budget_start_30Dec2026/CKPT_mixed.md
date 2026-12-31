# Mixed review budget checkpoint · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/25_mixed_review_budget_start_30Dec2026/CKPT_mixed.md>

**TLDR:** All 300 numerical certificates passed.

Created: 12-30-2026 22:18 PST

Last updated: 12-30-2026 22:36 PST

## Goal
Compare the minimum worst-case cost of fixed and randomized quotas under exact 95% detection.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Recomputed both scenarios after the first pass.

## Results
At ten times the cost, lotteries lower budgets for 15/50 and 21/50 counts.

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Run the Lean checks with (cd lean && lake build).

## Brando to-do
None.

## Log
12-30-2026 22:18 PST -- Recorded the fixed comparison and prior knowledge.
12-30-2026 22:26 PST -- Repaired the saturated quota rule before accepting any budgets.
12-30-2026 22:36 PST -- Checked 300 cells and the exact small enumeration.
