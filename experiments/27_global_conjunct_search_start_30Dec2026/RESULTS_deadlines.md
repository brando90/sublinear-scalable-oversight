# What a timed-out search can establish · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/27_global_conjunct_search_start_30Dec2026/RESULTS_deadlines.md>

**TLDR:** A point violation is insufficient evidence of a missing requirement. The run generated 382 proposals, but its deadlines prevented every universal proof replay. Both decisions are NOT_ESTABLISHED.

| VERINA test group | Candidates | Independent point violations | Universal replay |
|---|---|---|---|
| 26 Lean-only tasks | 298 | 277 | 300-second group limit |
| 8 tasks importing Mathlib | 84 | 73 | Overall 18-minute limit |

For example, if a contract requires an answer to be both nonnegative and equal to a particular value, removing nonnegativity can leave the remaining equality just as restrictive. A wrong answer can violate that equality. The verifier must prove **every** surviving requirement at all valid inputs before treating it as evidence for an omission.

At least one intact candidate was refuted on each of 34 tasks. No intact flag was observed. No positive sensitivity claim follows. The [separate replay](../28_partitioned_search_replay_start_30Dec2026/results.md) addresses only the lost Lean-only group.

[Timing and receipts](results.md) · [Original plan](PREREG.md) · [Dated research update](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit)
