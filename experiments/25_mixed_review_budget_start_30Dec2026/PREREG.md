# Paying for review when certificates are missing · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/25_mixed_review_budget_start_30Dec2026/PREREG.md>

**TLDR:** Find the cheapest worst-case audit of a mixed collection when each unsupported file costs more to check. A placement can use both groups. Compare fixed quotas with lotteries over affordable quotas under the same hard cost ceiling.

## Question and motivation

As of 12-30-2026, this is a new conditional design calculation after Study 23 and during Study 24. We know that 8 of the 50 selected tasks lack a supplied proof block and that some point checks succeed and at least one failed. The final certificate count is unknown. The purpose is to translate incomplete certificate coverage into sampling requirements. This exercise assumes the reviewer knows the partition for free and that each direct check in the relevant group is perfect. The compiler experiment does not establish those assumptions.

## Fixed model

Use N = 50 positions and two scenarios for the number H requiring direct review. Use 8 for the supplied-proof inventory and, once all 50 results exist, use 50 minus Study 24's primary certificate count as a second illustration. Deduplicate identical scenarios. A missing certificate denotes a hypothetical need for review here. It is not a ground-truth defect label or a demonstrated permanent blind spot. If Study 24 is incomplete, record the second scenario as pending.

For each K = 1 through 50, any K positions may contain omissions. An automatic query costs 1 on the N−H supported files and cannot detect anything on the others. A perfect direct inspection costs c in {1,5,10} on the H others. Costs are hypothetical dimensionless integers. Queries return only the hit bit. Demand zero clean alarms and ≥95% probability of at least one hit for every placement. Budget is the maximum cost on any path. A strategy may stop or adapt, but failed queries agree with a clean transcript. Charge all queries up to the first hit. A larger number of omissions can only help the constructed policy.

At budget B enumerate quotas (s,r) with s supported and r direct checks, s + cr ≤ B. Delete dominated quotas. For each feasible hidden count b in the direct group let the miss probability be the product of two without-replacement misses, choosing s and r independently and uniformly within their groups. Equivalently this is the proportion of placements with split b missed by any given clean path with those counts. Show why randomizing quotas removes any advantage of adapting to misses. For an upper bound exhibit a distribution over quotas with every split's average miss ≤1/20. For a lower bound exhibit a distribution over splits with every affordable quota's average miss strictly greater than 1/20 at B−1.

## Checks and decisions

* H25a. Find the minimum budget for **every** cell. A numerical linear program may propose weights. Require exact nonnegative rational distributions with unit sums, the upper and lower certificates above checked against all undominated quotas and splits and an independent exact product or counting check. Also require unit-price agreement with uniform sampling of N positions and no greater cost than the best fixed quota pair. Formalize the finite weighted incompatibility of the two conditions at a common budget in Lean 4.36.0 with approved axioms only and a nonempty instance. The clean-path reduction and uniform sampling argument are analytical. Require every check, no tolerances. Independently exhaustively count misses on N = 1 through 7 for every H, K, legal b and all quota pairs. Record any incomplete or failed check.
* H25b. Does randomization strictly lower the ceiling anywhere at c = 10? Require at least one strict improvement per distinct scenario. Compare to the minimum cost of one fixed quota pair (still randomized within each group). Report how many of the 50 K values improve per cost and scenario, and the maximum fixed minus mixed saving and its first K. Report K = 1, 5, 10 for c = 10 even if they tie. Show the first feasible K for automatic-only detection with a full supported census. Never substitute the pooled success fraction as a per-defect guarantee.

SUPPORTED on each stated criterion, NOT_SUPPORTED on a contrary result, NOT_ESTABLISHED if missing verification. Exact finite comparisons only. No statistical tests, multiplicity corrections, confidence intervals, random draws, models, prompts, decoding, judges, inference, train or validation splits. The only imported measurement is Study 24's descriptive test count. No new gold or task data. One bounded local CPU calculation, ≤10 minutes for numerical checks, no scheduled jobs or paid spend ($0.00). Freeze this file before computing any cell or checking the new theorem.

## ICML 2027 form

**Yes** for the whole paper. The paper includes simulated data and new model judgments, including two Holm-adjusted paired tests in Study 19. Study 25 is an exact analysis planned after seeing partial Study 24 results. No p-values are computed here. Git registration is partial across studies, including a disclosed revision in Study 18 and retrospective Study 20. No anonymous external registration is claimed.
