# Global omission search · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/27_global_conjunct_search_start_30Dec2026/CKPT_search.md>

**TLDR:** The universal group hit its time limit.

Created: 12-30-2026 22:40 PST

Last updated: 12-30-2026 22:50 PST

## Goal
Search without test answers for a witness to an omitted conjunct on 34 eligible contracts.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. 298 point checks finished. Their universal proof group timed out.

## Results
No certificates for those candidates. The other 84 are still running.

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Conclude the original paired count before the separate smaller-group replay.

## Brando to-do
None.

## Log
12-30-2026 22:40 PST -- Froze finite search before generation.
12-30-2026 22:43 PST -- Locked candidate order before evaluation and began grouped execution.
12-30-2026 22:48 PST -- Checkpointed the first 298 candidate point receipts.
12-30-2026 22:50 PST -- Preserved diagnostic logs without crediting them.
