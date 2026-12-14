# Allocation audit checkpoint • 12-14-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/CKPT_anarres.md>

**TLDR:** Replay and formal bound verified.

Created: 12-14-2026 13:13 PST
Last updated: 12-14-2026 13:32 PST

## Goal
Check sublinear access to the Anarres allocation contract.
## What ran
Two audit streams, whole-environment enumeration, Vero coverage, Lean and 27 tests.
## Results
At 48 groups per cell 9,840/10,000 passed (95% exact interval 98.13–98.64%). Certification first passed at 254.
## Stuck / blocked
Nothing.
## Next steps
Complete. [Status and reproduction](STATUS.md) include the review outcome.
## Brando to-do
None.
## Log
12-14-2026 13:13 PST -- Source pinned and protocol specified.
12-14-2026 13:14 PST -- Published pre-registration 90a2d70.
12-14-2026 13:15 PST -- Both 10,000-panel streams completed.
12-14-2026 13:16 PST -- Lean checked four declarations.
12-14-2026 13:17 PST -- All 24 tests passed.
12-14-2026 13:20 PST -- Verified the linked Google Doc and viewer access.
12-14-2026 13:21 PST -- Published initial results ea44eac and began the single Gemini review.
12-14-2026 13:29 PST -- Received four findings from agy.
12-14-2026 13:30 PST -- Corrected all four, verified identical curves and passed 27 tests.
12-14-2026 13:32 PST -- Verified report inputs, pre-registration, final tests and Lean build.
