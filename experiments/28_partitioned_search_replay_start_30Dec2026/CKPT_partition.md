# Partitioned replay · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/28_partitioned_search_replay_start_30Dec2026/CKPT_partition.md>

**TLDR:** 11/34 eligible, 11/50 on the full panel, 1/5 previously witnessed and 10/29 other deletions.

Created: 12-30-2026 22:50 PST

Last updated: 12-30-2026 23:03 PST

## Goal
Retest exactly the 298 lost universal checks in ten groups.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Partitioned replay stopped and all available receipts were checked.

## Results
H28a SUPPORTED and H28b NOT_SUPPORTED. See [results](results.md).

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Run `python3 experiments/28_partitioned_search_replay_start_30Dec2026/scripts/verify_partition.py` from the root. No further trial planned.

## Brando to-do
None.

## Log
12-30-2026 22:50 PST -- Froze replay in response to one group timeout.
12-30-2026 23:00 PST -- Started after the first search stopped. The 84 missing Mathlib proof sides remain misses.
12-30-2026 23:02 PST -- Verified all source hashes at the 150-candidate checkpoint.
12-30-2026 23:03 PST -- Verified hashes, task transitions and intact controls.
