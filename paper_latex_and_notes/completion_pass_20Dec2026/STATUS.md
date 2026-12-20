# Paper and reproducibility pass • 12-20-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/paper_latex_and_notes/completion_pass_20Dec2026/STATUS.md>

As of 12-20-2026, the [12-page report](../mega_tech_report/mega_tech_report.pdf) incorporates Experiments 01–08, with an [evidence ledger](number_audit.md), three figures drawn from archived data, two updated READMEs and a correction to the earlier synthesis. The [prior six-study edition](https://github.com/brando90/sublinear-scalable-oversight/tree/b3fecef/paper_latex_and_notes/mega_tech_report) remains available. No experiment files or individual Lean modules were edited in this pass.

## Verification

- **Replay.** [All eight scripts](replay.sh) ran on a local processor in a fresh archive of 526da3a using the pinned external files. All [39 regenerated outputs](logs/replay.txt) matched byte for byte. This replays numerical studies and plots. The course-file counts come from the original retrieval manifest. No live grading, training or paid API calls. Spend $0.00.
- **Lean.** [d1cf411](https://github.com/brando90/sublinear-scalable-oversight/commit/d1cf411) added only Scaling and PairedCertify to the root. The [initial](logs/lake_initial.txt) and [final builds](logs/lake.txt) passed. [All 53 declarations](logs/lean_axioms.txt) imported with exactly the recorded axiom sets under Lean 4.36.0. The post-review check reproduced the same output.
- **Tests.** [68 passed before review](logs/pytest_initial.txt) and [68 passed after review](logs/pytest_01_08.txt) for 01–08. The broader wildcard command went from [81](logs/pytest_pre_review.txt) to [85 passing tests](logs/pytest.txt) as the concurrent study added tests. This edition excludes that study's outcomes.
- **Publication checks.** The [fragment order](logs/order.txt) follows the first measured commits. [PDF checks and page hashes](logs/pdf.txt) record the final latexmk and pdfLaTeX build, with no unresolved citations, references, missing glyphs or box warnings. All pages were rendered with pdftoppm and inspected. Five changed after review and were inspected again. [Offline checks](logs/report_checks.txt) cover the 119 source hashes, table and figure inputs, the 14 named theorem citations, and local links. External citations are checked against archived records. The project instruction mirrors agree and Git whitespace checks passed.
- **Scope.** The shared rules checkout diverged and could not fast-forward. The fetched rules were consulted separately. The prescribed publication paths exclude changes to shared state, experiment records and other repositories. No notifications were sent.

## Light QA

**1 model, 1 stage.** Claude Code ran once from the project root on the signed-in personal Max subscription from 09:24:13 to 09:30:26 Pacific on 12-20-2026 and exited 0. The backend model was not separately attested. The [review transcript](logs/light_qa_claude.txt) omits passages about the concurrent study. The original is preserved locally as `logs/light_qa_claude_original.log`.

The review confirmed the reported values and Lean names. We added the fixed-HL tie to the opening, clarified the pooled false-acceptance reference, added negative cases to the README, and reported both the raw coverage failures and the quartile abstention. The report now links to the updated Lean root. The earlier five-study synthesis carries a correction and a link to its original edition.

The [audit](number_audit.md) reconciles the other findings. The two single-defect draw counts use different designs. The rounded integer covariance example differs from the measured correlation. The numerical grid can execute two checks per requested cell. The historical records retain their original wording. The untracked targets raised in review are included with this edition. A second model review was outside the requested scope.

[Reproduction guide](../README.md#reproduction) · [Report checker](check_report.py) · [Lean checker](check_lean.py)
