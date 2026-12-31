# Partitioned replay · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/28_partitioned_search_replay_start_30Dec2026/CKPT_partition.md>

**TLDR:** The smaller-group replay is running.

Created: 12-30-2026 22:50 PST

Last updated: 12-30-2026 23:00 PST

## Goal
Retest exactly the 298 lost universal checks in ten groups.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Toy checks passed, first 60 slots completed.

## Results
No decision until the designated checks finish.

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Verify receipts with python3 scripts/verify_partition.py.

## Brando to-do
None.

## Log
12-30-2026 22:50 PST -- Froze replay in response to one group timeout.
12-30-2026 23:00 PST -- Started after the first search stopped. The 84 missing Mathlib proof sides remain misses.
