# How much direct review is unavoidable after extraction fails? (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/23_unsupported_file_review_budget_start_30Dec2026/RESULTS_review.md>

**TLDR:** With 100 unsupported files and a single hidden omission, a reviewer needs a worst-case budget of 95 distinct inspections to guarantee 95% detection even with perfect recognition. The result assumes that looking elsewhere reveals nothing about the omission. See the [ledger](results.md), [plan](PREREG.md) and [companion document](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit).

## Analytical reduction

Suppose H files cannot be reviewed automatically. A hidden placement is any B-subset of these files, with 1 ≤ B ≤ H. Fix the extraction pattern and every observation outside the placement. Until a reviewer inspects a file in the placement, the transcript for a given random seed agrees with the clean transcript for that seed. The reviewer may choose files adaptively. Let r be a cap on distinct unsupported files reviewed on any path, with 0 ≤ r ≤ H.

There are M = choose(H,B) placements. An accepting clean path leaves at least H−r files untouched. Every placement within these files produces the same decision, giving at least L = choose(H−r,B) misses on that seed. We take choose(a,b) as zero when b exceeds a. This step supplies the premise of the formal result. It can fail if other observations reveal where the omissions are or the extraction pattern changes with the placement.

## Lean-checked finite incidence bound

In [UnsupportedReview.lean](../../lean/SublinearOversight/UnsupportedReview.lean), rows index n equally likely seeds (n > 0) and columns index M placements. A true cell records a miss. For c = 19 or 20, at least c n / 20 seeds must accept a clean collection. At least L misses occur in each such row. At most n / 20 misses occur per column. Summing by rows and columns gives c n L / 20 ≤ n M / 20 and therefore **c L ≤ M**. This counts dependent events and needs no independence across reviewed files. For B = 1, the 5% clean rejection allowance requires **19r ≥ 18H**. With zero clean rejection, **20r ≥ 19H**. The concrete instance gives nonzero miss counts and equality for H = 19 and 20, respectively.

The [build](results/build.txt), [axiom report](results/lean_check.json) and [root check](results/root_check.txt) cover the finite counting argument, singleton corollaries and a satisfiable instance. From the repository root run the Lean build and the [declaration checker](../../paper_latex_and_notes/exp17_integration_27Dec2026/check_theorems_17.py) described in the [reproduction guide](../../paper_latex_and_notes/README.md#reproduction). The standalone lean_check.py invocation used --project lean --file SublinearOversight/UnsupportedReview.lean and one --decl per name in the report. The receipt normalizes the local checkout path to lean.

## Analytical attainability

With probability 1−c/20 issue an alarm independently of the data. Otherwise sample a uniform r-subset without replacement and reject exactly when a reviewed file has an omission. Each placement is missed with probability (c/20) choose(H−B,r) / choose(H,r) = (c/20) L/M. Thus c L ≤ M suffices. This gives a tight mathematical bound over finite randomization with a suitable number of seeds. The blind alarm explains why the 5% variant can inspect fewer files. The zero-alarm variant is the appropriate comparator for a sound witness rule.

## Numerically checked

| Check | Passed / requested | Interpretation |
|---|---:|---|
| [First feasible budgets](results/budgets.csv) | 10,100/10,100 | H from 1 to 100, every B, both alarm policies |
| [Incidence matrices](results/incidence.csv) | 240/240 | H from 1 to 8, every B and every r including 0 and H |
| Disjointness pairs in those matrices | 86,870/86,870 | Explicit subset intersections checked along both axes |

The [local CPU script](scripts/verify_review.py) compares integer binomial counts with an independent rational product of successive miss probabilities. It verifies that one fewer review fails. Recompute with python3 experiments/23_unsupported_file_review_budget_start_30Dec2026/scripts/verify_review.py. The [full grid](results/summary.json) and [numerical harness](results/numeric_check.json) record zero invalid, skipped or failed cases and zero worst absolute discrepancy. The harness iterates the whole fixed grid and never draws from its random generator. No sampling uncertainty, p-values, model inference or API spend.

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] The cost depends on how many defects could be hidden together and what direct reviewers can observe.
