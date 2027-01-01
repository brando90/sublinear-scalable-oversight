# Papers, LaTeX and research notes

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/paper_latex_and_notes/README.md>

As of 12-30-2026, the [8-page ICML 2027 manuscript](icml2027_paper/main.pdf) ([preprint](icml2027_paper/main_arxiv.pdf), [verifier](icml2027_paper/verify_paper.py)) covers Experiments 01–28 and all 16 Lean 4.36.0 modules (171 verified declarations via [check_theorems_17.py](exp17_integration_27Dec2026/check_theorems_17.py)). The [technical report](mega_tech_report/mega_tech_report.pdf) adds the offline interface checks for Study 29 and the retrospective timing analysis for Study 30 as of 01-01-2027. Earlier 01–09 edition records remain preserved in [exp09_integration_20Dec2026/](exp09_integration_20Dec2026/STATUS.md).

The [frozen judge replay](../experiments/09_real_defect_judge_dt_and_dependency_aware_rare_defect_audit_start_20Dec2026/results.md) found that no judge passed all five folds at 36 draws. The cutoff fit held out tasks, but the budget used pooled Argon rates from the same panel. One panel cannot establish judge scaling. In the single-name counterfactual, grouping reduced expected reads without changing linear growth. A deterministic grouped scan was cheaper than either pointer or group sampling with replacement.

Uniform search stayed linear for one hidden defect. In the [Anarres allocation study](../experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/results.md), low observed regret was easier to achieve than a certificate. The [scaling study](../experiments/07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026/results.md) separates query counts from dependency reads. The [mixture study](../experiments/08_anarres_composition_transfer_diagnosis_and_cheaper_certification_start_14Dec2026/results.md) found no successful transfer or half-cost certificate. Generalization to new training runs remains unestablished.

On 12-30-2026, [native verification](../experiments/24_native_verina_omissions_start_30Dec2026/results.md) certified 32/50 omissions. A [replay](../experiments/26_shared_import_native_replay_start_30Dec2026/results.md) reached 40/50 on the same tasks. Given the reference and a known deletion, a [finite search](../experiments/27_global_conjunct_search_start_30Dec2026/results.md) timed out before any universal certificate finished and [a partitioned replay](../experiments/28_partitioned_search_replay_start_30Dec2026/results.md) certified 11/34, with all eight unfinished tasks counted as misses. See the [review and timing record](icml2027_paper/qa_logs/wave4_light_qa_12-30-2026.md). [The cost analysis](../experiments/25_mixed_review_budget_start_30Dec2026/results.md) assumes a known partition and perfect recognition within each group.

## Reproduction

Run from the repository root. The measured environment used Python 3.11.6, NumPy 2.2.6, SciPy 1.16.3, Matplotlib 3.10.7, pytest 9.0.3 and the [pinned Lean toolchain](../lean/lean-toolchain). These checks build the [root module](../lean/SublinearOversight.lean) across all 16 modules through `UnsupportedReview` and `MixedReview`. The [Lean checker](exp17_integration_27Dec2026/check_theorems_17.py) resolves all 171 declarations through the root and verifies standard axioms only.

```bash
(cd lean && lake build)
python3 paper_latex_and_notes/exp17_integration_27Dec2026/check_theorems_17.py
python3 -m pytest -q
python3 experiments/22_mathlib_statement_only_recovery_start_30Dec2026/scripts/verify_numbers.py
python3 experiments/23_unsupported_file_review_budget_start_30Dec2026/scripts/verify_review.py --coverage experiments/22_mathlib_statement_only_recovery_start_30Dec2026/results/census/summary.json
python3 experiments/24_native_verina_omissions_start_30Dec2026/scripts/verify_numbers.py
python3 experiments/25_mixed_review_budget_start_30Dec2026/scripts/verify_numbers.py
python3 experiments/26_shared_import_native_replay_start_30Dec2026/scripts/verify_replay.py
python3 experiments/27_global_conjunct_search_start_30Dec2026/scripts/verify_search.py
python3 experiments/28_partitioned_search_replay_start_30Dec2026/scripts/verify_partition.py
(cd paper_latex_and_notes/icml2027_paper && pdflatex -interaction=nonstopmode main.tex && bibtex main && pdflatex -interaction=nonstopmode main.tex && pdflatex -interaction=nonstopmode main.tex)
(cd paper_latex_and_notes/icml2027_paper && pdflatex -interaction=nonstopmode main_arxiv.tex && bibtex main_arxiv && pdflatex -interaction=nonstopmode main_arxiv.tex && pdflatex -interaction=nonstopmode main_arxiv.tex)
python3 paper_latex_and_notes/icml2027_paper/verify_paper.py
cmp -s AGENTS.md CLAUDE.md
git diff --check
```

### Native extraction and direct review

The [full-file extractor](../experiments/21_mathlib_contract_extraction_start_30Dec2026/RESULTS_extraction.md) and [header recovery](../experiments/22_mathlib_statement_only_recovery_start_30Dec2026/RESULTS_headers.md) use the external packet's Lean 4.22.0 and Mathlib checkout. The receipt verifier above works offline. Pass `--ttj PATH` to also check the pinned external inputs. Compiler timeouts can change on other machines. The [review bound](../experiments/23_unsupported_file_review_budget_start_30Dec2026/RESULTS_review.md) uses the library's Lean 4.36.0. Recompute its arithmetic by running `python3 experiments/23_unsupported_file_review_budget_start_30Dec2026/scripts/verify_review.py` and its conditional illustration by adding `--coverage experiments/22_mathlib_statement_only_recovery_start_30Dec2026/results/census/summary.json`.

