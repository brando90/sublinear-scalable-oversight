# Native replay checkpoint · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/26_shared_import_native_replay_start_30Dec2026/CKPT_replay.md>

**TLDR:** All six controls passed. The full replay is running.

Created: 12-30-2026 22:23 PST

Last updated: 12-30-2026 22:36 PST

## Goal
Replay all 50 native pairs with fresh declaration environments and unchanged tactics.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Repaired the isolation toy to disable implicit binding.

## Results
6/6 controls passed.

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Read the grouped replay metadata in results/run.json after completion.

## Brando to-do
None.

## Log
12-30-2026 22:23 PST -- Fixed the replay before collecting its outcomes.
12-30-2026 22:36 PST -- Started full paired replay.
