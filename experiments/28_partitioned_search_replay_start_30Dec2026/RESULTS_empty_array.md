# When deleting one entry can remove the whole array · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/28_partitioned_search_replay_start_30Dec2026/RESULTS_empty_array.md>

**TLDR:** The search found a program that returns an empty array when asked to delete index 0 from [10, 20, 30, 40]. Lean checked every surviving requirement and an independent violation of the original one.

## What changed?

[The original task](https://github.com/sunblaze-ucb/verina/blob/75c46698739ae00e81c46e973971e1bc61eaf461/datasets/verina/verina_basic_29/task.lean) requires a valid index k. The experiment removed only the length requirement, for every input. The candidate uses the ordinary reference program everywhere except this one input.

| Requirement | Why the empty array passes or fails |
|---|---|
| Return exactly one fewer element | **Fails.** The result needs three entries and has zero. We removed this requirement. |
| Keep entries before the deleted index | Passes. No natural number is less than index zero. |
| Shift later entries left by one for each remaining output index | Passes. An empty result has no output indices. |

A separate checker verified the domain, disagreement and violation on the proposed input without relying on the reference satisfaction proof. At every other valid input the reference proof supplies the retained guarantees. The witness uses the second public test input and the first proposed array constant. The proposal list did not use published answers.

## Inspect the certificate

From the experiment folder, point VERINA to the [pinned checkout](../24_native_verina_omissions_start_30Dec2026/README.md#reproduction). This command checks both source hashes against the saved receipts and prints the axiom reports.

~~~sh
python3 scripts/show_witness.py "$VERINA" verina_basic_29
~~~

This example was selected after seeing the search outcomes. It illustrates one success in the [full task ledger](results.md). Several of the other tasks test variants of the same operation. A fixed set of 34 tasks cannot establish a detection rate for new software.

[Search plan](../27_global_conjunct_search_start_30Dec2026/PREREG.md) · [Replay plan](PREREG.md) · [Dated research update](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit)
