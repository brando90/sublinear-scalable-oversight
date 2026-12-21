# Training-only calibration missed the reversed fold · Experiment 10 · 12-20-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/10_judge_aware_calibrated_audit_after_heldout_transfer_failure_start_20Dec2026/results.md>

**No calibrated policy met the accuracy and cost targets on even one test fold.** The selective audit decided on two of five folds, including the only one where low-rated files were flagged less often than high-rated files. At 30% low files, balanced error averaged **49.1%** on those two decisions (supplementary 95% interval **28.0%–53.4%**). On the three deferred folds, the unguarded choices met the accuracy thresholds on these records but cost more than reading every high-rated file.

As of 12-20-2026 · [Protocol pushed before measurement](https://github.com/brando90/sublinear-scalable-oversight/commit/c95d08368040a4c769f1e0d6137783373bb1de4e) · [Run instructions](README.md) · [Status](STATUS.md)

| Claim | Verdict | Evidence |
|---|---|---|
| Empirical · Recover detection with fewer reads than a full pass | **NOT_SUPPORTED** | None of the six calibrated policies passed. Even ignoring cost, the best count was 3/5 folds meeting accuracy targets at both mixtures. |
| Empirical · Abstain when the selected signal is nonpositive | **NOT_SUPPORTED** | Deferred 0/1 reversed and 3/4 positive folds. Decided on 2/5. |
| Empirical · Stable sensitivity across semantic defect classes | **NOT_ESTABLISHED** | File ratings do not locate errors or identify semantic classes. No test fold had two proxy strata with ten lows each. |
| Transfer beyond these tasks or to larger fleets | **NOT_ESTABLISHED** | One reused panel of 137 eligible files from 46 tasks. The participant labels overlap this panel. |

**Scope of the test.** This retrospective design responded to Experiment 09's known fold 1 failure. Each new fit excluded its test tasks. We selected the smallest budget clearing the training point thresholds, with no allowance for rate estimation error in that search. The separate abstention rule required a task-bootstrap lower gap endpoint above 0.20, adequate bootstrap support and positive gaps in every training group. It never saw the test fold during fitting. Neither design choice nor the underlying data are prospective. The headline interval was added after measurement to describe test-task variation, conditional on the two choices.

## What happened on the two decisions?

**Fold 1 looked safe from training alone.** The selected Gemini 4 Argon rule flagged 27/37 low and 0/67 high training files. Its gap was positive in all four training groups, ranging from 0.667 to 0.857. It needed one flag in 13 draws. On test, Argon flagged **0/4 low and 1/29 high**. Adding lows diluted the only source of flags. Rejection fell from **36.63% [0, 79.69]** on high-only draws to **27.21% [0, 65.10]** at 30% low and **32.97% [0, 72.19]** at the observed 4/33. The rule had no training warning for that fold. This does not rule out other predictors of shift.

**Fold 0 kept a positive gap and still failed.** Claude Opus 5.5 flagged 3/80 high files in training and 4/16 on test. With a score threshold of 4 and rejection at three flags in 18 draws, the false-alarm probability rose to **86.47% [0, 100]** on test. Detection at 30% was **99.49% [65.38, 100]**. A lower bound on the training gap alone cannot control the test false-alarm rate.

When training for folds 2–4, the selected Argon rule encountered fold 1's reversal **inside training** and abstained each time. Those choices required 23, 22 and 22 reads against clean-list costs of 22, 14 and 15. All three exceeded the clean-list budget. [Frozen choices and reasons](results/plans.json) · [Targeting counts](results/targeting.json)

![Training and test signal gaps with task intervals and both read budgets on all five folds](figures/transfer.png)

**Data and uncertainty for the figure and tables.** Trustworthy Theorem Judges Experiment 28 (TTJ28) supplies 445 ratings on 175 files. We use a low mean (≤2.5 on 0–5) as a proxy for deficient specification coverage and a high mean (≥4.5) for adequate coverage. There were 41 lows and 96 highs. We omitted 38 middle files. These are file labels for theorem statements and requirements. They cannot establish individual omissions. Each test fold excludes all its tasks from calibration. Prior work on these records was known. Only the new fits are training-only. The 36-draw historical design used pooled Argon data.

The [frozen inputs](results/inputs.json) feed a local Python CPU replay. One stored score per judge and file, no live inference, $0.00 paid spend. We compute conditional probabilities by binomial tails for independent uniform draws with replacement within each class. Revisits return the same verdict. No simulation error bars. Brackets give pointwise 95% percentile intervals from 2,000 task-block resamples within split, seed 20261220, preserving siblings and judges. The figure shows the selected judge even on deferred folds. The test intervals condition on the chosen settings. Sparse cells drop undefined replicates. For fold 1 only 1,774/2,000 support both classes, versus 2,000 for alarms. Zero counts can stay zero. The intervals cannot capture unseen failures, selection uncertainty or future task shift. No p-values. Fold totals, census decisions and read counts describe these lists exactly. Overlapping training sets make the five decisions dependent.

## How the rules compare

**Empirical rates under the analytical draw model.** Detection D is rejection of mixed draws, higher is better. Alarm F is rejection on high-only draws, lower is better. Wrong-decision probability W gives equal weight to a miss and an alarm, (1−D+F)/2, lower is better. All three range from 0 to 1. The registered 5% W gate follows from the two component gates. It adds no independent evidence. Reported percentages average decided folds equally. Each D and W pair lists **30% / observed** low fraction. Accuracy passes require D ≥95%, F ≤5% and W ≤5% at both mixtures. The last column counts file accesses, **mixed / high-only**. Each human fallback read and each judge read has unit weight. The five-fold single-pass costs are **137 / 96**. Lower is cheaper.

| Policy | Accuracy passes / decisions | D (%) | F (%) | W (%) | Draws | Reads |
|---|---:|---:|---:|---:|---:|---:|
| Historical Argon | 3/5 | 77.61 / 79.33 | 0.69 | 11.54 / 10.68 | 180 | 180 / 180 |
| Historical Opus | 2/5 | 74.58 / 78.36 | 0.69 | 13.06 / 11.16 | 180 | 180 / 180 |
| Historical GPT-6 Astra | 0/5 | 74.42 / 80.91 | 8.51 | 17.04 / 13.80 | 180 | 180 / 180 |
| Calibrated Argon | 3/5 | 83.37 / 85.54 | 17.97 | 17.30 / 16.22 | 100 | 100 / 100 |
| Calibrated Opus | 2/5 | 82.18 / 85.43 | 25.06 | 21.44 / 19.81 | 103 | 103 / 103 |
| Calibrated Astra | 0/5 | 85.11 / 90.91 | 35.61 | 25.25 / 22.35 | 126 | 126 / 126 |
| Calibrated majority | 2/5 | 84.14 / 85.83 | 24.89 | 20.37 / 19.53 | 102 | 306 / 306 |
| Training winner | 3/5 | 83.42 / 85.53 | 24.62 | 20.60 / 19.55 | 98 | 98 / 98 |
| Selective winner | 0/2 | 63.35 / 66.43 | 61.55 | 49.10 / 47.56 | 31 | 108 / 82 |

[All fold probabilities and intervals](results/cells.csv) · [Averages, abstentions and costs](results/summary.csv) · [Supplementary intervals for averages](results/macro_intervals.csv). For the latter we resampled tasks independently within each fixed test fold and averaged only replicates defined on every decided fold. The generated accuracy counts are in `accuracy_both_pass`, while `passed` requires cost as well. The selective W intervals use 1,759/2,000 at each mixture. The observed-mix W was 47.56% [25.15, 52.44]. These extra summaries do not enter selection or gates.

**Historical comparison.** At 30% alone, Argon, Opus and Astra passed accuracy on 3/5, 2/5 and 1/5 folds as in [Experiment 09](../09_real_defect_judge_dt_and_dependency_aware_rare_defect_audit_start_20Dec2026/results/judges.json). The fixed budget came from pooled Argon rates. For each judge the cutoff used its own four training folds, halfway between the high-only and 30% mixture flag rates. All 15 cutoffs and their probabilities reproduce 09 within 1e−12. Astra's sole 30% pass, fold 2, had 97.23% detection at 30% but 89.24% at the observed 7/29, giving zero passes across both mixtures.

**Abstentions are separate outcomes.** The selective policy abstained 3/5 times (60%). Its wrong-decision mass per opportunity was 19.64% / 19.02%, equal to 2/5 times conditional W. These exclude any subsequent human errors. No accuracy was assigned to fallback. The rule spent 31 judge reads plus 77 mixed-list or 51 high-only human reads. Under the equal-weight convention it used fewer accesses in aggregate but spent 18 reads against 16 high-only files on fold 0. In units of a judge read, valuing a human read at h would give 31+77h and 31+51h. The two totals are below an all-judge census only if h < 106/77 and h < 65/51 respectively. Human time and monetary savings are unmeasured. The unguarded winner spent less than the mixed census in 5/5 folds and less than the clean census only in fold 1. No policy met both accuracy and cost on even one decided fold. Using only mixed-list cost would still leave every policy short of the every-decision accuracy target.

### Selected settings and signal by fold

For each **training winner before abstention**, t is the largest score flagged, k is the minimum count to reject, and q is the number of draws. The signal gap is sensitivity s (low-file flag fraction) minus false-positive rate a (high-file flag fraction), range −1 to 1, larger better. Intervals use the task procedure above. Counts are tasks and low/high files. Test values on deferred folds describe the unguarded control only.

| Fold | Train tasks, low/high | Test tasks, low/high | Judge, t, k/q | Train gap [95%] | Test gap [95%] | Valid test draws | Action |
|---|---|---|---|---|---|---:|---|
| 0 | 37, 30/80 | 9, 11/16 | Opus, 4, 3/18 | .929 [.838, .989] | .568 [−.097, .962] | 1,984 | Decide |
| 1 | 36, 37/67 | 10, 4/29 | Argon, 3, 1/13 | .730 [.516, .917] | −.034 [−.111, 0] | 1,774 | Decide |
| 2 | 37, 34/74 | 9, 7/22 | Argon, 3, 2/23 | .604 [.366, .839] | .857 [0, 1] | 1,951 | Defer |
| 3 | 36, 32/82 | 10, 9/14 | Argon, 3, 2/22 | .644 [.375, .880] | .667 [.300, 1] | 1,998 | Defer |
| 4 | 38, 31/81 | 8, 10/15 | Argon, 3, 2/22 | .633 [.369, .855] | .700 [.250, 1] | 1,999 | Defer |

**Why the three accuracy passes need caution.** The unguarded winner flagged 0/22, 0/14 and 0/15 highs in folds 2–4. Resampling these tasks gives alarm intervals [0, 0] by construction. The low counts were 7, 9 and 10. For example, fold 2 detection at 30% was 99.04% [0, 99.70]. All pass counts refer to conditional point values on these lists. No gate certifies an unknown population rate.

### What does the same budget buy in a full pass?

**Analytical comparison on the same files.** For each rule, keep the trained rate boundary and evaluate it at census cost. A single judge reads each file once versus drawing with replacement at that same budget. Majority pays three reads per file. In each cell below, percentages are **census / replacement** rejection for the training winner. High-only is an alarm. Observed and modeled 30% are detections. The latter uses a separate finite-list model because no literal 30% list was supplied. We draw N slots independently from the 30% mixture, freeze them, then average over the binomial number of flagged slots. This differs from directly drawing from the mixture in the primary analysis.

| Fold | Observed at N reads | High-only at H reads | Modeled 30% at N reads |
|---|---:|---:|---:|
| 0 | 100 / 99.99 | 100 / 93.65 | 99.95 / 99.03 |
| 1 | 100 / 63.78 | 100 / 63.86 | 55.35 / 40.15 |
| 2 | 100 / 98.97 | 0 / 0 | 99.80 / 97.99 |
| 3 | 100 / 99.13 | 0 / 0 | 96.02 / 88.18 |
| 4 | 100 / 99.71 | 0 / 0 | 97.89 / 91.90 |

N is low plus high, H is high in the preceding table. The [equal-cost comparisons for every rule](results/equal_cost.csv) also cap majority at the single-pass budget. On fold 1, eleven triplets cost 33 reads and rejected the observed list with probability 28.72%, versus 100% for one Argon census. Argon's census also rejected the high-only list. A complete pass by a fallible judge cannot fix a bad decision boundary. Perfect access to the human labels would distinguish the actual mixed and high-only lists with one pass by definition. This reference cost assumes perfect label access. We did not measure human performance.

**Cost scope.** Each read includes a whole file with its context. No sharing or early stopping. The three-judge census costs 411 mixed or 288 clean reads across folds. Training uses existing verdicts. If collected from scratch, fitting all three on one split would require three scores per training file (312–342 scores) plus human labels. All five fits share just 411 distinct extreme-file scores. The table measures marginal audits after calibration, with no model of time, prompt length or relative cost of human labor.

## Differential tests against the assumptions

[Per-fold screens](results/assumptions.csv) use both fixed and training-chosen thresholds. [Residual correlations](results/residuals.csv) and [agreement diagnostics](results/agreement.csv) describe these fixed files.

* **A4, sensitivity by class · NOT_ESTABLISHED.** In fold 1 all four lows came from the old source and had means above 1. Each calibrated judge and the majority missed all four. Fold 3 Argon caught 6/6 lows with mean ≤1 and 0/3 other lows. The source and severity groups are proxies. With at most 11 lows per fold, two strata of ten were impossible. This is a limitation of the planned screen. The counts describe observed errors only.
* **A5, zero high-file flags · NOT_SUPPORTED.** At fitted thresholds Argon and Opus each exceeded 1% in folds 0 and 1. Astra exceeded it in folds 1–4 and majority in 0, 1 and 4. Other recorded cells had no high-file flags. At the historical threshold, all judges breached 1% in fold 1 and Astra also did so in fold 3. An observed zero cannot establish a future rate of zero.
* **Stable positive gap · NOT_SUPPORTED.** All three calibrated singles and majority reversed only in fold 1. Its test gap was −.034 [−.111, 0] for Argon, Opus and majority, and −.103 [−.267, 0] for Astra. The selected test gap fell below its training interval in folds 0 and 1. Fold 2 exceeded the upper endpoint, a favorable deviation. This comparison is descriptive. It supplies neither a prediction interval nor a formal shift test.
* **A6, independent errors · NOT_SUPPORTED by the registered screen.** All 15 judge-pair by fold Pearson correlations of score minus human mean exceeded 0.10 (range .492–.979). A shared reference can itself induce dependence. At the fitted fold 1 threshold, the observed majority flagged 1/29 highs (3.45%) versus 0.81% under conditionally independent flags with those marginals. In folds 2 and 3, observed majority sensitivity was 6/7 (85.71%) and 6/9 (66.67%), below the independent predictions of 94.46% and 79.01%. The replay uses observed same-file triplets throughout.

**Participant sensitivity analysis.** VeriBench participants supplied 342 matched ratings on 75 overlapping files, with 20 low and 9 high across 14 eligible tasks. The [input record](results/inputs.json) retains missing and unmatched counts. The training choices were unchanged. Folds 0, 2 and 4 lack highs, so their joint metrics are **NOT_ESTABLISHED**. Fold 1 had one low and seven highs over four tasks. Argon flagged none, gap 0 [0, 0] on 1,404 valid resamples. The selective audit decided there with zero detection, zero alarms and 50% balanced error at either mixture. It deferred fold 3 (six low, two high, four tasks). Even with identical item IDs, different ratings can change the measured gap. These labels provide no independent replication.

## What Lean establishes

**Lean-checked.** [JudgeAwareAudit.lean](../../lean/SublinearOversight/JudgeAwareAudit.lean) proves monotonicity for integer binomial sums by induction. For fixed-budget independent replacement draws with rational rates and **any upper count threshold**, if s ≤ a then mixed rejection cannot exceed clean rejection. Simultaneous 95% detection and 5% alarms are impossible under these hypotheses. This does not cover reversed decision directions, new scores or other features. Applying it to fold 1 uses the empirical 0/4 and 1/29 rates as fixed probabilities. Under these rates the balanced error is at least one half for any such threshold.

For a finite equally weighted set of outcomes with at least one decision, suppose the positive-gap certificate is false on at most a fraction δ of decisions. Suppose at most a fraction ε of decisions with a true certificate are wrong. Then correctness **among decisions** is at least max(0, 1−δ−ε). The theorem neither supplies those error bounds nor verifies the bootstrap. This is a conditional counting bound. Its five-decision witness illustrates satisfiable hypotheses. In the actual replay one of two decisions had a nonpositive gap, and the sole positive-gap decision had 43.49% balanced error at 30%. A small δ and ε cannot be justified by those point estimates.

[Explicit build](logs/builds.txt) · [Axiom receipt](results/lean_check.json) · [Exact numerical checks](logs/numeric.txt). Lean 4.36.0 checked eight declarations including witnesses, with only propext, Classical.choice and Quot.sound as needed. The exact integer check executed 1,000/1,000 seeded cases with zero failures, invalid or skipped cases and zero worst excess.

**Anarres implication · analytical.** A cheap check for choosing a training allocation would need separate evidence that its signal and false-alarm rate transfer to new environments or blends. Counting full evaluations after abstention matters there too. This experiment supplies no new Anarres measurements or allocation certificate.

[One Claude review](logs/light_qa_claude.txt) · [Final tests](logs/pytest_final.txt) · [Review resolutions](STATUS.md)

**TLDR-end:** [sublinear-scalable-oversight: Experiment 10] The selective rule missed the reversal. All three deferred choices exceeded the clean census budget. No calibrated choice passed both accuracy and cost.
