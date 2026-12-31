# Experiment 21 checkpoint (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/21_mathlib_contract_extraction_start_30Dec2026/CKPT_extraction.md>

Created: 12-30-2026 17:08 CST
Last updated: 12-30-2026 18:01 CST

## Goal
Reconstruct contracts from original Mathlib statements and check witness type portability.
## What ran
Inspected input provenance, Wave 2 and Experiment 20 at 3a83746. Codex owns the run and mail. Local CPU only for the cached 4.22.0 packet. No cluster jobs, no paid budget.
Published the plan at ceebcfd. Controls and the first six rows ran locally. Four concurrent workers received very little CPU time. Resumed serially at item007, retaining all six completed outcomes and cached modules.
## Results
Controls passed. First six original files gave two passes and four timeouts. All six rows are fixed.
## Stuck / blocked
Nothing.
## Next steps
Inspect `tail -2 experiments/21_mathlib_contract_extraction_start_30Dec2026/results/census/extraction.jsonl`. Let the single worker finish, then verify all rows.
## Brando to-do
None.
## Log
12-30-2026 17:08 CST -- Recorded the pre-run plan.
12-30-2026 17:16 CST -- Controls passed. Reduced concurrency after four 120-second timeouts. Single writer, $0.00 spent.
12-30-2026 17:36 CST -- The full-file check passed on 25 of the first 50 originals. In 23 of those, unfolding local definitions revealed additional links.
12-30-2026 18:01 CST -- Full-file reconstruction passed on 60/100 originals. Unfolding added links in 56/100. Separately, 12/26 exports passed. Candidate checks are running.
