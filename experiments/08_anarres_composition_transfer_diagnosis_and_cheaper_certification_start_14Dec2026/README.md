# Experiment 08 • Anarres composition and certification • 12-14-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/08_anarres_composition_transfer_diagnosis_and_cheaper_certification_start_14Dec2026/README.md>

**TLDR:** Five predictors missed the uniform blend. Tighter bounds saved ten confirmation prompts per environment under the original worst-case contract. A probabilistic rule saved fourteen. Half cost remains out of reach for those rules.

As of 12-14-2026. [Results and decision](results.md) · [Frozen protocol](PROTOCOL.md) · [Run status](STATUS.md)

## Questions

1. Can a model trained on pure environments predict a new blend? Require the correct sign, ≤1 percentage point error, useful ranks and correct selection under both holdouts at all three budgets.
2. Can an auditor certify the four-environment forecast after inspecting at most 128 of 256 prompts per environment? Require at least 95% correct certificates and at most 5% wrong per panel with exact one-sided limits on two streams. The target is a training allocation contract.

This experiment stays in the active regression suite and uses [Experiment 06](../06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/README.md) for the original grouping, ranking, rectangle and release checks.

## Reproduce on CPU

Run from the repository root with Python 3.11, NumPy, SciPy, Matplotlib and pytest. Supply a read-only [Anarres checkout](https://github.com/anarres-organization/anarres/tree/67e10457d40edca9efaaf5673f31fb3a83523ce0) at that exact revision. No weights, remote execution, new responses or credentials are needed.

```bash
D=experiments/08_anarres_composition_transfer_diagnosis_and_cheaper_certification_start_14Dec2026
python3 -B "$D/scripts/run08.py" --root "$HOME/anarres-readonly"
python3 -B "$D/scripts/figures08.py"
python3 -m pytest -q experiments/0*/tests
(cd lean && lake build && lake build SublinearOversight.PairedCertify && lake env lean SublinearOversight/PairedCertify.lean)
python3 ~/agents-config/skills/proof-lean-numeric/scripts/lean_check.py \
  --project lean --file SublinearOversight/PairedCertify.lean \
  --decl SublinearOversight.PairedCertify.anytime_union_bound \
  --decl SublinearOversight.PairedCertify.sequential_false_certificates \
  --decl SublinearOversight.PairedCertify.witness_two_looks
```

The final command uses the owner's optional axiom checker. The project root module does not import this file. The explicit module target and compiler invocation matter. The [build log](logs/lake.txt) and [axiom report](results/lean_check.json) preserve the checks.

## Data and outputs

* [inputs08.py](scripts/inputs08.py) checks the release revision, manifest against Experiment 06, all listed file hashes, the original inspector and prompt IDs. It matches the blend against its 64-per-cell manifest and recalculates its density and coverage. [Inputs and versions](results/inputs.json).
* [composition08.py](scripts/composition08.py) joins the smaller-scale clocks by scale, cell, seed and step. The holdout masks exclude whole curves before fitting. [Predictions](results/predictions.csv) include training counts and excluded labels. [Metrics](results/metrics.csv) give scale-specific rankings and forecast errors. [Gates](results/summary.csv) and [sensitivity](results/sensitivity.csv) use both validation schemes. [Diagnosis](results/diagnosis.csv) includes paired seed contrasts and the frozen forecasts.
* [power08.py](scripts/power08.py) computes [prospective sample sizes](results/power.json). The two-sided noncentral t calculation uses its squared, noncentral F representation. Exact integer binomial sums independently check the ranking design.
* [certify08.py](scripts/certify08.py) and [run08.py](scripts/run08.py) produce [cumulative counts](results/certification.csv), [stopping costs](results/stopping.csv), [gap variability](results/gap_variation.csv) and [individual panels](results/panels.npz). The archive contains numeric arrays only. Load with NumPy using `allow_pickle=False`. Keys start with design and split, such as `paired_test_`. Suffixes are `looks` (groups per cell), `tokens` (all four cells), `plugin`, `rectangle`, `coupled`, `sequence` (choices at each look), `delta` (choice at 128), `gaps`, `se` (six estimates and standard errors at 128 in upper triangular pair order), and `outside` (any monitored raw confidence interval missed). Labels 0–3 follow HH, HL, LH, LL. A −1 means abstention. Use the first nonnegative label for stopping.
* [witness08.py](scripts/witness08.py) checks a [post hoc obstruction](results/obstruction.json) using rational arithmetic. It runs after decisions, with no feedback into fitting or stopping. [figures08.py](scripts/figures08.py) reads only saved tables.

## How the bounds work

**Score.** Let $a$, $b$ and $t$ be population means of $x$, $x^2$ and normalized tokens. Each group has eight responses. Sum the absolute differences between each untruncated reward and the other seven rewards' mean, then multiply by $7/32$ to obtain $x$. Divide the token sum over all responses by 98,304. The ranking score up to a constant is

$$
s = r \log(32\cdot 10^6 a/(7\cdot 98304 t)) + h a^2/b,
$$

where $r<0$ and $h>0$ are the frozen density and coverage slopes divided by their respective standard deviations. Every budget multiplies this by a positive factor. A candidate must exceed each rival's upper score with its own lower score by more than $10^{-12}$. Zero observed mass leaves a cell unconstrained. At census the full rule applies.

**All completions.** For $m$ unseen groups let $u$ be their sum of normalized masses. Cauchy's inequality and $x^2\le x$ give $u^2/m\le\sum x^2\le u$. Divide $[0,m]$ into 16 bins, bound numerator and denominator in each and take the outer extrema. This retains more of the dependence between density and coverage than the original rectangle. For the sequential rule, intersect each bin with the moment intervals before propagating to scores. An empty intersection for a cell prevents any further early decision on that path. The implementation uses double precision with a small margin, without formal floating-point verification.

**Anytime error.** The construction follows [Waudby-Smith and Ramdas, Theorem 3.2](https://proceedings.neurips.cc/paper/2020/file/e96c7de8f6390b1e6c71556e4e0a4959-Paper.pdf#page=7), with the ordinary previous sample mean as predictable center. For a bounded stream let $p$ be the conditional mean of the next draw, $H$ the predictable center, $v=\pm(X-H)$ and $\lambda=1/2$. The log series gives

$$
\log(1+\lambda v) \ge \lambda v - [-\log(1-\lambda)-\lambda]v^2
$$

since $|v|\le1$. Subtract $\mathbb E[\lambda v\mid\mathrm{past}]$ from the right side and exponentiate. The conditional expectation is at most one by $1+y\le e^y$. Thus the product across draws is a nonnegative supermartingale starting at one. Independent stratum permutations allow multiplying these factors within each balanced round. With $d$ ranks left out of $N$ and previous sum $S$, $p=(N\mu-S)/d$. Equal stratum sizes make the combined exponent linear in the average stratum mean. Invert both signs at the threshold $2K/0.05$ using Ville's inequality. Here $K=12$ marginal coordinates or $30$ including shifted paired differences. Union over the $2K$ channels once for all times. Shared ranks preserve uniform sampling of the fixed tuples and induce no independence requirement between channels. Inspecting prefixes in parallel is an offline simulation of stopping.

**Approximation.** At the fixed half-sample, the gradient $(r/a+2ha/b,-h(a/b)^2,-r/t)$ projects each group's three measurements to a scalar. Estimate each pair's variance from projected differences on matched ranks, or add the two variances for independent sampling. Apply the without-replacement factor $1-q/256$ and combine independent quartiles with squared weights $1/16$. Use the Student quantile at $1-0.05/12$ with 127 degrees of freedom or 31 within quartiles. This linearization has no exact coverage guarantee for the nonlinear score. Never stop early with it.
