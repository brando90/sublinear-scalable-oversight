# A 17-ticket inspection plan · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/25_mixed_review_budget_start_30Dec2026/RESULTS_inspection_lottery.md>

**TLDR:** For five omissions among 42 automatic and eight expensive reviews, a lottery can guarantee 95% detection at a cost of 48. The best fixed counts cost 50.

Assume the groups are known and a check always recognizes an omission in its group. Assign each ticket a pair of counts. Draw one ticket at random, then sample uniformly without replacement within each group. A direct review costs ten automatic checks.

| Tickets | Automatic checks | Direct checks | Maximum cost |
|---|---|---|---|
| 6 | 28 | 2 | 48 |
| 10 | 18 | 3 | 48 |
| 1 | 8 | 4 | 48 |

Each ticket spends exactly 48 if no defect appears. With the ticket hidden, even the most difficult split of five omissions has miss probability at most 1247/24990. Sampling at most 47 cost units cannot meet the same guarantee. The [Lean theorem](../../lean/SublinearOversight/MixedReview.lean) verifies this particular comparison. The [Python check](scripts/test_mixed_review.py) recovers the fractions exactly.

These are hypothetical cost units. The partition and perfect recognition are assumptions. If defects concentrate among the eight expensive files, checking only the 42 cheap files could miss them all.

[Full results and limitations](results.md) · [Frozen plan](PREREG.md) · [Dated research update](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit)
