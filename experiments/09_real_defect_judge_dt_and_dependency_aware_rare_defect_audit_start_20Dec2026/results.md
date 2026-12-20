# Does a 36-draw audit transfer to real judge decisions? • Experiment 09 • 12-20-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/09_real_defect_judge_dt_and_dependency_aware_rare_defect_audit_start_20Dec2026/results.md>

**The 36-draw rule passed on pooled Argon data in sample. It failed at least one of five folds for every judge.** In one fold every judge missed all four low-rated files. No amount of revisiting those files can turn their frozen scores into true flags. For one missing name, grouping reduced random-search reads from 53,380 to 29,672. A deterministic grouped pass cost only 9,912 reads and guaranteed detection under the same perfect pointer check.

As of 12-20-2026. [Frozen protocol, pushed before measurement](https://github.com/brando90/sublinear-scalable-oversight/commit/13dd99dcc57d1b64ce2848aa10d0bf3b8f6b3f7d) · [Reproduce](README.md) · [Status](STATUS.md)

| Registered question | Verdict | Decisive evidence |
|---|---|---|
| Analytical • Flat budget with perfect recognition at fixed prevalence | **SUPPORTED** | 9 draws throughout the repeated 41/137 low-file mix. Slope 0 [0, 0] by construction. |
| Does the 36-draw rule transfer at 30% low files? | **NOT_SUPPORTED** | Gemini 4 Argon passed 3/5 folds, Claude Opus 5.5 passed 2/5 and GPT-6 Astra passed 1/5. All five were required. |
| Can we establish real judge scaling on independent fleets? | **NOT_ESTABLISHED** | One panel of 137 eligible files from 46 tasks. Only 53 eligible files match the graph. |
| Analytical • Linear uniform search for one target | **SUPPORTED** | Uniform search grew from 409 to 13,132 draws over 137 to 4,384 slots. Slope 1.00080 [1.00072, 1.00096]. |
| Analytical • Sublinear queries and reads for the tested weighting and partition rules | **NOT_SUPPORTED** | Even the grouped index had read slope 1.00018 [1.00009, 1.00020]. |

![Four-file detection under ordered and shuffled placement, held-out judge rejection and single-export read costs](figures/audit.png)

**How to read the results.** The slope verdicts check formulas on replicated inputs. They supply no independent evidence for the same scaling on a growing population. Only the file measurements and score comparisons test natural variation. All panels use the local Python CPU replay with seed 20261220 and $0.00 paid spend. No live judge calls. A and C use perfect recognition of the specified label. B uses stored verdicts. Detection is the probability of rejecting a defective fleet, higher better. False alarm is rejection on a clean fleet, lower better. Both range from 0 to 1. Counts, conditional probabilities and expected costs are finite-list calculations with no trial noise. Brackets are pointwise 95% percentile intervals over 2,000 task bootstraps, keeping siblings together. They describe sensitivity to the empirical task mix. They omit uncertainty about the rubric, judge training and future tasks. No p-values.

## A • Empirical coverage labels and placement

[TTJ28](../02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results.md) denotes the Trustworthy Theorem Judges Experiment 28 files reused by Experiment 02. We define low as mean human coverage ≤2.5 out of 5 and high as ≥4.5. Middle files enter the full density denominator only. The [census](results/density.json) is descriptive and has no fitted parameters. Higher density means more low-rated files.

| Frozen panel | Ratings / tasks | Low / all [interval] | Low / low or high [interval] |
|---|---|---|---|
| TTJ28 | 445 / 50 | 41/175 = 23.4% [14.0, 34.1] | 41/137 = 29.9% [18.2, 43.6] |
| VeriBench participants | 342 / 25 | 20/75 = 26.7% [13.3, 41.4] | 20/29 = 69.0% [40.6, 95.5] |

All 75 participant file IDs recur in TTJ28. These panels use different rating pools and are dependent. Of 375 participant rows, 30 have no score and 3 lack a matching generated filename. We parsed 2 space-separated scores. In 60 rows the gold file number differs from the candidate prefix. We retained exact candidate IDs without guessing gold matches. All 368 generated files matched the calibration copies byte for byte. The [input receipt](results/inputs.json) records those checks.

**Low files were concentrated by source.** Among the 137 TTJ28 extremes, 38/53 old files and 3/84 new files were low. Both files were low in 32/160 same-task pairs and 706/4,864 same-source pairs. Compared with uniform permutation of the same labels, these shares were higher by 11.2 and 5.7 percentage points. Among the 29 participant extremes the corresponding task and family counts were 13/20 and 61/97, excesses of 18.2 and 16.1 points. The family grouping includes an unresolved category. The participant panel has 10/10 low among eligible easy-set files and 0/9 among eligible security-set files. These are exact contrasts for these lists.

One file label cannot locate defective clauses. A supplementary within-file check counts individual votes ≤2. Both votes were low in 71/367 TTJ28 and 141/621 participant same-file pairs, 13.6 and 8.1 points above their respective vote permutations. These measure rating concentration. Repeated ratings do not increase the file count.

**Uniform draws ignore placement.** With replacement and perfect recognition, a draw hits with probability D/N for D low files among N. A four-entry cyclic window depends on order. Sorting by source or family, task and file, one window found a low file at 55/137 starts (40.1%) versus 76.3% expected under uniform shuffling, and 23/29 (79.3%) versus 99.5% for participants. This is a specified ordering experiment. It does not measure a production access order.

**Post-review control for source mix.** [Shuffling only within each source or family](results/controls.json) gives expected window detection of 48.35% for TTJ28 and 79.31% for participants. The latter equals the observed rate. For same-task pairs the expected double-low counts become 24.07/160 and 13/20, leaving excesses of 4.95 and 0 percentage points. Excluding the unresolved participant category gives 10/17 versus an expected 10/17. These exact permutation expectations condition on group totals and ordering. They give no population uncertainty. Much of the original difference comes from placing unlike sources in separate blocks.

### Analytical replay on real lists and exact copies

We took the first integer q giving at least 95% detection with zero false alarms, using miss probability (1−p) raised to q for per-start hit chance p. A four-way start costs four checks. The single-target control keeps just one of the observed low slots defective and treats the rest as clean. Each target has the same hit chance as a uniformly planted target under these two rules. The true data contain many low files.

| Base list and rule | Dense q at all sizes | Single q, base → 32 copies | Single slope [95%] |
|---|---:|---:|---|
| TTJ28, 137 slots, 46 tasks, uniform | 9 | 409 → 13,132 | 1.00080 [1.00072, 1.00096] |
| Same, four-way | 6 | 102 → 3,282 | 1.00191 [1.00181, 1.00345] |
| Participants, 29 slots, 14 tasks, uniform | 3 | 86 → 2,779 | 1.00246 [1.00207, 1.00320] |
| Same, four-way | 2 | 21 → 694 | 1.01086 [1.00921, 1.02011] |

[All budgets and fits](results/scaling.json) use 1, 2, 4, 8, 16 and 32 copies, independent starts and no early stopping. Each bootstrap draw resamples one base panel then repeats it across sizes. A window crossing a copy boundary sees the same labels as a wrap within the list, since copies are identical. All 2,000 draws contributed to each slope. Lower costs and slopes are better. The slope is the least-squares coefficient of log cost on log slots. Every dense slope here is 0 [0, 0] because replication fixes prevalence and window coverage. The protocol requires the upper endpoint below 0.5 for sublinear growth and the whole interval inside [0.90, 1.10] for linear growth. For a single target, q is the ceiling of log(0.05) divided by log(1−1/N) under uniform sampling. The near-unit slope is also a consequence of the design. The narrow interval mainly reflects rounding and base size. Even on the original list a deterministic pass needs at most 137 checks for certain detection, below 409 random draws. These conclusions apply to perfect recognition only.

## B • Empirical differential test of fixed verdicts

Each judge scored the same 175 file IDs once in its frozen primary verdict stream. A score ≤3 flags a file. Sensitivity is the fraction flagged among low files, higher better. The false-positive rate is the fraction flagged among high files, lower better. Both range from 0 to 1. Estimates below pool the 137 extremes, with 2,000 valid task draws. [Rates, confusion tables, folds and diagnostics](results/judges.json).

| Judge | Sensitivity [95%] | False-positive rate [95%] | Held-out 30% gate |
|---|---|---|---|
| Gemini 4 Argon | 27/41 = 65.9% [41.3, 85.3] | 1/96 = 1.0% [0, 3.4] | **NOT_SUPPORTED** |
| Claude Opus 5.5 | 25/41 = 61.0% [38.1, 79.6] | 1/96 = 1.0% [0, 3.4] | **NOT_SUPPORTED** |
| GPT-6 Astra | 26/41 = 63.4% [41.2, 82.7] | 4/96 = 4.2% [0, 10.2] | **NOT_SUPPORTED** |

**Errors by location.** Argon missed 14/38 old low files and 0/3 new low files. The old minus new miss rate was +36.8 percentage points [16.1, 63.8] over 1,908 valid draws. Only three new positives make this comparison fragile. All 92 excluded draws had no new low file. In every retained draw the new miss rate stays zero. The interval cannot resolve that uncertainty or separate source, raters and generation conditions. Among the 53 graph-matched extremes, Argon missed 10/29 low files with a statement reaching at least three local definitions and 4/9 others. Larger minus smaller was −10.0 points [−58.3, 40.0], 1,998 valid draws. The corresponding false alarms were 0/9 and 1/6, difference −16.7 points [−50.0, 0.0], 1,901 valid draws. Neither contrast establishes a causal effect. The other judges' structural miss intervals also span zero. The bootstrap cannot invent errors in an observed zero cell.

**What was held out?** We reused the five task-disjoint folds. The test tasks were excluded from each cutoff fit. The budget of 36 was previously chosen using pooled Argon rates on these very files in Experiment 07. The 30% mixture and score threshold were also fixed in advance from earlier studies. This is a retrospective stress test of one shared rule. It cannot estimate performance on wholly unseen tasks or show that any judge fails at every budget. The 36 draws exceed each fold's 23–33 distinct eligible files, so this replay demonstrates no savings on those folds.

**Cutoff fit.** The other four supply clean and low flag rates a and s. Reject when the fraction flagged exceeds a + 0.15(s−a). Each entry below is the exact binomial rejection percentage at 36 independent file draws with replacement, in order **observed mix / 30% low mix / clean**. Repeated visits return the same flag. The gate uses the last two entries, at least 95% and at most 5%. No threshold adjustment follows testing.

| Fold | Tasks, low / eligible | Argon | Opus | Astra |
|---|---|---|---|---|
| 0 | 9, 11/27 | 99.79 / 96.95 / 0 | 99.79 / 96.95 / 0 | 97.40 / 84.36 / 0 |
| 1 | 10, 4/33 | 2.30 / 1.08 / 3.46 | 2.30 / 1.08 / 3.46 | 22.59 / 11.60 / 31.42 |
| 2 | 9, 7/29 | 95.72 / 99.13 / 0 | 95.72 / 99.13 / 0 | 89.24 / 97.23 / 0 |
| 3 | 10, 9/23 | 99.24 / 94.78 / 0 | 99.24 / 94.78 / 0 | 99.87 / 98.77 / 11.10 |
| 4 | 8, 10/25 | 99.61 / 96.10 / 0 | 94.78 / 80.94 / 0 | 95.46 / 80.14 / 0 |

In fold 1 every rejection came from flags on high files. Argon and Opus flagged 1/29 and Astra 3/29 high files. Adding low files **reduced** rejection. This violates the positive signal assumption behind Experiment 07's midpoint calculation in that fold.

**Post-review control for budget reuse.** For each judge and fold separately, [choose the first budget from 1 through 512](scripts/controls.py) meeting 95%/5% by the other four folds’ rates under the same 30% mixture. [Apply it unchanged to the omitted fold](results/controls.json). Argon used 37, 27, 38, 36 and 36 draws in fold order and passed 3/5. Opus used 41, 29, 50, 40 and 36 and passed 3/5. Astra used 50, 33, 59, 49 and 49 and passed 1/5. The same 137 eligible files and exact conditional calculation apply. This removes pooled budget fitting for this diagnostic only. All three still failed fold 1.

**Pooled replay, in sample.** At the original Argon cutoff of four flags in 36 draws, rejection was 95.40% at observed density, 95.46% at 30% and 0.053% on clean draws. The 30% result reproduces Experiment 07 by arithmetic because that study used these same pooled rates. For one low file among 96 high files, at 97 draws and the rare midpoint cutoff of two flags, mean rejection over all 41 low targets was 48.33% versus 26.81% under clean draws. The chance of actually encountering and flagging the low target was 41.75%. This is a different event from rejecting the fleet.

**Real judge scaling NOT_ESTABLISHED.** Only the old 75 IDs match generated files, leaving 100 without graph alignment. Matching names does not verify identical historical prompts. Experiment 02's CINT10 mutation probes and VB200 solver outcomes cannot supply more joint human-file verdicts. No verdicts are attached to individual theorem declarations.

## C • Empirical graph and analytical single-target costs

**Sublinear search NOT_SUPPORTED for the two tested designs.** A file's weight is one plus the maximum number of statements reaching a shared local definition. We compared sampling proportional to this weight with uniform file sampling. A file costs one lookup plus each statement and its own reachable definitions. We average the miss probability across the observed low target positions before inverting it. Each attempt reads the full sampled unit. Read costs are expected counts, not time.

| One target in the base panel | Uniform draws / reads | Weighted draws / reads | Weighted draws if uniformly placed | Weighted slope [95%] |
|---|---:|---:|---:|---|
| TTJ28 matched, 38 low locations, 53 files, 21 tasks | 158 / 1,305.74 | 187 / 2,025.14 | 183 | 1.00170 [1.00075, 1.00195] |
| Participants, 20 low locations, 29 files, 14 tasks | 86 / 818.48 | 103 / 1,360.68 | 102 | 1.00304 [1.00125, 1.00376] |

**Post-review full-pass comparison.** Enumerating the 53 matched files costs 438 reads. Enumerating the 29 participant files costs 276 reads. Both find any low file with certainty given perfect recognition. Repeated random sampling wastes reads here. These counts exclude the cost of building the graph.

**Literal name coverage failed as a discriminator.** We matched 356/368 generated files by unique task stem to the Experiment 03 gold tree. Twelve were unmatched. [File counts](results/name_counts.csv) show that all 2,582 gold name occurrences across 119 tasks lacked an exact candidate name match. Every one of 22,740 within-file pairs was a double gap, zero excess over shuffling. Dense detection takes one check by construction. The sum of positive file-level count deficits was 2,108. A renamed theorem or a single combined contract can trigger a gap. For example, the binary search reference includes main_correctness_thm while the first candidate uses binarySearch_correct. This label tests a literal export contract imposed here. **Semantic omission density is NOT_ESTABLISHED** by these counts.

**Indexed counterfactual, analytical only.** Hypothesize an otherwise complete index with just one missing name. No such near-complete candidate was observed. This uses the gold graph replicated per candidate because a missing export need not exist in the candidate graph. Assign each requirement to its most shared reachable definition in that candidate's gold index, breaking ties by name, with isolated statements in their own groups. This gives 617 groups for 2,582 slots, largest group 76. Query a group uniformly and check every pointer in it. Each group costs a lookup plus a pointer and statement per slot and distinct local definitions once within the group. A full pass costs 9,912 reads. Ungrouped draws pay for each pointer, statement and local cone without caching. All locations are equivalent for each rule below.

| 95% detection, base → 32 copies | Starts | Expected reads | Slope of either cost [95%] |
|---|---:|---:|---|
| One requirement | 7,734 → 247,518 | 53,380 → 1,708,373 | 1.00003 [1.00002, 1.00005] |
| Four cyclic pointers | 1,933 → 61,879 | 53,366 → 1,708,359 | 1.00012 [1.00008, 1.00020] |
| Dependency group | 1,847 → 59,147 | 29,672 → 950,186 | 1.00018 [1.00009, 1.00020] |

For both tables the six copy counts and task bootstrap are as in A. Mean reads per start are constant across copies within a method, so the query and read exponents coincide. The grouping comparison includes sharing definition reads inside a query. With no random revisits a full pass costs 17,821 reads ungrouped or 9,912 grouped and detects the target with certainty. As in A, the scaling intervals reflect replication, size, weights and rounding. These tests do not cover other indexes with trusted summaries. The graphs have only file-local lexical edges. We assumed a trusted prebuilt index, excluded construction and authentication, and never charged a growing global hub. These data cannot confirm Experiment 07's imposed crossover at 100,000 statements.

## Lean-checked conditional result

[RealDefectAudit.lean](../../lean/SublinearOversight/RealDefectAudit.lean) passed the [explicit build](logs/builds.txt) and [axiom check](results/lean_check.json) on Lean 4.36.0. All 11 declarations (two definitions, six general theorems and three witnesses) use only propext, Classical.choice and Quot.sound where needed. No placeholders.

When a group flags exactly when it contains a bad slot, covering all bad slots guarantees detection if any exist. A single lost slot exposes exactly one group. For G groups, N slots and full-pass cost R ≥ 2N, independent uniform group draws with replacement miss with probability ((G−1)/G) raised to q. If that is ≤1/20 then 20q ≥ 19G and 20qR ≥ 38NG. Thus even the expected read count qR/G is at least 1.9N under this charging rule. For an explicit list of groups, the Boolean scan theorem relates detection to membership in the flattened index. The cost induction derives R ≥ 2N + G from the member lists, lookup charges and nonnegative shared reads. The list budget theorem checks the stronger denominator-cleared bound 20qR ≥ 19G(2N + G). The interpretation as an expectation assumes independent uniform group draws and full reads on every draw. Lean checks these implications. It does not verify the parser, human labels, group oracle or judge assumptions.

**Verification.** [One Claude light review](logs/light_qa_claude.txt) prompted the labeled controls, narrower claims, list-level proof and raw-input tests. [All 85 tests](logs/pytest_final.txt) passed across Experiments 01–09. The exact boundary fix and rechecks are recorded in [Status](STATUS.md).

**TLDR-end:** [sublinear-scalable-oversight: Experiment 09] Frequent low ratings were cheap to find with perfect recognition. The 36-draw judge rule failed on held-out tasks. Grouping cut reads for one missing name and left the growth linear.
