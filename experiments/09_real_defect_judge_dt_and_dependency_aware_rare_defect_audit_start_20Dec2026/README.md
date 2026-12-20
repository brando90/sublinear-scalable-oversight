# Experiment 09 • Real defect labels and dependency audits • 12-20-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/09_real_defect_judge_dt_and_dependency_aware_rare_defect_audit_start_20Dec2026/README.md>

**TLDR** • Do human-rated coverage failures behave like synthetic defects? Can local dependencies make a single failure cheap to find? We predicted flat cost for a fixed fraction and linear cost for one target. The [protocol](PROTOCOL.md) requires a slope interval entirely below 0.5 for sublinear growth and both 95% detection and ≤5% false alarms for judge transfer.

As of 12-20-2026. [Results and limitations](results.md) · [Run and review status](STATUS.md) · [Lean module](../../lean/SublinearOversight/RealDefectAudit.lean)

## Reproduction

Run from the repository root in the original local environment. The full data replay requires the nine files at the paths in [Experiment 02](../02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results/input_provenance.json), including both human rating files and three verdict streams. Use the frozen VeriBench dataset under ~/veribench/veribench_dataset or set VERIBENCH_DATASET. The Lean receipt script uses the local agents-config checker. No downloads, paid APIs or inference are part of the replay.

```bash
E=experiments/09_real_defect_judge_dt_and_dependency_aware_rare_defect_audit_start_20Dec2026
export PYTHONDONTWRITEBYTECODE=1
(cd "$E" && python3 -m scripts.run && python3 -m scripts.figure)
bash "$E/scripts/lean.sh"
python3 -m pytest -q experiments/0*/tests
```

- [Input checks and graph extraction](scripts/inputs.py) reuse the [Experiment 07 verifier](../07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026/scripts/fleets.py). The protocol, inputs and [version receipt](results/inputs.json) must agree. A rerun regenerates derived data in this folder. The figure needs only saved results.
- [Search](scripts/audit.py) calculates exact conditional probabilities in floating point. Each row of bootstrap weights resamples whole tasks. The same weights apply across sizes and methods in a comparison. [Judge replay](scripts/judges.py) uses rational cutoffs and evaluates binomial tails. [Tests](tests/test_exp09.py) check exact small cases and archived results.
- [Density](results/density.json) lists each family's low, high and middle counts in that order. [Name counts](results/name_counts.csv) use the file stem as the candidate key. [Scaling](results/scaling.json) gives each size, query and read series and both fits. Plain panels charge file checks only. Graph panels include dependency costs. The fan_shuffle control averages across all possible target slots.
- [Judge results](results/judges.json) order confusion counts as true positive, false negative, false positive, true negative. Each fold lists flags on high then low files. Error contrasts list error and denominator within each stratum. Additional binary diagnostics include precision, accuracy and Cohen's kappa. For two binary variables Pearson, Spearman with midranks and Kendall tau-b all reduce to the phi coefficient. Undefined resamples are counted through the reported number valid.

[Additional controls](scripts/controls.py) calculate full-pass costs, conditional permutation baselines and judge-specific budgets trained on the other four folds. They are post-review sensitivity checks and do not replace the frozen gates. The budget of 36 was originally derived from pooled Argon data. The raw review predates these revisions and the final commit. The required standalone Lean module is built explicitly by the script.

The human and judge data are historical. No answers were regenerated. The label is a rating of specification coverage. The graph is a file-local text approximation, with no guarantee of semantic linkage or a sound Lean elaboration. There is no assessment of proof quality.
