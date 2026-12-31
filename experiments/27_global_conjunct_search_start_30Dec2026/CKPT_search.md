# Global omission search · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/27_global_conjunct_search_start_30Dec2026/CKPT_search.md>

**TLDR:** Point checks are complete.

Created: 12-30-2026 22:40 PST

Last updated: 12-30-2026 22:57 PST

## Goal
Search without test answers for a witness to an omitted conjunct on 34 eligible contracts.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Lean and Mathlib separately completed the point checks.

## Results
350 of 382 candidate slots yielded verified point violations. Universal checks still pending.

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. After the cap, verify the saved search outputs.

## Brando to-do
None.

## Log
12-30-2026 22:40 PST -- Froze finite search before generation.
12-30-2026 22:43 PST -- Locked candidate order before evaluation and began grouped execution.
12-30-2026 22:48 PST -- Checkpointed the first 298 candidate point receipts.
12-30-2026 22:50 PST -- Preserved diagnostic logs without crediting them.
12-30-2026 22:57 PST -- Captured all independent point outcomes.
