# Verifying omissions in native Lean contracts · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/24_native_verina_omissions_start_30Dec2026/results.md>

**Status:** COMPLETE (planning began 12-30-2026 22:08 PST)

**Last updated:** 12-30-2026 23:15 PST

**H24 NOT_SUPPORTED.** 32/50 certified omissions, 0/50 clean flags and 12/50 clean abstentions. The [decision](PREREG.md) required at least 40 certificates and zero flags. All 50 pairs finished. A successful certificate proves the entire retained postcondition and a violation at the omitted input. The program and input were supplied.

**Measured run on 12-30-2026.** [22:15:02–22:35:30 PST](results/run.json). On inputs other than the changed one, the program calls the reference. The retained-contract proof rewrites that branch and uses the benchmark satisfaction proof. Only 42/50 tasks supplied one. Two brief toy checks for Study 26 overlapped the last two tasks, after the timeout cases. The measured replay began after this run ended.

| Phase | Status | Evidence |
|---|---|---|
| Freeze | DONE | [Design](PREREG.md) before selection, [inventory](inventory.json) before generation |
| Controls | PASS | [5/5](results/controls.json) after fixing indentation on toy inputs |
| Native checks | DONE | [50 pairs](results/pairs.csv) and per-task compiler logs in [results](results/) |
| Recount | PASS | [Source hashes, axiom receipts and decision](results/summary.json) |

[Read the worked example](RESULTS_native_checks.md)

## What the verifier established

| Test outcome | Count, rate and 95% reference interval | Better |
|---|---|---|
| Omission certificate | 32/50 (64%, 49.2–77.1%) | Higher |
| Flag on intact contract | 0/50 (0%, 0.0–7.1%) | Lower |
| Abstention on intact contract | 12/50 (24%, 13.1–38.2%) | Lower |

One test panel, one binary outcome per task per row. Rates range from 0 to 100%. The two-sided Clopper–Pearson intervals assume independent binomial draws. They are descriptive reference values for this fixed, proof-enriched selection. No resampling, null tests, p-values or multiplicity correction.

We selected 50 distinct IDs and function names from 189 VERINA tasks, 45 basic and five advanced. We favored available proofs. These IDs are new to the project, although related functions recur. The first test input and first unexpected return define each candidate. We remove just the corresponding case of the native contract. The paired intact requirement includes it.

* Lean proved the retained universal requirement on 34/50. Only 42/50 had a source proof block. We made no attempt to fill the missing proofs.
* A separate process without that proof checked the precondition on 41/50, reference output on 41/50, disagreement on 41/50 and a violation on 38/50. All four held on 38/50. On basic 45 the return changed from 6 to 8 on [2, 3, 4, 5]. The [fixed tactics](results/verina_basic_45.json) proved disagreement but failed to prove a violation of the pattern-matched postcondition.
* The checker proved intact satisfaction on 0/50 and ruled it out on 38/50 by specialization. A clean flag would require both satisfaction and violation. Zero flags therefore checks consistency of the harness. It cannot establish a low false-alarm rate for open-ended oversight.

## Failures and additional probes

Of 182 Lean invocations, 15 timed out on 8 tasks (basic_99, basic_15, basic_66, basic_32, basic_1, basic_48, basic_3, basic_6). One [extraction](results/verina_basic_68.json) failed on quoted numbers. Failures can overlap with missing proofs. See the [complete list](results/summary.json) for unmet obligations. No case was replaced.

1. Conditional preservation held on 42/50. Requiring the independent checks as well left 38/50. This weaker result assumes the reference meets the retained obligations.
2. Lean identified 29/50 outer conjunctions, ruled out that shape on 14/50 and left 7/50 unresolved. After globally dropping the left conjunct, 3/50 proved the remaining requirement and 3/50 also passed the independent checks. An alternative output can violate the remaining requirement. A redundant conjunct need not change the allowed outputs.

[Run metadata](results/run.json) records 1228.095 seconds on the local CPU with three one-thread Lean 4.18.0 workers, the pinned Mathlib environment and a 90-second limit per invocation. No judge, GPU or paid inference. Cost $0.00. [Experiment 26](../26_shared_import_native_replay_start_30Dec2026/results.md) reuses these pairs under a second configuration. Its results leave H24 unchanged.

**TLDR-end:** [sublinear-scalable-oversight: Wave 4] As of 12-30-2026 23:15 PST, 32/50 certified omissions, 0/50 clean flags and 12/50 clean abstentions.
