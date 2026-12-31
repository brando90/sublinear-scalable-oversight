# Native replay checkpoint · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/26_shared_import_native_replay_start_30Dec2026/CKPT_replay.md>

**TLDR:** 40/50 certificates, 0/50 clean flags and 4/50 abstentions. Recovered 8/9 technical misses with no losses.

Created: 12-30-2026 22:23 PST

Last updated: 12-30-2026 22:39 PST

## Goal
Replay all 50 native pairs with fresh declaration environments and unchanged tactics.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. All six controls and 50 paired replays completed.

## Results
Both criteria SUPPORTED on reused data. See [results](results.md).

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Recount with `python3 experiments/26_shared_import_native_replay_start_30Dec2026/scripts/verify_replay.py`. No harvest pending.

## Brando to-do
None.

## Log
12-30-2026 22:23 PST -- Fixed the replay before collecting its outcomes.
12-30-2026 22:36 PST -- Started full paired replay.
12-30-2026 22:39 PST -- Verified sources and paired receipts. No losses.
