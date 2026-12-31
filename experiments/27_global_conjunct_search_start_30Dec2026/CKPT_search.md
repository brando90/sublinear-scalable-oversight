# Global omission search · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/27_global_conjunct_search_start_30Dec2026/CKPT_search.md>

**TLDR:** Frozen 382 proposals for 34 tasks. Measured search running.

Created: 12-30-2026 22:40 PST

Last updated: 12-30-2026 22:43 PST

## Goal
Search without test answers for a witness to an omitted conjunct on 34 eligible contracts.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Toy checks passed including the label stripping check.

## Results
No complete paired outcomes yet.

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. After search finishes verify with python3 scripts/verify_search.py from this folder.

## Brando to-do
None.

## Log
12-30-2026 22:40 PST -- Froze finite search before generation.
12-30-2026 22:43 PST -- Locked candidate order before evaluation and began grouped execution.
