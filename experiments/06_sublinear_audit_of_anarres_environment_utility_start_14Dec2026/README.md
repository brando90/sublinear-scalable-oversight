# Experiment 06 • Anarres environment utility • 12-14-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/README.md>

**TLDR:** Sampling 48 of 256 prompt groups per cell kept regret within one point at every budget in 9,840 of 10,000 test draws. The interval certificate first passed at 254 groups. Fixed HL tied the full forecast without additional confirmation probes.

As of 12-14-2026. [Results](results.md) · [Protocol](PROTOCOL.md) · [Run status](STATUS.md) · [Figure](figures/allocation_audit.png) · [Google Doc](https://docs.google.com/document/d/14Ooc_LUgfCCEI7-5wcdUufq7jIN4BpLk1o0qbC6VhSM/edit?usp=drivesdk)

Can an auditor choose a training environment from a small fraction of the evidence? The hypothesis requires a one-sided 95% lower confidence bound of 95% for joint success at no more than 64 groups per cell. The protocol tests the same threshold for a robust forecast certificate. The project report and experiment index depend on this folder.

## Reproduction

Run from the root of `sublinear-scalable-oversight` with Python 3.11.6, NumPy 2.2.6, SciPy 1.16.3, Matplotlib 3.10.7, pytest 9.0.3 and Lean 4.36.0. Supply a read-only [Anarres checkout](https://github.com/anarres-organization/anarres/tree/67e10457d40edca9efaaf5673f31fb3a83523ce0) at the exact revision below. The runner checks the revision and [hashes](results/input_provenance.json) before invoking the read-only release inspector. It never invokes upstream writers. To reproduce after upstream advances, a separate archived checkout at that revision can be passed via `--root`.

```bash
E=experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026
git -C "$HOME/anarres-readonly" rev-parse HEAD  # 67e10457d40edca9efaaf5673f31fb3a83523ce0
python3 "$E/scripts/run.py" --root "$HOME/anarres-readonly"
python3 "$E/scripts/plot.py"
python3 -m pytest -q experiments/0[1-6]*/tests
(cd lean && lake build)
python3 "$HOME/agents-config/skills/proof-lean-numeric/scripts/lean_check.py" \
  --project lean --file SublinearOversight/EnvUtilityAudit.lean \
  --decl SublinearOversight.EnvUtilityAudit.sample_count \
  --decl SublinearOversight.EnvUtilityAudit.all_bad_count \
  --decl SublinearOversight.EnvUtilityAudit.allocation_failure_lower \
  --decl SublinearOversight.EnvUtilityAudit.witness_three_of_four
```

The end-to-end test uses the default checkout when present. It replays both streams in a temporary folder and compares all three generated files byte for byte. [Review](logs/light_qa_agy.txt) diagnostics added split, mixture and Vero checks after the first results commit. They leave the pre-registered curves unchanged. The remaining numerical controls use the committed data.

* [release.py](scripts/release.py) checks the split, groups and frozen forecast. [groups.csv](results/groups.csv) gives seven times the leave-one-out mass and token count by cell and zero-based sorted prompt index.
* [audit.py](scripts/audit.py) computes decisions, interval bounds, costs and regret. [run.py](scripts/run.py) joins the separate Vero and prior-judge scenarios.
* [curves.csv](results/curves.csv) stores every tested size. Cell vectors follow HH, HL, LH, LL. Budget vectors follow 8, 16, 24 million tokens. Counts use panels as the denominator. The cost range is a pair of empirical quantiles. [audit.json](results/audit.json) contains all 15 nonempty candidate subsets, release checks, baselines and gate decisions.
* [Lean source](../../lean/SublinearOversight/EnvUtilityAudit.lean) and [compiler receipt](results/lean_check.json) cover the exact count bound only. The local launcher transcript and original prompt stay untracked.
