# Mixed review budget checkpoint · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/25_mixed_review_budget_start_30Dec2026/CKPT_mixed.md>

**TLDR:** The first scenario passes the arithmetic checks. Formal verification is pending.

Created: 12-30-2026 22:18 PST

Last updated: 12-30-2026 22:26 PST

## Goal
Compare the minimum worst-case cost of fixed and randomized quotas under exact 95% detection.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Registered aa1ee28. The independent lower check rejected an incorrect quota deletion. A regression test covers that case.

## Results
150/150 budgets at H=8 checked. At relative cost 10, 15/50 strict improvements. Exact finite calculations.

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. After Study 24, run `python3 experiments/25_mixed_review_budget_start_30Dec2026/scripts/budget.py` and independently check every record.

## Brando to-do
None.

## Log
12-30-2026 22:18 PST -- Recorded the fixed comparison and prior knowledge.
12-30-2026 22:26 PST -- Repaired the saturated quota rule before accepting any budgets.
