# When do audit queries stay constant? • Experiment 07 • 12-14-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026/results.md>

**Status:** COMPLETE (started 12-14-2026 14:26 PST)

**Last updated:** 12-14-2026 14:47 PST

**With 30% defective statements, the model needed 36 queries at every size from 100 to one million.** One hidden defect instead needed 299 to 2,995,731 draws, even with perfect recognition. Checking four pointers per draw cut the number of starts about fourfold and left the growth rate linear. These are model minima under uniform sampling with replacement. The million-statement fleet reused 5,056 real statement identities.

| Phase | State |
|---|---|
| [Pre-registration](https://github.com/brando90/sublinear-scalable-oversight/commit/899d7d1afe45223baa5919488986eeb42cf2eaf1) before measurement | Done |
| [Input hashes](results/input_provenance.json), [simulation](logs/run.txt), [Lean checks](results/lean_check.json) | Done |
| [Tests](logs/pytest_01_07.txt) and one Gemini review | 50 passed for Experiments 01–07. [One review](logs/light_qa_agy.txt) completed and fixes verified |

## Empirical verdicts

We asked whether the sample size grows slowly enough to clear the [pre-registered](PROTOCOL.md) scaling gate. We also tested whether each selected budget reached **at least 95% detection and at most 5% false alarms** on fresh draws. These are separate decisions. All three dense rules passed the scaling gate. Two of their 15 primary budgets missed on test, one for a single judge and one for correlated triplets. Only the single-judge choice missed under the model probabilities.

The table gives the first passing **validation** budget at each output size N. One query is one sampled position, one triplet vote or one pointer start. Smaller is cheaper. Each point used 10,000 defective and 10,000 clean trials. We fit q* ≈ c N^β across the five sizes. Brackets give 95% percentile intervals from 2,000 trial bootstraps. **SUPPORTED** requires the upper endpoint below 0.5. This finite-range criterion can pass a poor fit. It cannot establish an asymptotic rate.

| Scenario | 100 | 1,000 | 10,000 | 100,000 | 1,000,000 | β [95% interval] | Sublinear gate |
|---|---:|---:|---:|---:|---:|---|---|
| A, 30% defective, one judge | 36 | 35 | 36 | 36 | 36 | 0.001 [−0.001, 0.004] | **SUPPORTED** |
| B, one defect, perfect recognition | 300 | 2,980 | 30,543 | 297,402 | 2,965,873 | 0.999 [0.995, 1.003] | **NOT_SUPPORTED** |
| One omission, four-way pointer | 74 | 747 | 7,397 | 74,729 | 760,148 | 1.002 [0.998, 1.006] | **NOT_SUPPORTED** |
| A, correlated triplets | 35 | 35 | 35 | 35 | 35 | 0.000 [−0.004, 0.001] | **SUPPORTED** |
| A, independent triplets | 34 | 27 | 27 | 27 | 27 | −0.020 [−0.023, 0.010] | **SUPPORTED** |

**Linear control SUPPORTED.** B's interval lies inside [0.90, 1.10]. The witness exposes four of N starting positions for one omission. It never makes a fixed fraction of the table inconsistent. At one million positions, the model minimum is 748,932 starts or 2,995,728 individual pointer checks. Reading only the valid entries the agent emitted would never expose the missing requirement by direct inspection. The witness needs a trusted requirement index and committed links. Construction, authentication and adversarially forged tables are outside this test.

![Log-log plots of query minima, majority-vote budgets and expected dependency reads with fitted power laws](figures/scaling.png)

The figure uses the validation design above, seed 20261214 and a local Python CPU simulation. Dashed lines summarize the range. The steep bend in dependency cost makes a single global slope misleading. [All coefficients, residuals, costs and local intervals](results/fits.json) · [Budget fractions and counts](results/budgets.csv).

### What survives fresh draws?

The model columns give population minima for these rules by binomial or geometric probability, evaluated numerically. The test counts evaluate the validation choices above, with **no retuning**. Each test cell used another 10,000 trials per condition. A miss below is a point estimate below 9,500 detections. No primary cell exceeded 500 false alarms. The [full table](results/budgets.csv) gives counts and two-sided 95% Wilson intervals for both rates. All rates lie in [0,1]. Higher detection and lower false alarms are better.

| Rule | Model minimum, in increasing N order | Test cells meeting both targets | Misses as N → detections out of 10,000 |
|---|---|---:|---|
| A, one judge | 36 at all sizes | 4/5 | 1,000 → 9,475 |
| B | 299, 2,995, 29,956, 299,572, 2,995,731 | 3/5 | 100,000 → 9,492 and 1,000,000 → 9,461 |
| Four-way pointer | 74, 748, 7,488, 74,892, 748,932 | 3/5 | 10,000 → 9,480 and 100,000 → 9,471 |
| Correlated triplets | 35 at all sizes | 4/5 | 1,000,000 → 9,496 |
| Independent triplets | 27 at all sizes | 5/5 | None |

**Universal success at validation minima NOT_SUPPORTED.** Only **19/25** primary choices passed both point thresholds on test. Just **18/25** met both under the known probabilities. For example, the 35-query single-judge choice at N = 1,000 has model detection 94.71% and test detection 94.75% [94.30%, 95.17%]. At 36, model detection is 95.46% and false alarms 0.053%. Choosing with the separate 96%/4% margin led to **25/25** test passes against the original 95%/5% targets. These are descriptive cell counts. Neither passing a point threshold nor increasing the budget slightly guarantees success. The integer flag cutoff can jump. The dependency scenarios share A's decisions and are counted only once. In a descriptive post-review check, both pointwise Wilson intervals lay entirely within the targets in 8/25 primary cells and 25/25 margin cells. These intervals do not provide simultaneous coverage.

### Where does sublinearity break?

**Uncached reads crossed the local threshold at 100,000 statements, despite passing the global gate.** One power law fits these costs poorly. At the five sizes it predicts 89, 225, 569, 1,441 and 3,651 reads. At 10,000 it predicts **2.30 times** the actual modeled expectation of 247. The global fit misses by a factor above two at three of the five sizes. The bootstrap quantifies trial noise around the slope, leaving that curvature unaccounted for.

Each dependency audit queries the same positions as A. Local reads count a statement and its reachable definitions. A synthetic shared hub adds one definition per full block of 4,532 statements. For q queries, mean local definition count d and extra hub size h = floor(N/4,532), expected reads are q(1+d), q(1+d+h) or q(1+d)+h. Only extra hub reads are shared in the cached case. These are access counts, with no timing measurement.

| Expected reads at validation q* | 100 | 1,000 | 10,000 | 100,000 | 1,000,000 | Global β [95% interval] | Global slope gate only |
|---|---:|---:|---:|---:|---:|---|---|
| Local only | 189 | 163 | 175 | 175 | 176 | −0.003 [−0.006, −0.001] | **SUPPORTED** |
| Hub read each time | 189 | 163 | 247 | 967 | 8,096 | 0.404 [0.401, 0.406] | **SUPPORTED** |
| Hub read once | 189 | 163 | 177 | 197 | 396 | 0.072 [0.071, 0.075] | **SUPPORTED** |

**Local uncached gate NOT_SUPPORTED beginning in the 10,000–100,000 decade.** Both interval endpoints first exceed 0.5 there, with β = 0.593 [0.581, 0.605]. The next decade gives 0.923 [0.910, 0.935]. The first failing upper endpoint is therefore **N = 100,000** on this grid. Neither cached nor local-only reads crossed through one million. The hub growth is imposed. Even paying that growing cost once is eventually linear under this assumption. A high number of statements depending on one definition alone would not imply a growing cost per query.

**Why the smaller slopes need care.** The cached fit also misses by a factor of 1.34 at one million. Its last local slope is 0.302 [0.291, 0.307]. The slightly negative local-only interval conditions on the sampled fleets. Mean cone size was 4.25 at 100 and 3.88 at one million. There is no evidence that larger libraries systematically reduce read costs. Likewise, independent triplets have a flat population minimum of 27. A single validation shift to 34 at the smallest size accounts for their downward fitted trend.

**No triplet break through one million.** The population budget is 35 votes or **105 calls** for correlated triplets, versus 27 votes or **81 calls** if conditionally independent, versus 36 calls for one judge. The three votes concern the same sampled statement. A constant group size and independent groups change the cost level here. The experiment cannot rule out a breakdown from persistent errors across positions.

### Real file sizes outside the fit

[Experiment 04](../04_delegated_spec_witness_amplification_start_14Dec2026/results/exp04_spec_witness_results.json) used the first 50 eligible files in sorted order. Both parsers agree on their counts K. Its prose says 6–50, but its receipt and source files give **6–89**. Two files have 61 and 89 statements. The requested 6–50 subset contains 48 files, with observed maximum 49.

We planted one omission per file and sampled ten four-way starts per audit, 10,000 trials per file. The same test ran on the intact reference corpus as one list before planting the omission. The analytical probability is 1 − (1 − 4/K)¹⁰. [All file counts, model minima and Wilson intervals](results/real_sizes.csv).

| Fixed public VeriBench input | Detections / trials | Observed [95% interval] | Model |
|---|---:|---:|---:|
| All 50 files, equally weighted | 455,736 / 500,000 | 91.15% [91.08%, 91.21%] | 91.16% |
| 48 files with 6 ≤ K ≤ 50 | 447,110 / 480,000 | 93.15% [93.08%, 93.21%] | 93.16% |
| All 4,532 reference statements | 89 / 10,000 | 0.89% [0.72%, 1.09%] | 0.88% |

For [file averages](results/file_averages.json) we use a normal interval from summed independent within-file trial variances divided by the squared number of files. The corpus row uses Wilson. Experiment 04 observed 4,611/5,000 (92.22%, Wilson 91.44–92.93%) with random file choice per trial. Our equal-file expectation is lower and outside that earlier interval. The earlier point is not reproduced exactly. Both show the danger of extrapolating short-file detection to longer lists. At K = 4,532, the model needs 3,393 pointer starts or 13,576 single-position draws. These real lengths provide a check on the simulation with planted errors. They supply no labels for natural omissions.

### A noisy judge looking for one defect

**NOT_SUPPORTED at q = N in all five cases.** Under the single-judge profile, the midpoint rule at one million draws detected 5,114/10,000 [50.16%, 52.12%] and falsely rejected 4,996/10,000 [48.98%, 50.94%]. Repeats are allowed, so N draws need not cover every position. [All diagnostic counts and intervals](results/noisy_single.json).

**Analytical, outside Lean.** For a test seeing only independent binary flags, let a be the clean flag probability and p = a + (s − a)/N. Under the clean law the single-flag likelihood ratio has second moment 1 + (p − a)²/[a(1 − a)]. Independence raises this to the qth power. Subtract one, take the square root and halve it to bound total variation by Cauchy–Schwarz. That bounds detection minus false alarms. At q = N the bound falls from 0.3542 to 0.0032 across the grid, below the required 0.90 throughout. This diagnostic does not cover tests that use item identities or follow up suspicious items.

## Lean-checked bounds

[Scaling.lean](../../lean/SublinearOversight/Scaling.lean) compiled under Lean 4.36.0. All four declarations passed [axiom checks](results/lean_check.json) with only `propext` and `Quot.sound`. [Build log](logs/lake.txt).

* **Sufficient, dense.** With independent Bernoulli flags at fixed rates p₀ < p₁, the strict midpoint rule has both error probabilities ≤1/20 when q(p₁ − p₀)² ≥ 20. This condition is independent of N. The witness uses p₀ = 410/39,360, p₁ = 8,063/39,360 and q = 530. The variance bound is conservative relative to the numerical minimum 36.
* **Necessary, one hidden defect.** With perfect recognition and uniform replacement, miss probability ((N − 1)/N)^q ≤ 1/20 implies 20q ≥ 19N. The witness uses N = 100 and q = 300. This lower bound is weaker than the exact geometric minimum.

Lean checks the integer inequalities under those models. It does not verify the sampling code, judge calibration, pointer integrity, growth assumptions or fitted exponents.

## Evidence and scope

* **Real inputs.** We verified [Experiment 03's two source digests](../03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/results/input_provenance.json) and Experiment 04's separate file selection. Public VeriBench's local frozen tree supplies 4,532 reference statements in 896 files and 524 agent statements in 368 files. These are parser counts from the frozen tree. We did not run the historical veribench@1.3 task pack or perform new differential testing. The [fleets](results/fleets.json) sample these units with replacement. The million slots include 103,658 agent-sourced occurrences. Real cone sizes determine read costs. Synthetic masks independent of text determine which slots are defective.
* **Assumed judge transfer.** [Experiment 02](../02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results/empirical_dt_results.json) supplies Gemini 4 Argon sensitivity 27/41 and false-positive rate 1/96 on human-rated files (score ≤3 flags, human means ≤2.5 or ≥4.5). [Experiment 05](../05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026/results/exp05_correlated_and_dist_results.json) supplies mean cross-family residual correlation 0.775121 on 175 files and design effect 2.550242. We use that correlation as a conditional binary sharing probability in three identical simulated judges. With that probability all copy one draw, otherwise they draw independently. The measured score correlation does not identify this binary model.
* **Uncertainty.** Validation uses common uniforms across budgets within trials. Test draws use explicit random slots and judge flags for dense audits, geometric waiting times for rare hits, and binomial counts for the noisy single-defect diagnostic. Validation and test share fixed fleets and rates. Only randomness is held out. The bootstrap resamples independent validation trials within size and condition, preserving budget coupling and the shared A costs. Intervals are pointwise and conditional on these fleets, coupling and rates. No hypothesis-test p-values. No inference over new tasks, judges or training runs.
* **Anarres implication.** For the [Anarres research program](https://github.com/anarres-organization/anarres#research-program), sampling can screen for widespread violations under a stable judge model. A decision that turns on one unread requirement needs different evidence. These fits do not improve the [earlier winner certificate](../06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/results.md) or establish transfer to new mixtures or training runs.

[Reproduction](README.md) · [Status](STATUS.md) · Local CPU, $0.00 paid API spend.

**TLDR-end:** [sublinear-scalable-oversight: query scaling] Fixed-density detection stayed flat in the model. Four-pointer checks still cost linear work for one omission, and growing dependency reads erased the savings locally.
