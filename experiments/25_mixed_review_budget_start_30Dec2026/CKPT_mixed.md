# Mixed review budget checkpoint · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/25_mixed_review_budget_start_30Dec2026/CKPT_mixed.md>

**TLDR:** 300/300 exact budgets. With five omissions and eight expensive files, varying the quotas cuts the ceiling from 50 to 48 at price 10.

Created: 12-30-2026 22:18 PST

Last updated: 12-30-2026 22:37 PST

## Goal
Compare the minimum worst-case cost of fixed and randomized quotas under exact 95% detection.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. All exact arithmetic and Lean checks passed.

## Results
Both decisions SUPPORTED. See [results](results.md).

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Verify from the root with `python3 experiments/25_mixed_review_budget_start_30Dec2026/scripts/verify_numbers.py`. No harvest pending.

## Brando to-do
None.

## Log
12-30-2026 22:18 PST -- Recorded the fixed comparison and prior knowledge.
12-30-2026 22:26 PST -- Repaired the saturated quota rule before accepting any budgets.
12-30-2026 22:36 PST -- Checked 300 cells and the exact small enumeration.
12-30-2026 22:37 PST -- Checked the 48-unit lottery in Lean and Python and reconciled every budget.
