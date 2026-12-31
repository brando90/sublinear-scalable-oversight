# The cost of mixing automatic and direct inspections · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/25_mixed_review_budget_start_30Dec2026/results.md>

**Status:** RUNNING (started 12-30-2026 22:18 PST)

**Last updated:** 12-30-2026 22:35 PST

| Phase | Status | Evidence |
|---|---|---|
| Design | DONE | [Plan](PREREG.md) |
| Eight unsupported files | DONE | 150/150 exact cost checks. At ten times the cost, mixing saves on 15/50 omission counts. |
| 18 first-pass misses | DONE | 150/150 additional exact checks, 21/50 improvements at ten times the cost. |
| Lean check | PENDING | Numerical certificates passed. |

The independent product check rejected a proposed lower bound at H = 8, K = 1 and cost ratio five. At budget 79, the original search wrongly discarded the affordable pair (42, 7) while keeping (42, 0). The corrected search retains the last point on this plateau. It gives 79 for mixed review and 80 for fixed quotas. Both directions of the enumeration agree in 3,696 small cells covering 165,688 subset pairs.

**TLDR-end:** [sublinear-scalable-oversight: Wave 4] As of 12-30-2026 22:35 PST, all 300 cells passed the numerical checks.
