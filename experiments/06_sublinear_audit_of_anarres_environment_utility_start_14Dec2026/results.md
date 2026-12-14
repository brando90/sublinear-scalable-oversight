# What a partial Anarres audit can establish • 12-14-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/results.md>

**Status:** COMPLETE (started 12-14-2026 13:11 PST)
**Last updated:** 12-14-2026 13:30 PST

**Sampling preserved the training choice much sooner than it certified the forecast.** On four released math environments, reading 48 of 256 prompts per environment kept regret within one percentage point at all three budgets in **9,840/10,000** test draws (98.40%, 95% interval 98.13–98.64%). A conservative check against every possible completion of the unread records first cleared the target at **254/256**. Neither finding certifies improvement on a new training run.

| Phase | State |
|---|---|
| [Pre-registration](https://github.com/brando90/sublinear-scalable-oversight/commit/90a2d705bc3999e3b863820d883ae9c2d0034a68), replay, exact enumeration | DONE |
| Lean build, numerical checks and tests | DONE |
| [Single Gemini review](logs/light_qa_agy.txt) | DONE • four reporting gaps addressed, decision gates unchanged |

[Protocol](PROTOCOL.md) · [All 38 curve rows](results/curves.csv) · [Decisions, baselines and sensitivities](results/audit.json) · [Input hashes](results/input_provenance.json) · [Google Doc](https://docs.google.com/document/d/14Ooc_LUgfCCEI7-5wcdUufq7jIN4BpLk1o0qbC6VhSM/edit?usp=drivesdk)

## Empirical verdicts

| Question | Decision and evidence |
|---|---|
| H1. Can a quarter of the prompt groups suffice for low regret? | **SUPPORTED** on this release. The first passing grid point used 192/1,024 groups and 18.75% of expected final probe tokens. |
| H2. Can that budget certify the forecast winner under arbitrary missing data? | **NOT_SUPPORTED** by this interval method. At 64 groups per cell, 0/10,000 test panels certified. At 254, 10,000/10,000 certified. A sharper method could abstain less. |
| H3. Does full probing beat both baselines? | **NOT_SUPPORTED**. Always choosing HL ties the full forecast at 0.288 mean regret with no extra confirmation tokens. Random choice averages 2.719. |
| H4. Can a random proper subset of environments or repositories reach 95%? | **NOT_SUPPORTED** in both cases. Three of four math cells succeed on 3/4 subsets. Three of four Vero repositories retain the required mixed outcomes on 2/4 subsets. |
| Can this certify utility for a different composition or domain? | **FAILED TRANSFER** on the released uniform math mixture. Downstream reinforcement learning (RL) utility on Vero remains **NOT_ESTABLISHED**. |

### What the judge reads

The target is the allocation rule in the [Anarres release](https://github.com/anarres-organization/anarres/tree/67e10457d40edca9efaaf5673f31fb3a83523ce0/experiments/mathematics/environment-utility). Qwen3 Base 14B trained under one NeMo group relative policy optimization contract. The four labels cross high or low reward variation with high or low admission. HL means high variation and low admission. Each utility is a two-training-seed mean improvement in single-attempt success on the same 1,000 OpenR1-Math prompts. The seeds disagree on the best cell at **all three budgets**.

The judge here is a deterministic Python replay on a local processor. It samples complete eight-response prompt groups independently within each cell, without replacement. For a group with s successes, response i contributes |8 × rewardᵢ − s|/7 if untruncated and zero otherwise. All eight responses count toward token cost. The upstream summary script uses the inclusive mean. Its mass needs the factor 8/7 to reproduce the leave-one-out density used by the final forecast. Coverage is unchanged by that rescaling. Full reconstruction matched four densities, four coverages and twelve forecasts to within 4 × 10⁻¹⁵ in absolute value.

Anarres developed the final predictor through 8B after a recorded 8B miss. It froze coefficients and standardizers before the 14B outcomes. We used no fitting, verified the 1,000 evaluation IDs against all 16 training cells and kept observations out of ranking. The new analysis is retrospective. Public outcomes were known when [the protocol](PROTOCOL.md) was written. Independent validation and test **permutations** hold out audit randomness only. They reuse the same released prompts, trajectories and outcomes.

**Post-review split check.** The held-out unit for forecasting was model scale. Of 1,024 prompts in the 14B environments, **350 (34.2%) also appeared at 8B**, including 237 with the same quadrant label. There were 3,553 unique training IDs across 4,096 slots and zero exact matches to evaluation IDs. Anarres [flagged 14/1,000 evaluation prompts](https://github.com/anarres-organization/anarres/blob/67e10457d40edca9efaaf5673f31fb3a83523ce0/experiments/mathematics/environment-utility/results/sensitivity/sensitivity_summary.json) at word-five-gram Jaccard similarity ≥0.7 to training. Removing them changed single-attempt success by up to 0.677 pp across 49 released 14B policies. HL remained best at the restricted endpoint. The pre-registered budget curves below still use all 1,000 evaluation prompts. The endpoint check does not validate these curves on a fully novel prompt panel.

### How the decision changes

Regret equals best observed improvement minus the chosen improvement, in percentage points (pp, 0–100, lower is better). A draw succeeds if its largest regret across the three budgets is ≤1 pp. Only HL satisfies this requirement, so success also equals exact agreement with the full decision. Higher is better for both rates. Each row uses 10,000 test draws. The intervals are two-sided 95% Clopper–Pearson intervals over draws. Standard deviation (SD) describes the per-draw mean across budgets. The census is deterministic. Its table entry uses exact certainty, while the raw curve file retains the mechanical binomial calculation for all rows. No intervals here measure training uncertainty.

| Groups per cell | Mean token share | Successes | Success interval | Mean regret ± SD (pp) | Mean worst regret (pp) | Certified |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.39% | 5,821 | 57.24–59.18% | 1.707 ± 1.908 | 2.960 | 0 |
| 16 | 6.25% | 8,496 | 84.24–85.66% | 0.625 ± 0.997 | 1.462 | 0 |
| 32 | 12.51% | 9,470 | 94.24–95.13% | 0.379 ± 0.483 | 1.048 | 0 |
| **48** | **18.76%** | **9,840** | **98.13–98.64%** | **0.312 ± 0.232** | **0.916** | **0** |
| 64 | 25.01% | 9,958 | 99.43–99.70% | 0.293 ± 0.089 | 0.876 | 0 |
| 252 | 98.44% | 10,000 | 99.96–100% | 0.288 ± 0 | 0.863 | 0 |
| **254** | **99.22%** | **10,000** | **99.96–100%** | **0.288 ± 0** | **0.863** | **10,000** |
| 256 | 100% | 10,000 | Exact 100% | 0.288 ± 0 | 0.863 | 10,000 |

![Test probability, mean regret and certification near the census](figures/allocation_audit.png)

The investigator-set gate required a one-sided 95% lower bound of at least 95%. At 32, validation achieved 9,497/10,000 (lower bound 94.60%). At 48 it achieved 9,866/10,000 (98.45% lower bound), confirmed on test (98.18% lower bound). At 254, the certificate lower bound was 99.97% on each stream. All thresholds are **first tested sizes**. The grid skips 33–47 and 253. Other test points are descriptive. The square-root reference of 16 missed the target. A fixed fraction on one population cannot establish sublinear scaling.

At 48 the test choices were HH 19, HL 9,840, LH 3 and LL 138. Zero-signal cells are ineligible. Fixed HL resolved all-zero draws 149 times at one group, 6 times at two and zero times thereafter on test. These tiny-sample results depend on that fallback. The figures below compare the same fixed test outcomes and two seeds (9001, 9002). The last column averages 10,000 draws.

| Training tokens | Full choice | Observed best | Seed winners | Full or fixed HL regret (pp) | Best hits at 48 | Mean regret at 48 (pp) |
|---:|---|---|---|---:|---:|---:|
| 8 million | HL | HL | LL / HL | 0 | 9,840 | 0.011 |
| 16 million | HL | LL | HL / LL | 0.863 | 138 | 0.863 |
| 24 million | HL | HL | HL / LL | 0 | 9,840 | 0.061 |

**Cost.** Sampling 48 groups per cell reads 1,536 responses. The mean sampled cost was 13,858,539 of 73,886,662 generated action tokens (18.76%, central 95% of panels 17.86–19.61%). Equal inclusion gives exactly 48/256 = 18.75% in expectation. Lower is cheaper. This is what generating those final confirmation probes would have cost. The replay generated none. Earlier screening, construction of the four labeled distributions, training, and evaluation are excluded. Fixed HL needs those labels. Its zero **additional** confirmation cost prevents a claim that probing is necessary here.

### What a certificate covers

**Analytical and numerically checked.** The score differences share a positive budget factor. The ranking term decreases with log signal density and increases with effective coverage. For m unread groups, add between 0 and 32m to seven times the observed mass, between 0 and 1,024m to the sum of squared sevenfold masses and between 0 and 98,304m tokens. Divide lower numerators by upper denominators and vice versa, cap coverage at one and leave cells with no observed mass unconstrained. Accept only if the sampled winner's lower score exceeds every rival's upper score. Across both streams, every certificate identified the full forecast winner. The order of the remaining three cells is unchecked. The calculation uses floating point with a 10⁻¹² ranking margin. This conservative sufficient condition concerns **stability of the forecast winner**. It says nothing about model misspecification or actual future gains.

**Lean-checked.** If b of n candidates fail the contract, a uniformly sampled k-subset contains only failing candidates with probability $\binom{b}{k}/\binom{n}{k}$ for $1\le k\le n$. A rule choosing one member of that subset must fail at least this often. [Lean 4.36.0](../../lean/SublinearOversight/EnvUtilityAudit.lean) proves the exact numerator, denominator and count inequality, plus a tight three-of-four example. All four declarations passed [axiom checks](results/lean_check.json). This theorem does not cover the interval routine, probe simulations, or rules allowed to select an uninspected candidate.

**Exact enumeration.** All 15 nonempty subsets per domain are equally weighted within size, with no sampling error. In math, three unacceptable cells give a failure floor of (4 − k)/4, attained by the frozen rule. Each selected cell uses its full 256 groups. The Vero column tests one necessary condition separately.

| k | Math successes | Mean probe share | Mean regret (pp) | Vero subsets retaining mixed outcomes in ≥2 repositories per mode |
|---:|---:|---:|---:|---:|
| 1 | 1/4 | 25% | 2.719 | 0/4 |
| 2 | 3/6 | 50% | 1.845 | 1/6 |
| 3 | 3/4 | 75% | 1.322 | 2/4 |
| 4 | 1/1 | 100% | 0.288 | 1/1 |

### Transfer limits and judge costs

**Failed composition transfer.** Anarres [refit on all four scales after 14B](https://github.com/anarres-organization/anarres/blob/67e10457d40edca9efaaf5673f31fb3a83523ce0/experiments/mathematics/environment-utility/results/independent_candidate/uniform_14b_forecast.json) and froze that model before uniform-mixture outcomes. For this separate forecast, predicted versus observed improvements at 8, 16 and 24 million tokens were −1.82 vs +1.36, −2.20 vs +3.66 and −2.42 vs +4.58 pp. All three signs were wrong on this one two-seed curve. As a post-review check, applying the original three-scale predictor to the released mixture coordinates also gave the wrong signs (−2.85, −2.96 and −3.02 pp). We did not add it to the four-way selection or infer a statistically significant win over HL.

**Formal verification.** The [Vero development measurement](https://github.com/anarres-organization/anarres/tree/67e10457d40edca9efaaf5673f31fb3a83523ce0/data/formal-verification/vero#repeated-measurement-result) reports 1,653 strict passes in 2,776 specification trials across 32 GPT-5.6 Sol attempts. Of 694 specification-mode groups, 289 had mixed outcomes, all from Arithmetic and Verified Bitmasks. The full release passed both upstream **support** and **readiness** gates. Removing one repository left at least 81 mixed groups, above the threshold of eight. The hosted policy has no training comparison here.

| Development repository | Strict passes, proof mode | Mixed groups | Strict passes, code and proof | Mixed groups |
|---|---:|---:|---:|---:|
| Arithmetic | 224/764 | 112/191 | 553/764 | 96/191 |
| Verified Bitmasks | 235/496 | 39/124 | 385/496 | 42/124 |
| PiggyBank | 92/92 | 0/23 | 92/92 | 0/23 |
| PrimePy | 36/36 | 0/9 | 36/36 | 0/9 |

Each group covers four attempts. The upstream contract scored all 191 specifications in one Arithmetic attempt as zero for an integrity failure involving `native_decide`. That created 28 mixed groups. The release reports 123 instead of 151 mixed proof groups if that attempt is omitted, with both gates still passing. All 16 attempts stopped by the 100-turn cap came from the two repositories with mixed outcomes. In a post-review enumeration of [both upstream gates](https://github.com/anarres-organization/anarres/blob/67e10457d40edca9efaaf5673f31fb3a83523ce0/data/formal-verification/vero/measurement-analysis.codex-sol-v1.json), **4/4** three-repository subsets passed support and only **2/4** passed readiness. The original H4 calculation tests the mixed-repository requirement alone.

**Sensitivity scenarios, not new Anarres measurements.** The measured replay needs no language model judge. The following calculations describe an additional specification audit if the earlier studies' rates carried over.

* [Experiment 05](../05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026/results.md) measured mean residual correlation 0.775 across three judges on 175 files. With equal variances and independent groups the design effect is 2.55. Three ratings on one group yield 3/2.55 = 1.176 independent-equivalent ratings for a mean. Matching 192 independent ratings requires 164 triplets (492 calls), but those cover only 164 groups. Covering all 192 in triplicate takes **576 calls**. This variance calculation cannot rescale a nonlinear ranking guarantee.
* The Parnas–Ron dependency cost is real here because one group's mass needs all eight responses. In a separate scenario, [Experiment 03](../03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/results.md) measured 3.996 local definitions per gold read cone on 4,532 statements. At 192 groups in triplicate that implies about 2,302 definition reads without caching or 767 sharing context within each triplet. The units differ from generated tokens.
* For one decisive defect, inclusion is only 48/256. Even perfect detection needs at least 244/256 groups per cell for 95% detection under this design. With [Experiment 02](../02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results.md)'s Astra semantic-bug sensitivity of 3/37, the chance of finding the defect at 48 falls to 1.52%, reaching just 8.11% at census. A permanent blind spot gives zero. Astra also flagged 2/148 valid probes, so a single flag need not prove a defect. No sensitivity or correlation transfer has been established here.

[Reproduction commands](README.md) · [Status and review](STATUS.md). Paid API spend $0.00. No RL rerun.

**TLDR-end:** [sublinear-scalable-oversight: Anarres audit] A small sample often reproduced the same decision. The robust check needed almost every probe, and fixed HL tied the full decision.
