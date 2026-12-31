# Native verification with shared imports · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/26_shared_import_native_replay_start_30Dec2026/results.md>

**Status:** COMPLETE (planning began 12-30-2026 22:23 PST)

**Last updated:** 12-30-2026 23:15 PST

**H26a SUPPORTED.** This configuration reached the threshold exactly. 40/50 certificates, 0/50 clean flags and 4/50 abstentions. Recovered 8/9 technical misses with no losses.

**H26b SUPPORTED.** Seven of the eight timeout cases and the single extraction failure became certificates. The original [32/50 decision](../24_native_verina_omissions_start_30Dec2026/results.md) remains NOT_SUPPORTED. Reuse of the same tasks rules out treating this as independent confirmation.

**Measured run on 12-30-2026.** [22:35:40–22:37:46 PST](results/run.json), after Study 24 ended. Two earlier toy checks ran at 22:34:54–22:34:57 and 22:35:17–22:35:19 PST during the final two first-pass tasks. We reused the supplied satisfaction proof away from the changed input. Only 42/50 tasks supplied one.

| Phase | Status | Evidence |
|---|---|---|
| Freeze | DONE | [Replay plan after interim first-pass results](PREREG.md) |
| Controls | PASS | [6/6](results/controls.json), including isolation across tasks |
| Paired replay | DONE | [50 test pairs](results/pairs.csv) and [compiler receipts](results/) |
| Recount | PASS | [Source and axiom checks](results/summary.json) |

| Binary test outcome | Count, rate and 95% reference interval | Better |
|---|---|---|
| Omission certificate | 40/50 (80%, 66.3–90.0%) | Higher |
| Clean flag | 0/50 (0%, 0.0–7.1%) | Lower |
| Clean abstention | 4/50 (8%, 2.2–19.2%) | Lower |

Each rate ranges from 0 to 100%. The two-sided Clopper–Pearson intervals illustrate independent binomial sampling with tasks as units. The tasks were selected preferentially for proof availability, and similar functions recur. No resampling, hypothesis tests, p-values or multiplicity adjustment.

[Read the worked example](RESULTS_replay.md)

## Where the gains came from

| First pass | Replay certificate | Replay miss |
|---|---|---|
| Certificate | 32 | 0 |
| Miss | 8 | 10 |

The difference, replay minus first pass, is eight certificates on 50 tasks. Seven timeouts were recovered. Basic 48 still failed because the generator passed an explicit proof argument to a [function that returned a Boolean without it](results/verina_basic_48.json). On [basic 68](results/verina_basic_68.json) two quoted decimal fields became natural numbers. The other 49 tasks had byte-identical probe sources before import grouping. Eight tasks had no supplied proof. On basic 45, the verifier could establish a different answer but could not prove a violation. All ten misses remain in the denominator.

Lean verified 41/50 retained contracts and 46/50 independent point checks. Both held on 40/50. The same candidate was refuted on 46/50 intact contracts. The rest were abstentions. Flagging requires incompatible proofs, so the zero is a consistency check. In the global left-conjunct deletion diagnostic, 34/50 tasks had a confirmed outer conjunction and 5/50 produced a witness with the remaining requirement proved everywhere. Unknown semantic redundancy precludes interpreting that fraction as sensitivity.

## Implementation and limits

The [driver](scripts/Batch.lean) starts each task from the immutable imported environment. The first isolation toy accidentally allowed Lean to bind an unknown name implicitly. It failed by type mismatch. Disabling implicit binding on that toy produced the required unknown-identifier diagnostic before any measured replay. We preserved the original generator and tactics.

The [local CPU run](results/run.json) took 126.414 seconds including controls. Eight one-thread Lean 4.18.0 invocations processed 39 Lean and 11 Mathlib tasks, by side and phase, with a 240-second group cap. No group timed out. Import reuse, parser changes, serialization, time limits and machine load all differ or can differ. Neither the speed difference nor the certificate gain identifies one cause. No judge, GPU or model generation. Cost $0.00.

**TLDR-end:** [sublinear-scalable-oversight: Wave 4] As of 12-30-2026 23:15 PST, 40/50 certificates, 0/50 clean flags and 4/50 abstentions. Recovered 8/9 technical misses with no losses.