The new studies support offline receipt checks. For source reconstruction, see [VERINA setup](../experiments/24_native_verina_omissions_start_30Dec2026/README.md#reproduction), [shared imports](../experiments/26_shared_import_native_replay_start_30Dec2026/README.md) and [search](../experiments/27_global_conjunct_search_start_30Dec2026/README.md). These checks use Lean and Mathlib 4.18.0. The theorem library including [MixedReview](../lean/SublinearOversight/MixedReview.lean) uses Lean 4.36.0. Keep those toolchains separate.

When compiling LaTeX out of tree, set `PAPER_LOG_ROOT` to a directory containing `main/main.log` and `main_arxiv/main_arxiv.log`. The verifier reads those final-pass logs and the two PDFs in the paper directory.

### Full numerical replay

For Experiments 01–08 the [replay script](completion_pass_20Dec2026/replay.sh) contains the exact commands for each study. It reads commit [526da3a](https://github.com/brando90/sublinear-scalable-oversight/commit/526da3a) into a new directory under the completion logs, verifies the inputs, runs the eight local studies in order and checks both regeneration and byte equality. It leaves the live experiment directories untouched. The archived course manifest records the original retrieval. The replay uses local data and skips the network fetch, live grading and training.

* Studies 02 and 05 need the nine frozen files identified in [judge provenance](../experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results/input_provenance.json). Studies 03, 04 and 07 need the [VeriBench trees](../experiments/03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/results/input_provenance.json) and [Python task files](../experiments/04_delegated_spec_witness_amplification_start_14Dec2026/results/exp04_spec_witness_results.json). The historical runners use absolute paths under `/Users/brandomiranda`. Exact replay requires that layout and the original file contents.
* Studies 06 and 08 require a read-only [Anarres checkout](https://github.com/anarres-organization/anarres/tree/67e10457d40edca9efaaf5673f31fb3a83523ce0). Set `ANARRES_ROOT` if it is outside `$HOME/anarres-readonly`. Study 06 also uses earlier local receipts. Study 07 checks the frozen statement trees. The [replay output](completion_pass_20Dec2026/logs/replay.txt) records the commands and individual file comparisons.

```bash
bash paper_latex_and_notes/completion_pass_20Dec2026/replay.sh
```

For Experiment 09 the [isolated replay](exp09_integration_20Dec2026/replay09.sh) needs those nine Study 02 sources and the frozen VeriBench trees, including the five participant files in `human_labels`. Set `VERIBENCH_DATASET` if the dataset is outside `$HOME/veribench/veribench_dataset`. It runs the archived scripts in a fresh local directory, then compares [six data files and the original figure](exp09_integration_20Dec2026/logs/replay_verified.txt) byte for byte with [a6226a5](https://github.com/brando90/sublinear-scalable-oversight/tree/a6226a5).

```bash
bash paper_latex_and_notes/exp09_integration_20Dec2026/replay09.sh
```

### Rebuild the technical report

To rebuild the current combined technical report ([mega_tech_report.pdf](mega_tech_report/mega_tech_report.pdf)) from committed tables and experiment fragments:

```bash
(cd paper_latex_and_notes/mega_tech_report && pdflatex -interaction=nonstopmode mega_tech_report.tex && pdflatex -interaction=nonstopmode mega_tech_report.tex)
```

The current source manifest is checked from the repository root with `shasum -a 256 -c paper_latex_and_notes/mega_tech_report/source_sha256.txt`. The historical 9-study checksum manifest and `exp09_integration_20Dec2026/check_report.py` target commit `a6226a5` before Lean Modules 10–13 were imported through `lean/SublinearOversight.lean`; for full current Lean verification use `python3 paper_latex_and_notes/exp17_integration_27Dec2026/check_theorems_17.py` above.

## Earlier records

- [Eight-study report and sources at 092edec](https://github.com/brando90/sublinear-scalable-oversight/tree/092edec/paper_latex_and_notes/mega_tech_report) and [01–08 evidence ledger](completion_pass_20Dec2026/number_audit.md) preserve the earlier 12-20-2026 edition.
- [Six-study report and sources at b3fecef](https://github.com/brando90/sublinear-scalable-oversight/tree/b3fecef/paper_latex_and_notes/mega_tech_report) preserve the 12-14-2026 edition. Use the current audit for corrections.
- [Five-study synthesis](sublinear_spec_oversight_report.md) records the initial 42 Lean checks and draft outline as of 12-14-2026.
- [Rubinfeld course map](rubinfeld_sublinear_oversight_map.md) links ten algorithm families to sampling, dependency costs and assumption failures.
- [Waingarten UPenn CIS 6770 map](waingarten_cis6770_sublinear_llm_map.md) contrasts testing the LLM itself against auditing external formal specification corpora and motivates Lean Module 14 (`TolerantAudit`) + Experiment 20.
