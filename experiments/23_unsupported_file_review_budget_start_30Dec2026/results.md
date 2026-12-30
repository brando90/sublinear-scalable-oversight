# Experiment 23 · Review budget after extraction failure (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/23_unsupported_file_review_budget_start_30Dec2026/results.md>

**Status:** RUNNING (started 12-30-2026 17:39 CST)

**Last updated:** 12-30-2026 17:42 CST

| Phase | Status |
|---|---|
| Design | DONE |
| Exact enumeration | DONE |
| Lean proof | DONE |
| Illustration from final coverage | PENDING |

The [plan](PREREG.md) landed at b22d4d0 before numerical or kernel checks. **H23b SUPPORTED, numerically checked.** The two exact methods agreed on 10,100/10,100 budgets. All 240/240 incidence matrices passed across 86,870 review and omission pairs. The [receipt](results/summary.json) records no invalid or skipped cases and zero discrepancy. This counts finite configurations, with no sampling uncertainty. **H23a SUPPORTED, Lean-checked under the incidence premises.** [All five public declarations](results/lean_check.json) passed on Lean 4.36.0. The four bounds use only propext and Quot.sound. The concrete witness uses neither. [All 168 declarations](results/root_check.txt) in the 15-module library passed through its root.

For 100 unsupported files and one hidden omission, both policies require 95 reviews. With five omissions they require 44 reviews allowing 5% clean rejection and 45 forbidding it. See the [proof and evidence](RESULTS_review.md) for the coupling assumption, analytical reduction and exact checks.

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] The proof and exact checks passed. The illustration awaits the final count of unsupported files.
