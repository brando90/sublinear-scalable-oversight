# Experiment 08 • Anarres mixture forecasts and the cost of certifying a winner • 12-14-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/08_anarres_composition_transfer_diagnosis_and_cheaper_certification_start_14Dec2026/results.md>

**Status:** COMPLETE (started 12-14-2026 14:26:55 PST)
**Last updated:** 12-14-2026 14:49:39 PST

**No predictor fixed composition transfer.** At 24 million training tokens the only trained blend improved by 4.58 percentage points. All five candidate models forecast a decline under both holdouts. **Half-cost certification also failed.** The first passing size fell from 254 to 244 of 256 prompts per environment under arbitrary completions, or 240 with a 5% probability-of-error allowance. At 128 the sample winner matched the full forecast in every test draw, yet every rule eligible for certification abstained.

| Phase | State |
|---|---|
| [Protocol committed before measurement](https://github.com/brando90/sublinear-scalable-oversight/commit/0ecb988ce1baf5ba5a8d2fa93c5cfb145fb595b0), input verification, replay and power | DONE |
| [Numerical tests](logs/pytest.txt), [Lean build](logs/lake.txt) and axiom checks | DONE |
| [Single Gemini review](logs/light_qa_agy.txt) | DONE • 1 model, 1 stage. No concrete issues reported. |

As of 12-14-2026. [Protocol](PROTOCOL.md) · [Code, assumptions and reproduction](README.md) · [Input hashes and versions](results/inputs.json) · [Status](STATUS.md)

## A. Empirical • Composition transfer NOT_SUPPORTED

The [Anarres release](https://github.com/anarres-organization/anarres/tree/67e10457d40edca9efaaf5673f31fb3a83523ce0/experiments/mathematics/environment-utility) has four pure environments at each of four Qwen3 Base scales and **one** mixed environment at 14B. The first H or L denotes high or low reward variation, the second high or low admission to the training loss. UNIFORM contains 64 prompts from each pure environment. We verified all 256 IDs and recovered its pre-training density and coverage. Each outcome averages training seeds 9001 and 9002 under the same NeMo group relative policy optimization contract. Utility is change from the starting policy in single-attempt success on 1,000 OpenR1-Math prompts, in percentage points (pp, −100 to 100, higher better). The three budgets are checkpoints on the same trajectories.

This is a retrospective CPU analysis of public outcomes with no model judge. We held out an entire composition label at all scales (LOCO), then an entire model scale (LOSO) in a separate analysis. Every fold trained on pure cells only. The LOCO blend prediction can use all 14B pure outcomes. LOSO excludes them. LOCO assembles a ranking from different fits, so LOSO better represents an actual single-model allocation. Neither design measures transfer to independent new training runs. There are no other mixed curves for validation.

**Every entry below gives the predicted UNIFORM improvement in pp, LOCO / LOSO.** Smaller absolute error is better. Each budget required the right sign, error ≤1 pp, Spearman rank correlation ≥0.5, regret ≤1 pp and the correct five-way winner at 14B under both designs, plus [cross-scale thresholds](PROTOCOL.md). No method met even the blend error condition at any budget. The closest was the cost and admission model at 8 million, still 1.064 pp low in LOCO and 2.170 low in LOSO.

| Predictor | 8 million | 16 million | 24 million | Budgets passed |
|---|---:|---:|---:|---:|
| Observed blend | +1.36 | +3.66 | +4.58 | — |
| Pooled signal | −0.38 / −1.34 | −0.56 / −0.70 | −1.32 / −2.72 | 0/3 |
| Additive components | +0.18 / −0.95 | +0.56 / +0.14 | −0.31 / −1.96 | 0/3 |
| Density × coverage interaction | +0.14 / −1.29 | +0.42 / −0.58 | −0.41 / −2.41 | 0/3 |
| Difficulty weighted | +0.18 / −0.95 | +0.55 / +0.13 | −0.32 / −1.96 | 0/3 |
| Cost and admission | +0.30 / −0.81 | +0.90 / +1.10 | −0.08 / −1.07 | 0/3 |

**Where allocation failed.** All five LOSO predictors picked LL instead of HL at 8 million, then HL instead of LL at 16 million. At 24 million, four picked HL and the interaction model picked HH instead of UNIFORM. In LOCO the five picked LH at 8 million. At 16 million four picked HH and cost picked HL. At 24 million their choices matched LOSO. Each new model achieved 0/3 top choices in each design at 14B. The earlier frozen pre-14B predictor always selected HL, hitting 1/3. The separate four-scale refit had seen pure 14B outcomes, so only its blend forecast counts as held out.

The table below uses the cost and admission model to illustrate why rank alone can mislead. It had the smallest blend errors here, a descriptive comparison without model selection. Each entry gives Spearman correlation (−1 to 1, higher better), allocation regret in pp (observed best minus selected, 0 to 100, lower better), and top-1 hits (higher better). The last column averages the first two metrics equally across scales and counts hits across those scales.

| Training tokens | LOCO, five 14B choices | LOSO, five 14B choices | LOSO across scales |
|---|---|---|---|
| 8 million | −0.50 / 3.815 / 0 of 1 | 0.80 / 0.325 / 0 of 1 | 0.300 / 0.717 / 1 of 4 |
| 16 million | 0.60 / 0.809 / 0 of 1 | 0.10 / 0.809 / 0 of 1 | 0.325 / 0.482 / 1 of 4 |
| 24 million | 0.30 / 1.034 / 0 of 1 | 0.50 / 1.034 / 0 of 1 | 0.567 / 0.577 / 1 of 3 |

[All predictions](results/predictions.csv) · [Per-scale metrics including Pearson, Kendall, means, bias and absolute error](results/metrics.csv) · [All five methods and gates](results/summary.csv). The first two budgets have 17 candidate curves each, the last 13. Two 1.7B trajectories ended before 24 million, so the protocol excluded that scale there. We interpolated by each seed's generated-token clock at 1.7B and 4B, took released 8B means and used the independent-candidate audit consistently for the five 14B outcomes. The original four-cell audit differs by up to 0.100 pp. [Replacing the four pure values and refitting](results/sensitivity.csv) changed no pass verdict. Overlapping folds, shared prompts and one blend preclude independent training intervals on these rankings. No significance tests were run.

### Why the original forecast missed

![Observed uniform utility, pure mean and signed contributions to the forecast miss](figures/blend.png)

For each budget, **observed blend minus frozen four-scale forecast** equals three signed terms. The pooling term is the mean of the four frozen pure predictions minus the forecast from measured blend features. Pure residual is the observed pure mean minus that mean prediction. Nonadditivity is observed blend minus observed pure mean. The last comparison requires four completed pure training conditions. These are accounting identities on the same five 14B curves. Positive terms increase the underprediction.

| Millions of tokens | Pre-14B forecast | Four-scale forecast | Pooling | Pure residual | Nonadditivity | Total miss |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | −2.850 | −1.822 | +1.553 | +1.172 | +0.460 | +3.186 |
| 16 | −2.957 | −2.200 | +2.288 | +0.742 | +2.828 | +5.858 |
| 24 | −3.020 | −2.420 | +2.717 | −0.162 | +4.446 | +7.001 |

* **Scale.** Including 14B pure data in the refit narrowed all three misses and left all three signs wrong. The same-scale pure mean itself was +0.904, +0.830 and +0.135 pp. It got the sign right, but missed by more than one point at 16 and 24 million.
* **Pooling.** At 8 million the largest term came from scoring the blend as one environment. A post hoc split of the 24-million pooling term gives 1.820 pp from log density and 0.897 from coverage. This includes which prompts entered the blend. It cannot isolate a causal effect of mixing.
* **Interaction versus noise.** At 24 million both seeds beat the pure mean. The sign against HL differed across seeds at every budget. Feature interactions can be estimated from pure data. Pair-specific mixture effects cannot, since every product of two distinct mixture weights is zero on every pure training row. One blend cannot separate those effects from subset selection, dynamics or seed noise.

The [released contrasts](https://github.com/anarres-organization/anarres/blob/67e10457d40edca9efaaf5673f31fb3a83523ce0/experiments/mathematics/environment-utility/results/independent_candidate/audit.json) below give paired differences for seeds 9001 / 9002 followed by the upstream 95% hierarchical interval over seeds and prompts for their mean. Units are pp, positive favors UNIFORM. Resampling draw count is unavailable in that record. With two training seeds the intervals are fragile. [Full decomposition and contrasts](results/diagnosis.csv).

| Millions | UNIFORM minus pure mean | UNIFORM minus HL |
|---:|---|---|
| 8 | +2.21 / −1.29 [−2.71, +3.63] | +1.99 / −4.57 [−6.33, +3.66] |
| 16 | +6.05 / −0.40 [−1.67, +7.48] | +2.84 / −1.57 [−3.10, +4.50] |
| 24 | +3.69 / +5.20 [+2.21, +6.54] | −2.12 / +4.19 [−3.95, +5.85] |

### Fresh training plan • Analytical, no runs launched

**For a direct ranking test**, freeze one predictor before observing outcomes and sample **36 independent new composition pairs**. Train each arm once through 24 million tokens, preserving all three checkpoints. At least 25 correct pair choices out of 36 gives a one-sided exact binomial test with size 0.0144 at 50% accuracy and 83.29% power at 75%. Ties count as losses. This costs 72 trajectories or 1.728 billion training tokens. The target is realized pair selection under the chosen distribution of pairs. Multiple seeds per arm would be needed to distinguish latent mean rankings from run noise.

**For mechanism or advantage**, pair training runs by seed. Assume independent normal block differences, two-sided paired t tests, 80% marginal power and error 0.05 divided by three checkpoints within each contrast family. The ranking study uses the same error allocation. These are separate designs. There is no joint 80% claim. Use matched fresh blocks of five arms for UNIFORM versus the four-cell average or two arms for UNIFORM versus HL.

| Target contrast | Pilot sample standard deviation in pp at 8 / 16 / 24 million | Blocks for a 2 pp effect, same order | Runs through all checkpoints | Generated training tokens |
|---|---|---|---:|---:|
| UNIFORM minus pure mean | 2.48 / 4.56 / 1.07 | 20 / 58 / 7 | 290 | 6.96 billion |
| UNIFORM minus HL | 4.64 / 3.12 / 4.47 | 60 / 29 / 56 | 120 | 2.88 billion |

Each pilot deviation has just one degree of freedom. Assuming instead a fixed 2 or 4 pp standard deviation requires 14 or 45 blocks respectively for a 2 pp effect. [All scenarios](results/power.json) include 1, 2 and 4 pp alternatives. Totals use the largest cohort at every checkpoint and exclude screening and evaluation. Repeating the same mixture tests that contrast alone. New independent compositions are needed to test generalization.

## B. Empirical • Half-cost certification NOT_SUPPORTED

[Experiment 06](../06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/results.md) asked whether four **pure** 14B environments would retain the same forecast winner. That winner is HL under the original pre-14B model at every budget. We reconstructed all 12 scores within $4\times10^{-15}$ pp. A [separate training outcome](results/diagnosis.csv) can favor another environment. The certificate covers the frozen rule alone.

The replay used seed 20261214 and 5,000 validation plus 5,000 independent test permutations **per design**. A sample of 128 groups per cell reads 512 of 1,024 groups or 4,096 responses. Each draw shuffles without replacement. Matched sampling pairs ranks by starting success from earlier screening, then mean tokens and ID. Quartiles balance those ranks. These are different prompts across cells. No confirmation outcomes enter matching. The new draws hold out random order only.

**At half cost every eligible method abstained on all 5,000 test panels in each design.** Correct and wrong certificates each occurred on 0/5,000 panels (two-sided 95% exact interval 0–0.074% each). The conditional error among issued certificates is undefined. The gate required a one-sided 95% lower bound ≥95% correct and upper bound ≤5% wrong on both streams. Validation likewise had zero correct and zero wrong. No eligible method issued a wrong certificate at any stopping time in either stream.

**First tested sizes meeting the rate criteria** were identical on validation and test. A smaller size costs less. Counts below are cumulative correct stops on independent-cell test panels at the reported size, with two-sided 95% Clopper–Pearson intervals over draws. Mean cost counts actual confirmation tokens consumed at the first stop, including census if needed, divided by all 73,886,662 confirmation tokens. Brackets in that column give the central 95% of panel costs. Earlier screening, training and evaluation are excluded.

| Rule | Independent | Matched | Quartiles | Correct at independent size | Independent mean token share |
|---|---:|---:|---:|---|---|
| Original rectangular bounds | 254 | 254 | 256 | 5,000/5,000 [99.926%, 100%] | 99.22% [99.04%, 99.43%] |
| Coupled worst-case bounds | 244 | 244 | 244 | 5,000/5,000 [99.926%, 100%] | 95.09% [93.47%, 95.79%] |
| Anytime 95% confidence sequences | 240 | 240 | 240 | 5,000/5,000 [99.926%, 100%] | 93.74% [93.21%, 94.30%] |

The original rule could not be checked at 254 with equal quartiles. The grid skips intermediate sizes. Coupling missing mass with its squared sum saved ten groups per cell while preserving the worst-case contract. A confidence sequence allows up to 5% probability of any wrong certification over the entire sampling path per design. At 240 groups, it certified 5,000/5,000 independent, 5,000/5,000 matched and 4,999/5,000 quartile test panels. The coupled deterministic check reached only 704/5,000 independent panels then. One raw coordinate sequence missed coverage on one independent validation panel and on one independent test panel, without an incorrect winner. Each paired design had zero such panels on both streams.

![Cumulative certification by sample size and approximate rule at half cost](figures/certification.png)

**Approximate decisions at 128.** A fixed-look, first-order Student interval for each score difference met the empirical frequency cutoffs. Its nonlinear approximation was excluded from the guarantee gate in advance. All issued decisions below were correct, with zero false per 5,000 panels and zero per issued decision. Intervals are two-sided 95% exact over test panels. A plain highest-score choice without bounds also agreed on 5,000/5,000 test draws in each design.

| Sampling design | Validation correct | Test correct and 95% interval | Test abstentions | Test standard deviation of HH minus HL score |
|---|---:|---|---:|---:|
| Independent | 4,985/5,000 | 4,984/5,000 [99.48%, 99.82%] | 16 | 0.00739 |
| Matched | 4,978/5,000 | 4,976/5,000 [99.29%, 99.69%] | 24 | 0.00733 |
| Matched quartiles | 4,970/5,000 | 4,968/5,000 [99.10%, 99.56%] | 32 | 0.00739 |

The closest rival by full score was HH. Matching barely changed variability for that gap, and increased the standard deviation of HL minus LL from 0.00819 to 0.00889. These are pre-budget ranking units, with lower dispersion better. Pairing reduced dispersion on two of six gaps on test. This release gives no consistent advantage to matching.

[All looks, counts, false rates and intervals](results/certification.csv) · [Stopping costs](results/stopping.csv) · [All six paired gaps](results/gap_variation.csv) · [Panel records](results/panels.npz)

### Why the worst-case half-sample cannot work • Post hoc, analytical and numerically checked

For **any** 128 observed HL groups from this release, keep those records and the other three cells fixed. Fill each remaining HL group with eight untruncated 128-token responses, four correct and four incorrect. Each group has sevenfold mass 32 within the stated bounds. This hypothetical completion makes HH outrank HL. The actual completion favors HL. Both give the auditor exactly the same observations.

Let $z$ be the mean retained sevenfold mass divided by 32. The entire released HL cell has sevenfold mass 2,789, so $0\le z\le 2789/4096$. The changed cell's density is at least $32\cdot10^6(1+z)/(7(98304+1024))$. Cauchy's inequality bounds its coverage above by $(1+z)^2/[2(1+z^2)]$. Both expressions increase on this range. On each of 128 intervals we used the left endpoint for density and the right for coverage. For density ratio $R$ of changed HL to fixed HH, $R>1$. The first eight positive terms of the log series in $(R-1)/(R+1)$ lower-bound $\log R$. [Exact rational arithmetic](results/obstruction.json) gives an HH advantage above 1/200 in ranking units in **every** interval.

Consequently, no audit restricted to these observations can certify HL against all bounded completions after at most 128 reads of HL, even with complete rival data. Fewer reads can be extended to 128 actual observations first. This says nothing about the plausibility of that artificial completion, designs spending more on HL than on rivals, or the probability of error under random sampling. This check used the census after scoring and never informed a stopping decision.

### Lean-checked • Conditional sequential error bound

[PairedCertify.lean](../../lean/SublinearOversight/PairedCertify.lean) counts paths with any incorrect declaration. If each of $J$ one-sided channels ever misses on at most $1/(20J)$ of equiprobable paths, simultaneous coverage implies score enclosure and decisions require strict separation, the fraction with any wrong certificate is at most 1/20. No independence across channels or looks is assumed. A two-look witness attains 2/40. All three declarations passed [Lean 4.36.0 axiom checks](results/lean_check.json). The concentration calculation, floating-point implementation, post hoc obstruction and training forecasts are outside this proof. The [statistical argument](README.md#how-the-bounds-work) gives the channel assumptions and their justification separately.

## Limits and reproducibility

The release contains 3,553 distinct training prompt IDs in 4,096 pure-cell slots. There are no exact training and evaluation ID matches, but 350 training IDs recur from 8B to 14B and the upstream audit flagged 14/1,000 lexical near-duplicates at word-five-gram Jaccard similarity ≥0.7. All checks retain the full evaluation panel. Thus **new-run generalization and asymptotic sublinear scaling remain NOT_ESTABLISHED**. The findings concern one fixed allocation specification, one policy family and one training contract. They do not certify a downstream utility win.

The final deterministic rerun passed 68/68 tests across Experiments 01–08, including 18/18 in this folder. The review log refers to 16 tests because two extra checks of archived tables and costs were added during review. The [replay log](logs/replay.txt) records all six sampling streams. Local CPU only, $0.00 paid application programming interface spend. No new reinforcement learning runs.

**TLDR-end:** [sublinear-scalable-oversight: Experiment 08] The mixture remained unpredictable. Tighter bounds reduced the required sample modestly. The half-sample reproduced the choice reliably on these records but could not certify it against arbitrary completions.
