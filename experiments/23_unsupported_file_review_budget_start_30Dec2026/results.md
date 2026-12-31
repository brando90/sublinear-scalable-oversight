# Experiment 23 · Review budget after extraction failure (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/23_unsupported_file_review_budget_start_30Dec2026/results.md>

**TLDR:** With 24 unsupported files and no clues elsewhere, 95% detection with no false alarms requires 23 inspections if one omission is hidden and 10 if five are hidden.

**Status:** COMPLETE (started 12-30-2026 17:39 CST)

**Last updated:** 12-30-2026 18:04 CST CST

| Phase | Status |
|---|---|
| Design | DONE |
| Exact enumeration | DONE |
| Lean proof | DONE |
| Illustration from final coverage | DONE |

The [plan](PREREG.md) landed at b22d4d0 before numerical or kernel checks. **H23b SUPPORTED, numerically checked.** The two exact methods agreed on 10,100/10,100 budgets. All 240/240 incidence matrices passed across 86,870 review and omission pairs. The [receipt](results/summary.json) records no invalid or skipped cases and zero discrepancy. This counts finite configurations, with no sampling uncertainty. **H23a SUPPORTED, Lean-checked under the incidence premises.** [All five public declarations](results/lean_check.json) passed on Lean 4.36.0. The four bounds use only propext and Quot.sound. The concrete witness uses neither. [All 168 declarations](results/root_check.txt) in the 15-module library passed through its root.

For 100 unsupported files and one hidden omission, both policies require 95 reviews. With five omissions they require 44 reviews allowing 5% clean rejection and 45 forbidding it. See the [proof and evidence](RESULTS_review.md) for the coupling assumption, analytical reduction and exact checks.

## Conditional illustration

With 24 unsupported files and no clues elsewhere, 95% detection with no false alarms requires 23 inspections if one omission is hidden and 10 if five are hidden. The auditor can recognize a defect perfectly when it is inspected. The count of unsupported files comes from [Experiment 22](../22_mathlib_statement_only_recovery_start_30Dec2026/results.md). The defect placements are hypothetical. These are minimum worst-case budgets in the model, with no sampling uncertainty. [Machine-readable values](results/illustration.json).

| Unsupported files H | Hidden omissions B | Allow 5% false alarms | Zero false alarms |
|---:|---:|---:|---:|
| 24 | 1 | 23 | 23 |
| 24 | 5 | 10 | 10 |
| 100 | 1 | 95 | 95 |
| 100 | 5 | 44 | 45 |

To recompute the illustration, run `python3 experiments/23_unsupported_file_review_budget_start_30Dec2026/scripts/verify_review.py --coverage experiments/22_mathlib_statement_only_recovery_start_30Dec2026/results/census/summary.json` from the repository root. Both decisions were fixed before testing, with no significance testing. All checks used local CPU, no model inference and $0.00 paid spend.

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] With 24 unsupported files and no clues elsewhere, 95% detection with no false alarms requires 23 inspections if one omission is hidden and 10 if five are hidden.
