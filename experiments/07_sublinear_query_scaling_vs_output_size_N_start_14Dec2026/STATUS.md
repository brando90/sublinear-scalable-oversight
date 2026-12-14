# Experiment 07 • Run status • 12-14-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026/STATUS.md>

**TLDR:** Experiment 07 is complete. The simulation, four Lean declarations and all 50 tests for Experiments 01–07 passed their execution checks. Six of 25 primary validation budgets missed a test target. The single Gemini review is complete and fixes are verified.

## Run record

As of 12-14-2026 14:47 PST. All times use America/Los_Angeles.

| Item | Details |
|---|---|
| Start and end of experiment checks | 12-14-2026 14:26:55 to 14:47:42 PST |
| Worker | Assigned personal-codex via codexd. The launcher header records gpt-6.3-astra, ultra effort, danger-full-access and approval never. Account assignment comes from the dispatch instructions. |
| Transcript | Local only at `experiments/07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026/logs/codexd_exp07.log` |
| Protocol | [899d7d1](https://github.com/brando90/sublinear-scalable-oversight/commit/899d7d1afe45223baa5919488986eeb42cf2eaf1) reached origin/main before measurement. No protocol edits. |
| Inputs and compute | [Provenance and software versions](results/input_provenance.json). Local arm64 CPU, no live inference for the experiment, $0.00 paid API spend. |
| Measurements | [Run log](logs/run.txt) and [results](results.md). Five synthetic fleet sizes, 50 files and the full gold corpus, 10,000 trials per condition and 2,000 bootstrap draws per fit. |
| Verification | [50 passed for 01–07](logs/pytest_01_07.txt). [68 passed for the wildcard command](logs/pytest.txt), including the sibling tests present at the time. [Both Lake builds](logs/lake.txt) and [all four axiom checks](results/lean_check.json) passed. |

## Light review

**1 model, 1 stage.** [Gemini via agy](logs/light_qa_agy.txt) ran from 14:37:12 to 14:45:42 PST, exit 0. Requested model `gemini-4-neon-xhigh`, backend not independently attested. No other model review. The raw transcript refers to the pre-fix local line numbers.

* Corrected the dense test miss count and the final local interval rounding. Marked the uncached fit's 2.30-fold error and local slopes on the figure and in the report. Explained the other finite-fleet and discrete-budget effects. Retained all pre-registered gates.
* Added version metadata, a common normal quantile and pointer handling for fewer than four slots. The plot uses the unrounded exponent. Tests now check all earlier dense budgets, rare-event predecessors, short lists and residuals.
* Replayed the simulation and reran the tests and Lean checks. The two CSV files, fits and noisy single-defect receipt matched their pre-review SHA-256 digests. No new validation or test streams were selected.
* The separate home instruction checkout could not fast-forward with concurrent edits. Its local documentation checker flagged two missing round-robin entries. Both are present on its fetched origin/main. That checkout was left intact. Project instruction mirrors match.

## Resume

No work is queued. To reproduce from the repository root, follow the [commands](README.md#reproduction) with the frozen external inputs. Run `python3 -m pytest -q experiments/0*/tests` for the expanded tree. Compare the saved hashes and results before interpreting any difference. The requested single review has already run.
