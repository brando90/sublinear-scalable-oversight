# Experiment 07 • Query scaling • 12-14-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026/README.md>

**TLDR:** The midpoint rule needed 36 queries at a fixed 30% defect fraction under the simulated judge model. Finding one hidden defect required linear work even with four-way pointer checks.

As of 12-14-2026 14:47 PST. The [protocol](PROTOCOL.md) sets a 95% detection target, a 5% false-alarm ceiling and an upper confidence limit below 0.5 on the scaling exponent. [Results](results.md) · [Run status](STATUS.md).

## Reproduction

The experiment stays at this path for the project-wide test suite and links to its Lean module. Run from the repository root. Use the recorded Python 3.11.6, NumPy 2.2.6, SciPy 1.16.3, Matplotlib 3.10.7 and pytest 9.0.3. The only external data dependency is a read-only copy of the two public VeriBench trees. Set `VERIBENCH_DATASET` to their parent directory or use Experiment 03's default. The runner checks both original SHA-256 digests, Experiment 04's subset digest and the previous study files before replay. A later checkout may have different bytes.

```sh
E=experiments/07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026
export VERIBENCH_DATASET="$HOME/veribench/veribench_dataset"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python3 "$E/scripts/run.py"
python3 "$E/scripts/plot.py"
python3 -m pytest -q experiments/0[1-7]*/tests
(cd lean && lake build && lake build SublinearOversight.Scaling)
```

The experiment-specific tests use the committed receipts, so they run without the external corpus. The default Lean library root does not import Scaling. The second build explicitly checks it. To reproduce the [axiom receipt](results/lean_check.json) with the project checker installed, run the following.

```sh
python3 ~/agents-config/skills/proof-lean-numeric/scripts/lean_check.py \
  --project lean --file SublinearOversight/Scaling.lean \
  --decl SublinearOversight.midpoint_budget_95 \
  --decl SublinearOversight.single_defect_95 \
  --decl SublinearOversight.witness_midpoint_95 \
  --decl SublinearOversight.witness_single_95
```

## Reading the evidence

* [fleets.py](scripts/fleets.py) parses the frozen files and samples occurrence IDs. [Input provenance](results/input_provenance.json) records the original file digests and the ordered unit digest. [Fleet data](results/fleets.json) include SHA-256 of little-endian 32-bit IDs and the byte mask, exposed pointer starts and mean definition counts.
* [scaling.py](scripts/scaling.py) selects budgets, resamples validation ranks, evaluates test decisions and fits exponents. [run.py](scripts/run.py) separates the phases. [budgets.csv](results/budgets.csv) stores validation and test counts per 10,000. Target 9500 selects the minimum and 9600 the margin budget. The passes column applies 9500/500 to the test counts in either case. The model_q95 column is the numerical model minimum. The dependency rules reuse A. The detection_ci and alarm_ci columns are Wilson intervals on the probability scale.
* [fits.json](results/fits.json) orders sizes from 100 to one million. Local intervals run between consecutive sizes. [real_sizes.csv](results/real_sizes.csv) holds the 50 files followed by the full corpus. [File averages](results/file_averages.json) use equal file weights. [Noisy single-defect counts](results/noisy_single.json) list detection first, false alarms second.
* [plot.py](scripts/plot.py) uses only the fitted validation results to draw the [figure](figures/scaling.png). [Tests](tests/test_exp07_scaling.py) include exact small binomial sums, simulation replay and the verified Lean receipt. No training, remote compute or paid model calls enter the experiment.
