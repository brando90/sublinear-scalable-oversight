# What changed on the second pass? · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/26_shared_import_native_replay_start_30Dec2026/RESULTS_replay.md>

**TLDR:** The second configuration met the numerical target exactly, on the same 50 pairs. This result measures the checker with a supplied candidate and input.

| First-pass result | Certified on replay | Still missed |
|---|---|---|
| Already certified | 32 | 0 |
| Timeout | 7 | 1 |
| Quoted numbers | 1 | 0 |
| Other miss | 0 | 9 |

The [parser repair](results/verina_basic_68.json) converted two strings to numbers. The [remaining timeout case](results/verina_basic_48.json) now reported a signature mismatch. The replay grouped imports, ran serially and changed time limits. The paired difference of eight more certificates cannot be assigned to any single change.

The nine other misses include eight tasks without a source proof and one incomplete violation proof. Four intact checks still abstained. These exact paired counts concern one deliberately selected test panel, with no additional model, prompts or independent replicate.

[Full results and limitations](results.md) · [Frozen plan](PREREG.md) · [Dated research update](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit)
