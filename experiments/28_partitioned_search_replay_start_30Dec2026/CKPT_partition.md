# Partitioned replay · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/28_partitioned_search_replay_start_30Dec2026/CKPT_partition.md>

**TLDR:** First 150/298 slots verified. Seven new task certificates so far.

Created: 12-30-2026 22:50 PST

Last updated: 12-30-2026 23:02 PST

## Goal
Retest exactly the 298 lost universal checks in ten groups.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Five smaller groups finished, both controls passed.

## Results
7/34 task certificates so far. See the [array example](RESULTS_empty_array.md).

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Finish the remaining registered groups and recount.

## Brando to-do
None.

## Log
12-30-2026 22:50 PST -- Froze replay in response to one group timeout.
12-30-2026 23:00 PST -- Started after the first search stopped. The 84 missing Mathlib proof sides remain misses.
12-30-2026 23:02 PST -- Verified all source hashes at the 150-candidate checkpoint.
