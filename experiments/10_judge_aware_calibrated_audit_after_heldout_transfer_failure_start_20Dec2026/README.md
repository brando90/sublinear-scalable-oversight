# Experiment 10 · Judge-aware specification audits · 12-20-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/10_judge_aware_calibrated_audit_after_heldout_transfer_failure_start_20Dec2026/README.md>

**TLDR** · As of 12-20-2026, none of the calibrated policies passed. The selective rule chose to decide on the only fold with a reversed signal. [Results and uncertainty](results.md) · [Status](STATUS.md) · [Frozen protocol](PROTOCOL.md)

## Question and decision

Can training tasks identify a cheap, reliable judge or warn when to abstain? We predicted at least one calibrated rule could make some decisions while meeting both mixtures' targets on each decided fold. Require at least 95% detection, at most 5% false alarms and 5% balanced error, with fewer reads than a full pass on both mixed and clean lists. The selective rule also needs to defer every nonpositive gap and retain a positive one to pass the separate targeting test.

## Replay from the repository root

Use the read-only paths in the [02 manifest](../02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results/input_provenance.json) plus the VeriBench dataset at `~/veribench/veribench_dataset` or `VERIBENCH_DATASET`. The [09 receipt](../09_real_defect_judge_dt_and_dependency_aware_rare_defect_audit_start_20Dec2026/results/inputs.json) pins the fourteen hashes. No network or judge inference is needed for the analysis. The Lean and optional numerical receipts use the local agents-config proof-lean-numeric scripts. The observed environment is recorded in [inputs.json](results/inputs.json).

```bash
E=experiments/10_judge_aware_calibrated_audit_after_heldout_transfer_failure_start_20Dec2026
export PYTHONDONTWRITEBYTECODE=1 PYTEST_ADDOPTS='-p no:cacheprovider'
python3 "$E/scripts/run.py"
python3 "$E/scripts/figure.py"
bash "$E/scripts/lean.sh"
python3 "$E/tests/test_judge_aware_lean.py"
python3 -m pytest -q experiments/0*/tests
python3 -m pytest -q "$E/tests"
```

The [Lean module](../../lean/SublinearOversight/JudgeAwareAudit.lean) needs the explicit build in the script. It is outside the default import list.

## How to read the evidence

* [Intake](scripts/data.py) uses 09's rating and participant parsers without calling its writer. The three Trustworthy Theorem Judges Experiment 28 (TTJ28) h4 streams provide integer final scores. The upstream [preregistration](https://github.com/brando90/trustworthy-theorem-judges/blob/main/experiments/28_multi_family_distributional_judge_and_open_weight_lora_on_new_ratings_start_26Nov2026/PREREG.md) describes rater instructions plus four conventions with no rated task demonstrations. The [upstream results](https://github.com/brando90/trustworthy-theorem-judges/blob/main/experiments/28_multi_family_distributional_judge_and_open_weight_lora_on_new_ratings_start_26Nov2026/results.md) record Gemini 4 Argon via Antigravity, GPT-6 Astra high via Codex and Claude Opus 5.5 via Antigravity (165) or Claude Code (10). We use the stored parsed scores, without reconstructing prompts or claiming identical human and model exposure. For example, the three human votes 3, 4, 4 on 0_bisect_right__agent0 give 11/3. That file is excluded even though Argon's score 3 would flag it at the historical threshold.
* [Training](scripts/calibrate.py) uses four groups per fold. [Plans](results/plans.json) record each strict boundary and the training winner's subgroup checks before [evaluation](scripts/evaluate.py). Fixed 36-draw comparators are historical only. Selection searches the integer grid in the protocol. Each audit uses one file per draw, charging one read per judge even on a repeated file. The conditional 30% draw probability is 0.3 times low sensitivity plus 0.7 times the high flag rate.
* [Cells](results/cells.csv) contain each panel, outer fold and policy. The columns t, q, k are planned score threshold, draws and minimum flags. tp and fp count flags among low and high files. train_ marks training quantities, s and a denote those flag rates. The suffixes lo, hi and valid describe task-bootstrap endpoints and valid replicates. Abstention retains the plan and diagnostic counts, with operating rates blank. Undefined cells are blank. [Summary](results/summary.csv) gives fold means, denominators, wrong mass, accuracy counts, joint passes and separate judge and human read counts for each list. [Supplementary intervals](results/macro_intervals.csv) condition on all trained settings. [Equal-cost controls](results/equal_cost.csv) compare rejection using census and replacement at the same judge-set budget, plus each rule at a one-pass single-judge budget with the winner's census.
* [Differential tests](results/assumptions.csv) use file source and severity as proxies. The columns ending in independent give counterfactual majority rates under independent judges conditional on class. [Residuals](results/residuals.csv) give pairwise correlations after subtracting human file means. [Agreement](results/agreement.csv) gives descriptive score means (0–5), bias (judge minus human, −5 to 5), mean absolute error (0–5, smaller better), correlations and chance-corrected agreement (−1 to 1, higher better), and binary accuracy, precision, recall and area under the receiver operating characteristic curve using negative judge scores (0–1, higher better). These single-stream diagnostics describe the same fixed lists.
* [Raw checks](tests/test_exp10_raw.py) reread all scores and labels independently. [Design tests](tests/test_exp10_design.py) verify the chosen grid points with rational arithmetic, grouped resampling, abstention and finite-list costs. [Lean checks](tests/test_judge_aware_lean.py) exercise the two conditional implications.
