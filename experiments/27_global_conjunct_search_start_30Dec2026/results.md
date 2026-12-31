# Constructing witnesses for known deletions · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/27_global_conjunct_search_start_30Dec2026/results.md>

**Status:** INTERRUPTED (planning began 12-30-2026 22:40 PST)

**Last updated:** 12-30-2026 23:15 PST

**H27a NOT_ESTABLISHED. H27b NOT_ESTABLISHED.** 0/34 eligible, 0/50 on the full panel, 0/5 previously witnessed and 0/29 other deletions. The criteria required at least three of five recoveries and five of 29 additional certificates respectively, each with zero intact flags. The original run hit its 18-minute cap and is incomplete.

**Measured run on 12-30-2026.** Approximately 22:41:26–22:59:27 PST from the console file's creation and last write. The [interrupted record](results/run.json) contains group durations and the limit. We chose the deletion and inspected output types before freezing the menus. Candidates call the reference away from the proposed input. The retained proof requires a source proof, available on 29/34 tasks. This tests witness construction given a known deletion and the reference.

| Phase | Status | Evidence |
|---|---|---|
| Design and controls | DONE | [Frozen design](PREREG.md), [isolation](results/controls.json) and [deletion toys](results/toys.json). Changing the answer fields did not change proposals. |
| Proposals | DONE | [382 fixed slots](results/proposals.json) in 34 tasks |
| Lean-only point checks | DONE | [277 violations in 298 slots](results/lean_point_checkpoint.json.gz) |
| Lean-only universal checks | TIMED OUT | The 298-slot group exceeded 300 seconds. [Snapshot of 220 preliminary logs](results/unscored_probe_snapshot.json.gz), preserved before the deadline and never scored. |
| Panel | INTERRUPTED | [Timing](results/run.json), [retained logs](results/logs.json.gz), [task ledger](results/tasks.csv) and [recount](results/summary.json) |

| Outcome on the fixed test panel | Count |
|---|---|
| Task with any certificate | 0/34 eligible, 0/50 overall |
| Previously witnessed deletion | 0/5 |
| Newly witnessed deletion | 0/29 |
| Candidate slots yielding a certificate | 0/382 |
| First successful input index 1, 2, 3 | 0, 0, 0 tasks respectively |
| Intact flag observed | 0/34 |
| Candidate refuted on intact specification | 34/34 |
| Intact abstention | 0/34 |

Higher yield and lower flags and abstentions are better. Counts are exact for the fixed decisions. A flag requires incompatible proofs, making zero observed flags a consistency check. Missing proofs remain misses, and absence of a flag does not count as a successful refutation. In total 298 candidate slots carry explicit timeouts and 84 additional slots lack a completed proof side. The 16 ineligible tasks contribute zero yield to the 50-task panel. No frequency estimate for natural omissions or significance test is warranted.

[Why the deadline matters](RESULTS_deadlines.md)

## A more demanding omission

For each confirmed outer conjunction in [Study 26](../26_shared_import_native_replay_start_30Dec2026/results.md) we remove its left member on **every** valid input. At most three public input rows and up to four constants per return type give the proposals. The [generator](scripts/search.py) receives only input dictionaries and signatures. The candidate program changes the reference on the proposed input alone. The reference is visible to the proof checker. No test answers are needed.

Lean must certify the entire surviving requirement, including at the proposed input. Independently it must establish the input domain, a difference from the reference and an actual violation of the full postcondition. Only successful clean replays count. Repeated candidate slots do not create new tasks. The first complete certificate defines the first successful input. A deleted conjunct might be redundant, so the 29 other tasks have unknown defect status.

## Timing and provenance

The point side completed for all 382 candidates on 34 eligible tasks. [350/382 point violations](results/all_point_checkpoint.json.gz) do not suffice for a certificate. All 34 tasks had at least one refutation of intact satisfaction by specialization. None had a complete universal replay. **The observed zero is a consequence of the deadline. It supplies no estimate of search accuracy.**

After the Lean-only timeout, the overall cap interrupted the 84 Mathlib universal probes. [41 preliminary diagnostics](results/unscored_mathlib_snapshot.json.gz) were saved before the deadline. None counted. The interrupted process had already saved all completed sides. It stopped before writing the timing summary, so only the six completed group timings were recovered from the [console log](results/timeout.txt). The runner now preserves that metadata automatically on interruption. This change did not generate or score any new candidate.

One local CPU thread with Lean and Mathlib 4.18.0. No model, prompts, GPU, resampling or paid calls. Cost $0.00. The test harness initially imported an older experiment's identically named Python module when the entire repository was tested. Running that test in a fresh process fixed the collision without changing measured code. [Experiment 28](../28_partitioned_search_replay_start_30Dec2026/results.md) was planned only after the 298-slot group timed out.

**TLDR-end:** [sublinear-scalable-oversight: Wave 4] As of 12-30-2026 23:15 PST, 0/34 eligible, 0/50 on the full panel, 0/5 previously witnessed and 0/29 other deletions.
