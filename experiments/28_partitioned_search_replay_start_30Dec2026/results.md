# Partitioned proof replay · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/28_partitioned_search_replay_start_30Dec2026/results.md>

**Status:** RUNNING (started 12-30-2026 22:50 PST)

**Last updated:** 12-30-2026 23:02 PST

| Phase | Status | Evidence |
|---|---|---|
| Design | DONE | [Plan](PREREG.md) |
| Toy controls | DONE | Isolation and label checks passed |
| Smaller groups | IN PROGRESS | [Checkpoint at 150/298](results/checkpoint_150/checkpoint.json). 7 task certificates so far. The other 84 program slots remain incomplete. |

[Worked example from the partial results](RESULTS_empty_array.md). The search exposed the missing length check for array deletion. Both replay decisions remain open.

**TLDR-end:** [sublinear-scalable-oversight: Wave 4] As of 12-30-2026 23:02 PST, 150 of 298 designated slots were checked.
