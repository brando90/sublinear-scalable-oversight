# Experiment 23 · Review budget after extraction failure (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/23_unsupported_file_review_budget_start_30Dec2026/results.md>

**Status:** RUNNING (started 12-30-2026 17:39 CST)

**Last updated:** 12-30-2026 17:41 CST

| Phase | Status |
|---|---|
| Design | DONE |
| Exact enumeration | DONE |
| Lean proof | IN PROGRESS |
| Illustration from final coverage | PENDING |

The [plan](PREREG.md) landed at b22d4d0 before numerical or kernel checks. **H23b SUPPORTED, numerically checked.** The two exact methods agreed on 10,100/10,100 budgets. All 240/240 incidence matrices passed across 86,870 review and omission pairs. The [receipt](results/summary.json) records no invalid or skipped cases and zero discrepancy. This counts finite configurations, with no sampling uncertainty. H23a awaits Lean verification.

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] Exact arithmetic passed. The proof and conditional illustration are pending.
