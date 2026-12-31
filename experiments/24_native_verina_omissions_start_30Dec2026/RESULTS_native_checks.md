# Why disagreement is only half the evidence · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/24_native_verina_omissions_start_30Dec2026/RESULTS_native_checks.md>

**TLDR:** On the first pass, Lean verified 32/50 proposed omissions. The target was 40/50. Every task counts once.

Suppose a contract requires a certain output for every valid input. We can remove just the requirement for one input, then change the program only there. A verifier needs both a universal proof for the retained cases and a local proof that the new answer violates the old contract.

| VERINA test tasks | Point checks passed | Point checks missing |
|---|---|---|
| Retained contract proved | 32 | 2 |
| Retained proof missing | 6 | 10 |

The 32 top-left tasks are the only certificates. The proof-bearing input, the reference result, disagreement and the violated postcondition must all check on the same task. Having either half alone would have credited eight extra cases. These are exact intersections of the [50-row ledger](results/pairs.csv).

On [findProduct](results/verina_basic_45.json), 8 differed from 6 but the fixed tactics failed on the postcondition. A checker cannot count that as a certified violation. On [SquareRoot](results/verina_basic_65.json), the point checks passed but the source proof was unavailable.

The paired intact controls gave 38 refutations and 12 abstentions. An intact flag would need contradictory proofs. These controls test the pipeline's consistency. The [replay](../26_shared_import_native_replay_start_30Dec2026/results.md) asks how much of the shortfall reflects technical failures.

[Full results and limitations](results.md) · [Frozen plan](PREREG.md) · [Dated research update](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit)
