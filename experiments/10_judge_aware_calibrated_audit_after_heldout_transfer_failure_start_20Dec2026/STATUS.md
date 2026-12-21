# Experiment 10 status · 12-20-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/10_judge_aware_calibrated_audit_after_heldout_transfer_failure_start_20Dec2026/STATUS.md>

**Complete as of 12-20-2026.** Started 16:22:00, final checks ended 16:41:16 America/Los_Angeles, about 19 minutes against an estimate of 25 ± 10. Assigned to personal-codex via codexd, 84% weekly remaining in the 16:00 picker reading. Local CPU, $0.00 paid spend, no new judge inference. The local command transcript is `logs/codexd_exp10.log`. It stays out of Git along with the launcher's prompt, start marker and local isolated Git index. [Replay log](logs/run.txt) · [Results](results.md)

## What ran

- [Protocol c95d083](https://github.com/brando90/sublinear-scalable-oversight/commit/c95d08368040a4c769f1e0d6137783373bb1de4e) verified on origin/main before measurement and unchanged since. Fourteen hashes matched. The [first results and Lean module](https://github.com/brando90/sublinear-scalable-oversight/commit/ff6bbc9cc80f36c15f86ded86a07e6e537596109) landed before review. To preserve concurrent paper edits, that push used a separate local index for pull --rebase against the freshly fetched origin/main commit. No other worker's files were staged.
- The training-only selector missed the reversed fold. The three deferred choices failed the clean census budget. Supplementary intervals for descriptive averages were added after measurement. They condition on fixed fitted settings and do not change any choice or verdict.
- [One light Claude review](logs/light_qa_claude.txt), **1 model, 1 stage**, 16:33:41–16:38:28. Personal Claude subscription, personal-claude (47% weekly remaining per assignment), claude-sonnet-5-5. Used the requested clauded expansion from the repository root with provider keys unset. Exit 0. The reviewer's empty-log observation was made while its redirected output was still being produced. No repeat review.

## Review resolutions

- Distinguished point accuracy from joint success and reported the lack of a training error margin, sparse and zero bootstrap cells, known fold 1 exposure at design time and conditional nature of the intervals. Kept the preregistered search and gates fixed.
- Added generated accuracy and separate human and judge cost columns, both census budgets to the figure, equal-weight cost assumptions and an analytical sensitivity comparison. Reported favorable gap movement in fold 2, majority comparisons in both classes and the sample-size limitation of the class screen.
- Explained why the conditional Lean counting bound cannot certify these decisions. The witness illustrates the hypotheses. The numerical test now checks a grid of independently fixed error allowances.
- Verified all 15 historical thresholds and both mixtures and alarms against 09. Astra's 1/5 at 30% becomes 0/5 when both mixtures are required. Added deterministic checks of the historical replay and report table. The recalculation left all original per-fold data, choices and targeting counts unchanged.

## Verification and resume

[Prior suites](logs/pytest_01_09.txt) passed 85/85, [Experiment 10](logs/pytest_10.txt) passed 10/10 and the [combined run](logs/pytest_final.txt) passed 95/95. The [default and explicit builds](logs/builds.txt) passed, with [eight declarations checked](results/lean_check.json) and [1,000 exact seeded cases](logs/numeric.txt). Rerunning the analysis and figure reproduced the generated files byte for byte. No job remains active. To reproduce, use the [commands in README](README.md) on the frozen input paths. The single review is complete.
