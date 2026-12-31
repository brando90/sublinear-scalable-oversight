# Global omission search · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/27_global_conjunct_search_start_30Dec2026/CKPT_search.md>

**TLDR:** 0/34 eligible, 0/50 on the full panel, 0/5 previously witnessed and 0/29 other deletions.

Created: 12-30-2026 22:40 PST

Last updated: 12-30-2026 23:00 PST

## Goal
Search without test answers for a witness to an omitted conjunct on 34 eligible contracts.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. The original search reached its 18-minute cap. No cluster jobs.

## Results
H27a NOT_ESTABLISHED and H27b NOT_ESTABLISHED. The original run hit its 18-minute cap and is incomplete. See [results](results.md).

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Recount with `python3 experiments/27_global_conjunct_search_start_30Dec2026/scripts/verify_search.py`. The separate replay is in Study 28.

## Brando to-do
None.

## Log
12-30-2026 22:40 PST -- Froze finite search before generation.
12-30-2026 22:43 PST -- Locked candidate order before evaluation and began grouped execution.
12-30-2026 22:48 PST -- Checkpointed the first 298 candidate point receipts.
12-30-2026 22:50 PST -- Preserved diagnostic logs without crediting them.
12-30-2026 22:57 PST -- Captured all independent point outcomes.
12-30-2026 23:00 PST -- Preserved the original search and all available logs.
