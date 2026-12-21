# Experiment 09 report integration • 12-20-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/paper_latex_and_notes/exp09_integration_20Dec2026/STATUS.md>

**Complete as of 12-20-2026.** The [15-page report](../mega_tech_report/mega_tech_report.pdf) covers Experiments 01–09. The [new section](../mega_tech_report/results/09_real_defects.tex) on pages 12–14 gives the judge and fold tables, placement controls, dependency costs and conditional Lean bound. The opening, assumption registry, limitations, [project overview](../../README.md) and [reproduction guide](../README.md#reproduction) now distinguish pooled calibration from the task-fold test. The [previous edition](https://github.com/brando90/sublinear-scalable-oversight/tree/092edec/paper_latex_and_notes/mega_tech_report) remains available.

No judge passed all five folds at 36 draws. Only cutoff fitting excluded test tasks. One panel cannot establish scaling. Grouping lowered expected reads for a hypothetical missing name, but growth stayed linear on replicated lists and a full scan cost less than sampling with replacement.

## Verification

- **Inputs and numbers.** The [ledger](number_audit.md) extends the earlier audit. The [isolated CPU replay](logs/replay_verified.txt) reproduced all six Study 09 data files and the figure byte for byte. The [report checks](logs/report_checks.txt) verify 143 source files against a6226a5, recompute all 30 fold tails and check tables, figures, source dates, links and archived citations. No new judge inference or training. Paid API spend was $0.00.
- **Lean 4.36.0.** [a6226a5](https://github.com/brando90/sublinear-scalable-oversight/commit/a6226a5) added the RealDefectAudit import. The [initial](logs/lake_initial.txt) and [final](logs/lake.txt) default builds passed. The [earlier checker](logs/lean_01_08.txt) passed unchanged. The [extended check](logs/lean_axioms.txt) resolved all 17 cited names in Lean and matched all 64 archived axiom sets across eight modules. These comprise 62 theorems and witnesses plus two definitions. Both checks produced identical output before and after review.
- **Tests.** The requested pytest command passed all 85 tests [before](logs/pytest_initial.txt) and [after review](logs/pytest.txt). The project instruction mirrors match and Git whitespace checks passed.
- **Publication.** The [chronological list](logs/order.txt) uses the first measured commits in Pacific time. The [build script](build.sh) ran latexmk with pdfLaTeX, checked the final log and rendered every page with pdftoppm. No undefined citations, references, missing glyphs or box warnings. All 15 pages were visually inspected. Comparing the [pre-review](logs/pdf_before_qa.txt) and [final](logs/pdf.txt) hashes, pages 1 and 12–15 changed and were inspected again. The rendered pages 2–11 also match the prior report at 092edec.
- **Scope.** The shared configuration checkout had diverged, so the fetched rules were consulted without changing it. No changes to experiment records, other Lean modules, agent instructions or external documents. No notifications sent. Local build files, early diagnostic attempts and launcher transcripts remain outside the commit.

## Light QA

**1 model, 1 stage.** The requested Claude command ran once on the signed-in personal subscription. Claude Sonnet 5.5 completed the [review](logs/light_qa_claude.txt) with findings and [exited 0](logs/qa_run.txt). No second review.

- Figure 4B now marks a pass only when both targets hold. Its caption explains Astra’s fold 3 failure despite high detection. The README adds the dependent panels, the fold-size limitation, higher weighted costs and the saturated name proxy. The report limits the reversal to the four low files among 33 in fold 1 and qualifies the full-scan comparison by replacement sampling.
- The Study 04 receipt and Study 07 census confirm 6–89 statements per file. The [ledger](number_audit.md) documents why the report retains that range despite older prose. The Lean cost result is explicitly conditional on the list charges. The report checker distinguishes 14 earlier citations from the three additions.
- The review describes the then-empty output file and unpublished paths while this pass was in progress. This edition includes the review, status, scripts, figure, source and linked checks. The older project status in AGENTS.md and CLAUDE.md is outside this pass's edit scope.
