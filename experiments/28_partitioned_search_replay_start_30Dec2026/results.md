# Partitioned proof replay · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/28_partitioned_search_replay_start_30Dec2026/results.md>

**Status:** COMPLETE (planning began 12-30-2026 22:50 PST)

**Last updated:** 12-30-2026 23:15 PST

**H28a SUPPORTED. H28b NOT_SUPPORTED.** 11/34 eligible, 11/50 on the full panel, 1/5 previously witnessed and 10/29 other deletions. The first decision required all 298 universal slots to escape the group timeout on identical sources. The second required at least 3/5 recoveries, 5/29 additions and no intact flags.

**The recovery criterion became unreachable.** Three of the five previously witnessed deletions (Abs, hasOppositeSign and minOfThree) were in the eight unfinished Mathlib tasks. At most two of five could have passed with this replay scope. Compare passed and myMin did not. We retain the frozen threshold and the original denominator. The failure therefore cannot isolate a weakness of the proposal rule. Ten additional tasks yielded witnesses, including three variants of swapping. There is no independent replication.

**Measured run on 12-30-2026.** [22:59:29–23:03:09 PST](results/run.json), after the original search stopped. The partial replay met the additions target with 10/29 against a minimum of five. It missed the recovery target with 1/5 against a minimum of three. Five of 34 tasks lacked a source proof for the unchanged branch. This limitation can overlap the timeouts.

| Phase | Status | Evidence |
|---|---|---|
| Freeze | DONE | [Design](PREREG.md) after the 298-slot timeout |
| Controls | PASS | [Isolation](results/controls.json), [deletion toys](results/toys.json) and answer stripping |
| Replay | DONE | 298/298 processed, 0 unresolved. [Timings](results/run.json) and [proof receipts](results/universal.json.gz) |
| Recount | DONE | [Task table](results/tasks.csv) and [summary](results/summary.json) |

| Outcome on the fixed test panel | Count |
|---|---|
| Task with any certificate | 11/34 eligible, 11/50 overall |
| Previously witnessed deletion | 1/5 |
| Newly witnessed deletion | 10/29 |
| Candidate slots yielding a certificate | 25/382 |
| First successful input index 1, 2, 3 | 4, 3, 4 tasks respectively |
| Intact flag observed | 0/34 |
| Candidate refuted on intact specification | 34/34 |
| Intact abstention | 0/34 |

The original and revised task counts must not be added. Of the same 34 tasks, 0 had certificates in both, 11 gained one, 0 lost one and 23 had neither. Higher yield and fewer observed flags and abstentions are better. The 16 ineligible tasks remain in the panel denominator of 50.

## What changed

The original 84 Mathlib candidates (eight tasks) still lack a complete universal proof side. All count as misses. At least one intact candidate on each task was refuted by the independent point proof. This is compatible with a missing proof of the weakened contract. [The array example](RESULTS_empty_array.md) illustrates the extra evidence required for a positive result. The [checkpoint at 150 checks](results/checkpoint_150/checkpoint.json) recorded seven provisional task certificates with 148 slots pending. Those 150 checks are part of the final 298.

We replayed only the universal half of 298 proposals from the [original study](../27_global_conjunct_search_start_30Dec2026/results.md). We used the same probe hashes in groups of at most 30. We retained every original point outcome, all 84 Mathlib candidates and all failures outside the designated group. The replay took 219.956 seconds on the local CPU with one Lean 4.18.0 worker. This is additional work, not the end-to-end latency. Changes in machine load can matter. No model, GPU or paid API. Cost $0.00.

Certificates require a native proof of the surviving conjunct at every valid input and a separate proof of the domain, disagreement and a violated original postcondition at the changed input. No new task or proposal was introduced. An intact flag is structurally inconsistent. An abstention is inconclusive. The same 34 test tasks had already been screened for an outer conjunction and the five known deletions had already been witnessed. No prevalence, population sensitivity or test of significance follows from these fixed counts.

**TLDR-end:** [sublinear-scalable-oversight: Wave 4] As of 12-30-2026 23:15 PST, 11/34 eligible, 11/50 on the full panel, 1/5 previously witnessed and 10/29 other deletions.
