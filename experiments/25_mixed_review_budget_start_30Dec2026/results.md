# The cost of mixing automatic and direct inspections · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/25_mixed_review_budget_start_30Dec2026/results.md>

**Status:** COMPLETE (planning began 12-30-2026 22:18 PST)

**Last updated:** 12-30-2026 23:15 PST

**H25a SUPPORTED.** All 300 pairs of upper and lower certificates passed independent rational checks. The [Lean proof](../../lean/SublinearOversight/MixedReview.lean) checks the general weighted contradiction. Separately, `mixed_review_example` checks scaled inequalities by kernel computation. It does not invoke the general theorem. The connection between the product formula and binomial coefficients, and the reduction from adaptive paths to counts, are analytical.

**H25b SUPPORTED.** At ten times the cost, randomizing quotas strictly reduced the maximum budget for 15/50 and 21/50 omission counts in the two scenarios. The largest gains were 4 and 9 cost units, respectively.

| Phase | Status | Evidence |
|---|---|---|
| Design | DONE | [Frozen grid and criteria](PREREG.md) |
| Numerical computation | PASS | [300 certificates](results/certificates.jsonl) and [summary](results/summary.json) |
| Independent checks | PASS | Enumeration of 165,688 pairs in 3,696 cells for N = 1 through 7. Both orientations agreed. |
| Formal checks | PASS | [3/3 tracked declarations](../../lean/receipts/mixed_review_lean_check.json) in Lean 4.36.0 |

[Read the worked example](RESULTS_inspection_lottery.md)

## How much does randomization buy?

Each collection has 50 files and K omissions anywhere, K = 1 through 50 per row. An automatic check costs one and direct review costs c per file. The partition is known for free, both methods are perfect within their respective groups and no other clue is available. H is the size of the direct group. The two illustrations use eight missing proof blocks and [18 first-pass misses](../24_native_verina_omissions_start_30Dec2026/results.md). Neither is an established count of permanent blind spots or defects.

| H | c | Lower cost with a lottery | Max saving | First K at max | K = 1 | K = 5 | K = 10 |
|---|---|---|---|---|---|---|---|
| 8 | 1 | 10/50 | 1 | 2 | — | — | — |
| 8 | 5 | 15/50 | 2 | 3 | — | — | — |
| 8 | 10 | 15/50 | 4 | 3 | 120/119 | 50/48 | 24/23 |
| 18 | 1 | 8/50 | 1 | 1 | — | — | — |
| 18 | 5 | 21/50 | 5 | 1 | — | — | — |
| 18 | 10 | 21/50 | 9 | 1 | 211/202 | 94/88 | 48/46 |

The last three columns report fixed/randomized ceilings for price 10 only. Units range from zero to the cost of a census. Lower is better. Savings are fixed minus randomized. Both policies sample files uniformly without replacement within each group. Every split must give at least 95% detection and no clean alarms. With automatic checks alone, the first feasible K is 9 for H = 8 and 19 for H = 18.

## One lottery a reviewer can implement

With eight expensive files, five omissions and price 10, draw one of (28, 2), (18, 3), (8, 4) automatic and direct quotas with probabilities 6/17, 10/17 and 1/17. Every outcome costs 48. The largest miss probability over the six splits is 1247/24990, below 1/20. At cost 47 or less an adversary choosing two, three, four or five expensive omissions with probabilities 2/6, 1/6, 2/6 and 1/6 forces a miss probability of at least 2123/41328, above 1/20. Fixed quotas first work at 50. These shorter weights reproduce the same preregistered cell in [Lean](../../lean/SublinearOversight/MixedReview.lean) and [Python](scripts/test_mixed_review.py).

For each seed follow the clean path until the budget runs out or the audit accepts. An omission outside its queried positions would produce the same transcript. For b expensive omissions the fraction of placements missed is the product of two hypergeometric miss probabilities. Any adaptive strategy induces a distribution over the counts on its clean paths. Conversely a lottery over counts followed by uniform sampling implements the corresponding average for every placement. A quota distribution attaining the target and a distribution over splits forcing a strictly larger miss at the same budget contradict each other by averaging the same finite matrix in opposite orders.

## Verification history

The independent product check rejected an early proposed lower bound at H = 8, K = 1 and price five. At budget 79 the search discarded (42, 7) while keeping (42, 0). The corrected search retains the last point on this plateau. It gives 79 for mixed review and 80 for fixed quotas. A regression test rejects the faulty certificate. The final checks included dominated pairs for every lower bound and compared all unit-price optima to ordinary uniform sampling.

One local CPU run took 0.847 seconds for 300 certificates and 0.313 seconds for independent verification. Linear programming only proposed weights. All acceptance inequalities used exact arithmetic. No train or validation data, model, judge, GPU, resampling, intervals, p-values or paid calls. Cost $0.00.

**TLDR-end:** [sublinear-scalable-oversight: Wave 4] As of 12-30-2026 23:15 PST, 300/300 exact budgets. With five omissions and eight expensive files, varying the quotas cuts the ceiling from 50 to 48 at price 10.
