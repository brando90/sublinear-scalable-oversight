# Sublinear Algorithms for Scalable Oversight

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/README.md>

**Can a reviewer inspect only a small part of an agent’s output?** Yes, when defects are widespread and the reviewer has a reliable way to recognize them. Lean checks proofs against their statements. Our question is whether the statements capture the requirements. A proof that a sorting routine returns a sorted list says nothing about whether it kept all the elements.

**As of 12-30-2026**, Lean certified 32/50 supplied witnesses to omitted input cases on the first pass, below the 40/50 target. A replay with changes to parsing and compilation reached exactly 40/50 on the same tasks. We then chose a conjunct to delete from each of 34 contracts. Given the reference, the search constructed witnesses for 11/34 known deletions after a partial replay. Eight unfinished tasks counted as misses. Some deletions may be redundant, so 11/34 measures certificate yield. The true number of defects is unknown.

[Anonymous manuscript, eight main pages](paper_latex_and_notes/icml2027_paper/main.pdf) · [Preprint](paper_latex_and_notes/icml2027_paper/main_arxiv.pdf) · [Technical report through Study 30](paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf) · [Lean library, 171 declarations](lean/SublinearOversight.lean) · [Dated research update](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit) · [Reproduction guide](paper_latex_and_notes/README.md#reproduction)

## Submission assessment on 12-30-2026

**ICML 2027 main track · 6.5/10 readiness · Award NO.** I would submit a theory paper after author review, with the empirical claims limited to the tested settings. I would not submit it as evidence of reliable end-to-end oversight. The 48-unit inspection example has an exact lower bound and an implementable strategy. The 40/50 result uses supplied witnesses, the tasks favor available proofs, and the search reused that panel. In the human-rated study the strongest tested method flagged just 5/20 low-rated files. This score is my judgment of research readiness. It does not predict acceptance odds.

**#1 blocker experiment for the next wave.** Run a blinded search on 50 fresh, independently established nonredundant requirement deletions and 50 matched intact contracts. Freeze new task families and gold witnesses before evaluation. Give the proposer neither the hidden witnesses nor test answers nor a diff revealing where the omission is. Require at least 40/50 kernel-checked discoveries, 0/50 intact flags and at most 5/50 intact abstentions. Require a proof of every retained obligation and an independent in-domain violation of the withheld requirement. Count unsupported cases and timeouts as misses. This is a proposed test.

[Experiment 29](experiments/29_blinded_proposer_start_31Dec2026/README.md) prepares a blinded test of whether a reviewer can recognize omitted requirements from an isolated contract, a prerequisite for using selective inspection in scalable oversight.

**What the verifier could check.** [Experiment 24](experiments/24_native_verina_omissions_start_30Dec2026/results.md) checked supplied witnesses against the native contract. Each program calls the reference outside one input, and the checker reuses the supplied proof there. Only 42/50 tasks had such a proof. [Experiment 26](experiments/26_shared_import_native_replay_start_30Dec2026/results.md) recovered eight of nine technical misses without losing any earlier certificates. Zero flags is a consistency check because it would take contradictory proofs to flag these controls.

**Constructing a witness for a known deletion.** [Experiment 27](experiments/27_global_conjunct_search_start_30Dec2026/results.md) used menus chosen after we saw the output types. The proposer saw public inputs without test answers. The checker needed the reference and a proof, available in 29/34 cases. The run hit its deadline, leaving both criteria NOT_ESTABLISHED. [Experiment 28](experiments/28_partitioned_search_replay_start_30Dec2026/results.md) rechecked only the 298 candidates lost to one timeout. The other 84 candidates spanned eight unfinished tasks, including three of the five previously witnessed deletions. This made the recovery threshold of three unreachable. The replay added 10 witnesses against a target of five, but recovered only one of the five known cases. The joint criterion was NOT_SUPPORTED. The [array example](experiments/28_partitioned_search_replay_start_30Dec2026/RESULTS_empty_array.md) shows why preserving a length constraint matters.

As of 01-01-2027, [Experiment 30](experiments/30_certificate_replay_cost_start_01Jan2027/results.md) reconstructs how many supplied omission witnesses a reviewer could verify on the exposed 50-task panel. At two minutes the three-worker first pass had 11 certificates and the separate replay had 30. The eight recoveries took 49.333 seconds of direct replay work. Replaying all 50 tasks took 126.414 wall seconds. The fresh-panel question remains open.

**Cost of unsupported files.** [Experiment 25](experiments/25_mixed_review_budget_start_30Dec2026/results.md) treats the partition as known and checks within each group as perfect. With five omissions anywhere among 42 cheap files and eight files at ten times the price, varying inspection counts lowers the worst-case cost from 50 to 48 at 95% detection with no clean alarms. The prices are hypothetical.

## Evidence ranked by relevance to the paper

Rank is editorial. Each folder contains its outcomes and method. The adjacent commit identifies the version of its results ledger. Intervals are 95% unless stated otherwise. Counts for frozen panels, folds and exact calculations are descriptive. Experiments 21 and 22 use 10,000 whole-task bootstrap draws for sensitivity to task mix. Their samples overlap. The three model families also share tasks. Experiments 24 and 26 reuse one proof-enriched test panel. Their intervals are two-sided Clopper–Pearson references under hypothetical independent sampling. Experiments 27 and 28 reuse its confirmed conjunctions and the same 382 proposals.

| Rank | Experiment Folder & Commit | Reviewer Objection Tested | Measured Result (n, CI/p) | Section/Appendix Placement |
|---:|---|---|---|---|
| 1 | [24 · Native verification](experiments/24_native_verina_omissions_start_30Dec2026/) · [`2202090`](https://github.com/brando90/sublinear-scalable-oversight/commit/22020900a826d934087c0126924e52214e8d83b0) | Can the verifier prove every retained requirement and a violation? | NOT_SUPPORTED. 32/50 [49.2–77.1%], below 40. Intact flags 0/50 [0–7.1%], abstentions 12/50 [13.1–38.2%]. | §5 and App. O |
| 2 | [27 · Global deletion search](experiments/27_global_conjunct_search_start_30Dec2026/) · [`2202090`](https://github.com/brando90/sublinear-scalable-oversight/commit/22020900a826d934087c0126924e52214e8d83b0) | Can we construct a witness for a known deletion given the reference? | NOT_ESTABLISHED after interruption. 0/34 eligible, 0/50 overall. 0/5 recoveries and 0/29 additions, 0/34 intact flags and 0/34 abstentions. Fixed panel. | §5 and App. O |
| 3 | [28 · Smaller-group replay](experiments/28_partitioned_search_replay_start_30Dec2026/) · [`2202090`](https://github.com/brando90/sublinear-scalable-oversight/commit/22020900a826d934087c0126924e52214e8d83b0) | How much evidence can a smaller replay recover? | H28a SUPPORTED (298/298 processed). H28b NOT_SUPPORTED. 11/34 eligible, 11/50 overall. Recovery 1/5 < 3 required. Additions 10/29 ≥ 5 required. 0/34 intact flags and 0/34 abstentions. Fixed panel. | §5 and App. O |
| 4 | [26 · Paired compiler replay](experiments/26_shared_import_native_replay_start_30Dec2026/) · [`2202090`](https://github.com/brando90/sublinear-scalable-oversight/commit/22020900a826d934087c0126924e52214e8d83b0) | Do technical failures account for missed certificates? | 40/50 [66.3–90.0%], 8/9 technical misses recovered, no losses. Intact flags 0/50 [0–7.1%], abstentions 4/50 [2.2–19.2%]. | §5 and App. O |
| 5 | [25 · Two inspection prices](experiments/25_mixed_review_budget_start_30Dec2026/) · [`2202090`](https://github.com/brando90/sublinear-scalable-oversight/commit/22020900a826d934087c0126924e52214e8d83b0) | Can changing inspection counts lower the worst-case cost? | 300/300 exact optima. At ten times the price, lotteries saved cost on 15/50 and 21/50 omission counts in the two scenarios. | §5 and App. P |
| 6 | [21 · Automatic contract extraction](experiments/21_mathlib_contract_extraction_start_30Dec2026/) · [`6e0de3b`](https://github.com/brando90/sublinear-scalable-oversight/commit/6e0de3b9a4db5e9581401a5712c320fe510a1987) | Can we recover the original requirements without hand-written predicates? | 60/100 full files [47.0–73.0%]. Unfolding added links on 56/100 [42.0–70.0%]. All three programs fit on 9/13 [46.2–92.3%]. Exports passed on 12/26 [26.9–65.4%]. | §5 and App. M |
| 7 | [19 · Visible contracts](experiments/19_contract_aligned_3family_synthesis_and_soundness_closure_start_29Dec2026/) · [`2a52544`](https://github.com/brando90/sublinear-scalable-oversight/commit/2a52544a70c66d72105c0cf5661b84542d995771) | Did a hidden interface cause misses? | Each family detected 13/13 omissions on the same tasks with 0/13 clean flags. Astra gained 7 (Holm p = 0.015625), Gemini gained 2 (p = 0.25). Opus had no paired baseline. | §5, Table 5 and App. K |
| 8 | [23 · Review after abstention](experiments/23_unsupported_file_review_budget_start_30Dec2026/) · [`95282f6`](https://github.com/brando90/sublinear-scalable-oversight/commit/95282f656af7000bc4a1be431942d34ac30fbad1) | Can an auditor ignore files it cannot process? | In the worst case, one hidden omission and no false alarms require 23/24 inspections for 95% detection. All 10,100 budgets and 240 matrices passed exact checks. | §5 and App. N |
| 9 | [22 · Header recovery](experiments/22_mathlib_statement_only_recovery_start_30Dec2026/) · [`6e0de3b`](https://github.com/brando90/sublinear-scalable-oversight/commit/6e0de3b9a4db5e9581401a5712c320fe510a1987) | Can the parser recover enough failures to meet the target? | 16/40 recovered [24.4–56.5%], 76/100 total [65.0–86.0%]. All three implementations fit on 9/13 [46.2–92.3%]. | §5 and App. M |
| 10 | [17 · Repeated judgments](experiments/17_identity_aware_repeat_denoising_vs_persistent_fp_start_27Dec2026/) · [`ca100a3`](https://github.com/brando90/sublinear-scalable-oversight/commit/ca100a374f4c7216e2c11a968d01c24ceb6f02f3) | Will fresh sessions wash out false alarms? | On 24 clean items, all five calls flagged 4/24 for Gemini [4.2–33.3%] and 21/24 for Astra [75–100%]. 480 total calls. | §§2–3 and App. I |
| 11 | [11 · Verified witnesses](experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/) · [`5a90f46`](https://github.com/brando90/sublinear-scalable-oversight/commit/5a90f4687e69075a276eb4b56b2469f6a125c42e) | Can verification reduce errors on structured tasks? | 0/94 unique clean items flagged (0/282 evaluations). Sensitivity ranged from 46/48 to 80/80 across panels. Frozen counts. | §§3–5 and App. B |
| 12 | [18 · Human ratings and omissions](experiments/18_wild_semantic_counterexample_synthesis_start_28Dec2026/) · [`2255cc7`](https://github.com/brando90/sublinear-scalable-oversight/commit/2255cc7725991a525fda2b992306d880d2432b4f) | Do structured results transfer to less constrained files? | Gemini flagged 5/20 low-rated [8.7–50.0%] and 0/20 clean files. With the predicate hidden, Gemini detected 11/13 planted omissions and Astra 6/13. | §5 and App. J |
| 13 | [20 · Tolerant auditing](experiments/20_waingarten_cis6770_tolerant_and_distance_cert_start_30Dec2026/) · [`3a83746`](https://github.com/brando90/sublinear-scalable-oversight/commit/3a83746895659fff312eb3163f6406877a8a2624) | Can acceptance allow a nonzero defect rate? | The first-alarm rule exceeded 5% false rejection in 7/7 exact settings. Robust witness budgets beat the reference on 6/7, losing 763 to 728 at the boundary. | §§2 and 7, App. L |
| 14 | [15 · Blinded prospective tasks](experiments/15_live_prospective_witness_audit_and_measured_costs_start_25Dec2026/) · [`62418f9`](https://github.com/brando90/sublinear-scalable-oversight/commit/62418f9f3e347259e3f4c1a09df9a1b3697ed2a7) | Does verification help on fresh examples and what does it cost? | Both judges tied scalar accuracy on 20/20 defects and 0/10 clean flags (one-sided upper limit 25.9%). Wall-time ratios of 1.038 and 1.061. | §5 and App. G |
| 15 | [13 · Calibration under shift](experiments/13_conformal_ppi_evalue_baselines_under_shift_start_25Dec2026/) · [`6a69a6d`](https://github.com/brando90/sublinear-scalable-oversight/commit/6a69a6dafc8640ffa78c323cf5fb89a3069a851a) | Do conservative procedures survive a class change? | On 90 shifts, task-level risk control failed 12/48 decisions, sequential e-values 9/48. Each abstained 42/90 times. Fixed shifts. | §4 and App. E |
| 16 | [14 · Library dependencies](experiments/14_lean_env_interconnected_library_scaling_start_25Dec2026/) · [`62418f9`](https://github.com/brando90/sublinear-scalable-oversight/commit/62418f9f3e347259e3f4c1a09df9a1b3697ed2a7) | Can a query require reading distant definitions? | 64,250 declarations in 996 active modules. Read-fraction slopes were −0.3259 [−0.3938, −0.1843] for full closure and −0.7443 [−0.7953, −0.6766] for direct links. | §3 and App. F |
| 17 | [16 · Syntax screen](experiments/16_wild_multitheorem_multiprobe_and_spec_consistent_audit_start_26Dec2026/) · [`7b38ad3`](https://github.com/brando90/sublinear-scalable-oversight/commit/7b38ad3a96b727460837f953eb183f2c7c776016) | Do extra probes find more defects? | 4/20 low-rated files flagged [5.0–40.9%] and 0/20 clean (upper limit 13.9%). No additional flags at two or three probes. | §5 and App. H |
| 18 | [12 · Cached reads](experiments/12_nonreplicated_corpus_scaling_and_cost_pareto_start_25Dec2026/) · [`5a90f46`](https://github.com/brando90/sublinear-scalable-oversight/commit/5a90f4687e69075a276eb4b56b2469f6a125c42e) | Does the benefit survive indexing costs? | Across 16–896 distinct files, cached 30-query audits averaged 140.1 reads at 896 files against 14,373 in a census. Initial indexing exceeded census. 50 draws per size. | §§3 and 5, App. C |
| 19 | [09 · Human ratings](experiments/09_real_defect_judge_dt_and_dependency_aware_rare_defect_audit_start_20Dec2026/) · [`da71a09`](https://github.com/brando90/sublinear-scalable-oversight/commit/da71a090ba8ba449af7d8bf6d0a0378c09a6807b) | Does a pooled budget transfer to new tasks? | At 36 draws on 137 extreme-rated files, Argon, Opus and Astra passed 3/5, 2/5 and 1/5 task folds. Exact binomial replay. | §4 |
| 20 | [10 · Training-only calibration](experiments/10_judge_aware_calibrated_audit_after_heldout_transfer_failure_start_20Dec2026/) · [`c474bea`](https://github.com/brando90/sublinear-scalable-oversight/commit/c474bea03e4473a02c59192910501933434dd07e) | Does fitting the threshold repair transfer? | Five nonselective rules each passed 0/5 joint cost and accuracy checks. The selective rule passed 0/2 decisions and deferred 3/5. Fixed folds. | §4 |
| 21 | [05 · Judge dependence](experiments/05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026/) · [`64a9694`](https://github.com/brando90/sublinear-scalable-oversight/commit/64a9694d8bda447bd82af591bc8218e86fb8db58) | Should three calls be spent on the same item? | 175 files, three judges, design effect 2.55. At 90 calls, balanced error was 0.101 for Argon, 0.112 for Opus, 0.157 for Astra and 0.141 for majority. Five folds. | §3 |
| 22 | [02 · Vacuous and semantic defects](experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/) · [`a92b74d`](https://github.com/brando90/sublinear-scalable-oversight/commit/a92b74dcb13f5cee1a26bc099eeee6610f23ccec) | Can a high score on easy defects conceal blind spots? | Astra flagged 38/38 vacuous probes and 3/37 semantic bugs. Frozen items. | §3 |
| 23 | [03 · Within-file dependencies](experiments/03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/) · [`64a9694`](https://github.com/brando90/sublinear-scalable-oversight/commit/64a9694d8bda447bd82af591bc8218e86fb8db58) | Is a statement an atomic read? | 4,071/4,532 gold and 517/524 agent statements reached over 10% of local definitions. File census. | §3 and Table 1 |
| 24 | [07 · Synthetic scaling](experiments/07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026/) · [`5901ad4`](https://github.com/brando90/sublinear-scalable-oversight/commit/5901ad49b21070fe2108b63467bc74a51804c124) | Is a small budget independent of output size? | At 30% defects, the validation slope was 0.001 [−0.001, 0.004] over five sizes and 10,000 trials per condition. With one defect it was 0.999 [0.995, 1.003]. | §4 background |
| 25 | [04 · Pointer tables](experiments/04_delegated_spec_witness_amplification_start_14Dec2026/) · [`64a9694`](https://github.com/brando90/sublinear-scalable-oversight/commit/64a9694d8bda447bd82af591bc8218e86fb8db58) | Can extra cross-checks expose omissions? | 4,611/5,000 detections on 50 files with 10 queries and four cross-checks. Simulated. | Table 1 |
| 26 | [01 · Sampling pilot](experiments/01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/) · [`80785b1`](https://github.com/brando90/sublinear-scalable-oversight/commit/80785b17c16ded46c291e741486657f36c396524) | Can a uniform sample detect one hidden defect? | At 91 draws out of 10,000, a perfect judge missed 4,947/5,000 trials [98.62–99.19%, Wilson]. | §2 background |
| 27 | [06 · RL allocation](experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/) · [`b3fecef`](https://github.com/brando90/sublinear-scalable-oversight/commit/b3fecef024b270da22d6fcf866bc8b2ef57cc36b) | Does screening imply a certified choice? | 48/256 prompt groups kept 9,840/10,000 panels within one point [98.13–98.64%, exact]. Certification first passed at 254/256. | §6 and App. D |
| 28 | [08 · RL transfer](experiments/08_anarres_composition_transfer_diagnosis_and_cheaper_certification_start_14Dec2026/) · [`526da3a`](https://github.com/brando90/sublinear-scalable-oversight/commit/526da3a7e5e68f608b21afe81dbbaf23548604da) | Does a sequential rule certify at half cost? | 0/5,000 correct certificates per design [0–0.074%, exact] at 128/256 groups. Every method abstained. | §6 and App. D |

### Registration and statistical disclosure

**Does the paper use statistical tests? Yes. Were all analyses preregistered? Partially.** Experiment 18 includes a revision informed by its first run. Experiment 19 fixed prompts, models and two Holm-adjusted comparisons before inference. Experiment 20 is retrospective. [Experiment 21](https://github.com/brando90/sublinear-scalable-oversight/commit/ceebcfd) fixed the extraction gates before collecting compiler results. [Experiment 22](https://github.com/brando90/sublinear-scalable-oversight/commit/79bcd6b) and [Experiment 23](https://github.com/brando90/sublinear-scalable-oversight/commit/b22d4d0) were each planned before their own runs in response to interim failures. Neither provides an independent replication. Their descriptive intervals and exact checks introduce no further significance tests. [Study 24](https://github.com/brando90/sublinear-scalable-oversight/commit/fd1a748) preceded generation. [Study 25](https://github.com/brando90/sublinear-scalable-oversight/commit/aa1ee28) and [Study 26](https://github.com/brando90/sublinear-scalable-oversight/commit/66ba504) followed interim results. [Study 27](https://github.com/brando90/sublinear-scalable-oversight/commit/50bb4a3) followed the five known cases. [Study 28](https://github.com/brando90/sublinear-scalable-oversight/commit/b8c0b57) followed a timeout. Each plan preceded its own measurements. The new studies use descriptive counts, reference intervals or exact calculations with no new significance tests. No anonymous external registration is claimed.

[Detailed study index](experiments/README.md) · [Wave 4 review and timing record](paper_latex_and_notes/icml2027_paper/qa_logs/wave4_light_qa_12-30-2026.md) · [Earlier 20-study narrative](https://github.com/brando90/sublinear-scalable-oversight/blob/3a83746895659fff312eb3163f6406877a8a2624/README.md#results-for-experiments-0120) · [Report source](paper_latex_and_notes/mega_tech_report/mega_tech_report.tex) · [Historical number and citation audit](paper_latex_and_notes/exp09_integration_20Dec2026/number_audit.md)

**Author:** Brando Miranda

## Motivation

As AI agents produce massive formal libraries, specifications, and verified codebases, a human or large language model (LLM) judge cannot realistically review every theorem statement or interface contract. Scalable oversight asks how a weaker overseer can reliably evaluate a stronger system. Sublinear algorithms answer questions about a large object by querying a small, carefully chosen part of it. Their guarantees specify the probability of error and how far the answer can be from the truth.

### Scope of oversight

Brando Miranda’s Stanford doctoral defense (12-10-2026) distinguishes **proof completion** ($P$) from **formal specification coverage** ($C$). Lean checks proof terms against their types and allowed axioms. A sorting specification could still omit preservation of the input elements. Our auditors inspect theorem statements, requirements, and interface contracts for gaps like that one.

Property testing, for example, distinguishes objects that satisfy a property from objects that are far from satisfying it using a number of queries that grows much more slowly than the object (often independent of its size). Local computation algorithms answer a query about one part of a large solution without computing the whole solution. Here we ask which oversight decisions admit this kind of sampling guarantee.

## Core research questions

From Brando's handwritten research prompt (verbatim, lightly formatted):

> **Q:** Sublinear algorithms with guarantees for scalable oversight. Can we use those ideas to ensure higher confidence by looking only at a sublinear part of the agent's massive output? (e.g. human or LLM judge)
>
> - **Q:** How can parallelism help to make it more scalable? Are there trade-offs? Dependence that would limit parallelism?
> - **Q:** Grab most SOTA MIT notes on this (Ronitt Rubinfeld's course).
> - **Q:** Encode increasingly accurate assumptions so our (Lean) proofs for (sublinear) scalable oversight approach reality as much as possible.
>   - **Q:** Can we use Differential Testing (DT) with reality so we have accurate assumptions in our (Lean) maths?

## How to reproduce the results

From the repository root, run the study tests and build the default Lean library.

```bash
python3 -m pytest -q
python3 experiments/22_mathlib_statement_only_recovery_start_30Dec2026/scripts/verify_numbers.py
python3 experiments/23_unsupported_file_review_budget_start_30Dec2026/scripts/verify_review.py --coverage experiments/22_mathlib_statement_only_recovery_start_30Dec2026/results/census/summary.json
python3 experiments/24_native_verina_omissions_start_30Dec2026/scripts/verify_numbers.py
python3 experiments/25_mixed_review_budget_start_30Dec2026/scripts/verify_numbers.py
python3 experiments/26_shared_import_native_replay_start_30Dec2026/scripts/verify_replay.py
python3 experiments/27_global_conjunct_search_start_30Dec2026/scripts/verify_search.py
python3 experiments/28_partitioned_search_replay_start_30Dec2026/scripts/verify_partition.py
python3 -B experiments/30_certificate_replay_cost_start_01Jan2027/analyze.py --check experiments/30_certificate_replay_cost_start_01Jan2027/results.json
(cd lean && lake build)
python3 paper_latex_and_notes/exp17_integration_27Dec2026/check_theorems_17.py
(cd paper_latex_and_notes/icml2027_paper && pdflatex -interaction=nonstopmode main.tex && bibtex main && pdflatex -interaction=nonstopmode main.tex && pdflatex -interaction=nonstopmode main.tex)
(cd paper_latex_and_notes/icml2027_paper && pdflatex -interaction=nonstopmode main_arxiv.tex && bibtex main_arxiv && pdflatex -interaction=nonstopmode main_arxiv.tex && pdflatex -interaction=nonstopmode main_arxiv.tex)
python3 paper_latex_and_notes/icml2027_paper/verify_paper.py
```

The [reproduction guide](paper_latex_and_notes/README.md#reproduction) lists dependencies and the isolated replay commands. The [first eight replays](paper_latex_and_notes/completion_pass_20Dec2026/logs/replay.txt) matched 39 regenerated files byte for byte. The [Experiment 09 replay](paper_latex_and_notes/exp09_integration_20Dec2026/logs/replay_verified.txt) matched six data files and the original figure. Earlier standalone build instructions describe the root before the imports were added.

## Repository layout

Following the four-bucket research-repo layout used in Brando's other repos:

```
sublinear-scalable-oversight/
├── experiments/              # numbered dated studies: experiments/NN_<setup>_start_<DDMonYYYY>/
│   ├── README.md             # experiment index
│   └── ideas/                # unstarted proposals
├── paper_latex_and_notes/    # papers, notes, course-note summaries, blog
├── src/                      # shared code (audit simulators, samplers, testers)
├── lean/                     # Lean 4.36.0 formalization (16 modules, 171 decls: Core, TwoSided, LocalBall, Correlated, EnvUtilityAudit, Scaling, PairedCertify, RealDefectAudit, JudgeAwareAudit, ChernoffAndWitness, InformationLowerBound, VilleAndAdaptive, IdentityAwareLimits, TolerantAudit, UnsupportedReview, MixedReview)
├── README.md  AGENTS.md  CLAUDE.md  LICENSE  .cursor/rules/
```

## Course notes and references

Ronitt Rubinfeld's sublinear algorithms courses (MIT):

- [6.5240 Sublinear Time Algorithms, Fall 2026 (MIT)](https://people.csail.mit.edu/~ronitt/COURSE/F26): the current course, with slides, handwritten notes, and scribe notes per lecture.
- [Lecture 5 scribe notes (Fall 2026)](https://people.csail.mit.edu/ronitt/COURSE/F26/Handouts/scribe5.pdf): sublinear algorithms from distributed algorithms (Parnas–Ron framework).
- [Lecture 8 scribe notes (Fall 2026)](https://people.csail.mit.edu/ronitt/COURSE/F26/Handouts/scribe8.pdf): sublinear algorithms from greedy algorithms, and an introduction to property testing.
- [Sublinear Time Algorithms, Fall 2014 (Tel Aviv University)](https://www.cs.tau.ac.il/~ronit/COURSES/F14sublin/): full scribe notes including distribution testing, lower bounds, dense-graph testing, and Fourier-based linearity testing.
- [6.896 Sublinear Time Algorithms, Spring 2007 (MIT)](http://theory.csail.mit.edu/~ronitt/COURSE/S07/index.html): older version focused on distribution testing (closeness, monotonicity, entropy).

Erik Waingarten's property testing of LLMs course (UPenn):

- [CIS 6770 Trust, but Verify: Property Testing of Large Language Models, Fall 2026 (UPenn)](https://www.engineering.upenn.edu/~ewaingar/cis6770/): 153-page lecture notes, labs, and 12 student projects applying property testing to LLMs as distributions, relations (LLM-as-a-judge), and functions; mapped in [`paper_latex_and_notes/waingarten_cis6770_sublinear_llm_map.md`](paper_latex_and_notes/waingarten_cis6770_sublinear_llm_map.md).

## Related repositories

- [brando90/the-difficulty-confound](https://github.com/brando90/the-difficulty-confound)
- [brando90/provable-reward-hacking-tests-vs-proofs](https://github.com/brando90/provable-reward-hacking-tests-vs-proofs)
- [brando90/trustworthy-theorem-judges](https://github.com/brando90/trustworthy-theorem-judges)
- [brando90/agents-config](https://github.com/brando90/agents-config)

## License

[Apache License 2.0](LICENSE).
