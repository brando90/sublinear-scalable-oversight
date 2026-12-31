# Can smaller groups isolate search timeouts? · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/28_partitioned_search_replay_start_30Dec2026/PREREG.md>

**TLDR:** Replay only the lost universal proof side on 298 fixed candidates in smaller groups. Preserve every candidate, tactic, point check and earlier decision.

## What was known on 12-30-2026

[Study 27](../27_global_conjunct_search_start_30Dec2026/PREREG.md) is still running. The 298 Lean-only point checks finished, with 277 proved violations. Their entire universal group exceeded 300 seconds and has no clean replays. An unscored diagnostic snapshot contains 220 preliminary logs. We know the five earlier supplied witnesses and the 34 eligible tasks. The Mathlib groups are pending. This protocol is a response to that timeout, frozen before a smaller-group run. It creates no new proposals, labels, tasks, source proofs or tests of statistical significance.

## Frozen procedure

* Use the exact [382 candidate slots](../27_global_conjunct_search_start_30Dec2026/results/proposals.json) and all 50 test tasks in Study 27. The manifest at d648d74 fixes order, inputs by index and alternative returns. Copy the [entire protocol](../27_global_conjunct_search_start_30Dec2026/PREREG.md) for the typed search, definition of a certificate, intact controls, grouping by import and proof side, proof tactics, permitted axioms and evaluation. Use only the Study 27 generator, its driver, Lean and Mathlib 4.18.0, the same VERINA tree and source hashes. No model, prompts, decoding, randomness, training or validation. No answer fields in proposals.
* Replace exactly the 298 timed-out Lean-only universal records in a separate copy. Keep every completed point side and all 84 Mathlib candidates unchanged, including any failures. Partition the 298 in order into consecutive groups of at most 30 candidates, without reference to success or task. Run each group's probe and clean replay exactly as before, including the same 300-second ceiling for a process. Use the same six environment controls, three deletion toys and answer-stripping test first. Require identical probe hashes for replaced records. Retain uncompleted and timed-out candidates as misses, never give credit for a probe alone. No extension, further subdivision or further run.
* One local CPU thread at a time, 18 minutes total for this follow-up including controls. Stop at the cap and retain partial results. No model or GPU calls, no external charges ($0.00).

## Decision and interpretation

H28a asks if all 298 candidates escape the group timeout with no changes to their probe sources. Require zero group timeouts on this replay and all 298 hashes matching. H28b asks if the resulting full-panel ledger meets **both** preexisting thresholds, ≥3/5 recoveries, ≥5/29 additional discoveries and zero flags among the 34 eligible intact controls. Report each component, task-level abstentions, the first successful input index, total yield out of 34 and 50, candidate slots and the paired task changes against the original. Higher yield and fewer flags, abstentions and timeouts are better. Use SUPPORTED if met, NOT_SUPPORTED if missed, NOT_ESTABLISHED for interrupted runs, source mismatches or failed controls. Preserve Study 27 separately. Do not pool runs or attribute changes solely to group size. Report exact counts only, with no p-values, intervals, resampling or multiplicity correction. The 29 have unknown semantic status.

## ICML 2027 form

**Yes.** The paper contains new statistical analyses. This deterministic, outcome-informed diagnostic has a separate Git plan before its replay. It uses no fresh holdout and cannot change the initial outcome. Registration across the paper is partial. No anonymous external registration is claimed.
