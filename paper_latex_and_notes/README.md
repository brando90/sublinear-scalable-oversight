# Papers, LaTeX and research notes

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/paper_latex_and_notes/README.md>

As of 12-20-2026, [Sublinear audits of specifications and training decisions](mega_tech_report/mega_tech_report.pdf) covers Experiments 01–08. The [LaTeX source](mega_tech_report/mega_tech_report.tex) links each study to its protocol, results, receipts and Lean statements. [Number audit](completion_pass_20Dec2026/number_audit.md) · [Run status and review](completion_pass_20Dec2026/STATUS.md) · [Source checksums](mega_tech_report/source_sha256.txt).

Uniform search stayed linear for one hidden defect. In the [Anarres allocation study](../experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/results.md), low observed regret was easier to achieve than a certificate. The [scaling study](../experiments/07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026/results.md) separates query counts from dependency reads. The [mixture study](../experiments/08_anarres_composition_transfer_diagnosis_and_cheaper_certification_start_14Dec2026/results.md) found no successful transfer or half-cost certificate. Generalization to new training runs remains unestablished.

## Reproduction

Run from the repository root. The measured environment used Python 3.11.6, NumPy 2.2.6, SciPy 1.16.3, Matplotlib 3.10.7, pytest 9.0.3 and the [pinned Lean toolchain](../lean/lean-toolchain). These checks build the [root module](../lean/SublinearOversight.lean), which now includes Scaling and PairedCertify. The last pytest command includes any newer 0-prefixed studies.

```bash
C=paper_latex_and_notes/completion_pass_20Dec2026
python3 -m pytest -q experiments/0[1-8]*/tests
(cd lean && lake build)
python3 "$C/check_lean.py"
python3 -m pytest -q experiments/0*/tests
cmp -s AGENTS.md CLAUDE.md
git diff --check
```

### Full numerical replay

The [replay script](completion_pass_20Dec2026/replay.sh) contains the exact commands for each study. It reads commit [526da3a](https://github.com/brando90/sublinear-scalable-oversight/commit/526da3a) into a new directory under the completion logs, verifies the inputs, runs the eight local studies in order and checks both regeneration and byte equality. It leaves the live experiment directories untouched. The archived course manifest records the original retrieval. The replay uses local data and skips the network fetch, live grading and training.

* Studies 02 and 05 need the nine frozen files identified in [judge provenance](../experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results/input_provenance.json). Studies 03, 04 and 07 need the [VeriBench trees](../experiments/03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/results/input_provenance.json) and [Python task files](../experiments/04_delegated_spec_witness_amplification_start_14Dec2026/results/exp04_spec_witness_results.json). The historical runners use absolute paths under `/Users/brandomiranda`. Exact replay requires that layout and the original file contents.
* Studies 06 and 08 require a read-only [Anarres checkout](https://github.com/anarres-organization/anarres/tree/67e10457d40edca9efaaf5673f31fb3a83523ce0). Set `ANARRES_ROOT` if it is outside `$HOME/anarres-readonly`. Study 06 also uses earlier local receipts. Study 07 checks the frozen statement trees. The [replay output](completion_pass_20Dec2026/logs/replay.txt) records the commands and individual file comparisons.

```bash
bash paper_latex_and_notes/completion_pass_20Dec2026/replay.sh
```

### Rebuild the report from committed tables

TeX Live 2024 with latexmk and pdfLaTeX, plus Poppler for rendering, suffices with the Python dependencies above. The three figures also ship as vector PDFs. The [offline checker](completion_pass_20Dec2026/check_report.py) verifies input hashes, chart data, decision thresholds, Lean citations and links against local records. The generated study list is committed. If changing fragment headers, regenerate it first with the [project builder](https://github.com/brando90/agents-config/blob/main/skills/mega-tech-report/scripts/build_mega_report.py) using `--check`, then `--date 12-20-2026 --no-compile` for this edition.

```bash
M=paper_latex_and_notes/mega_tech_report
shasum -a 256 -c "$M/source_sha256.txt"
python3 "$M/plots.py"
(cd "$M" && latexmk -pdf -interaction=nonstopmode -halt-on-error mega_tech_report.tex)
pdftoppm -png -r 78 "$M/mega_tech_report.pdf" "$M/page"
python3 paper_latex_and_notes/completion_pass_20Dec2026/check_report.py
```

## Earlier records

- [Six-study report and sources at b3fecef](https://github.com/brando90/sublinear-scalable-oversight/tree/b3fecef/paper_latex_and_notes/mega_tech_report) preserve the 12-14-2026 edition. Use the current audit for corrections.
- [Five-study synthesis](sublinear_spec_oversight_report.md) records the initial 42 Lean checks and draft outline as of 12-14-2026.
- [Rubinfeld course map](rubinfeld_sublinear_oversight_map.md) links ten algorithm families to sampling, dependency costs and assumption failures.
