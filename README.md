# Sublinear Algorithms for Scalable Oversight

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/README.md>

**Can a reviewer check only a small part of an agent’s output?** A fixed sample can detect widespread defects when flag rates stay separated and draws are independent. In a replay on human-rated files, **the 36-draw rule failed at least one task fold for every judge**. It passed on the pooled Argon data used to choose the budget. A single hidden defect requires linear work under uniform search. A proof checker establishes that the stated theorem follows. The audit asks whether the statements and requirements capture human intent.

**As of 12-27-2026**, Experiments 01–17 are complete. The [8-page ICML 2027 manuscript](paper_latex_and_notes/icml2027_paper/main.pdf) ([preprint](paper_latex_and_notes/icml2027_paper/main_arxiv.pdf)) and the [17-study technical report](paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf) synthesize the [Rubinfeld course map](paper_latex_and_notes/rubinfeld_sublinear_oversight_map.md), empirical Differential Testing (DT) across 12 frontier-judge panels, 1,264 modular Lean 4 files, and 117,002 `Init`+`Std` constants, constructive dual-witness zero-FP recovery, blinded live, wild multi-theorem, and $r=5$ identity-aware repeat audits, and the [Anarres research program](https://github.com/anarres-organization/anarres#research-program) cross-domain stress test. The [Lean root](lean/SublinearOversight.lean) imports all thirteen modules through `IdentityAwareLimits`. All **136 declarations** (93 general theorems, 40 numeric/conditional instances, and 3 tracked definitions) resolve through the root under Lean 4.36.0 with standard axioms (`propext`, `Classical.choice`, `Quot.sound`) only (`paper_latex_and_notes/exp17_integration_27Dec2026/check_theorems_17.py`).

[Report source](paper_latex_and_notes/mega_tech_report/mega_tech_report.tex) · [Number and citation audit](paper_latex_and_notes/exp09_integration_20Dec2026/number_audit.md) · [Reproduction guide](paper_latex_and_notes/README.md#reproduction) · [Checks and review](paper_latex_and_notes/exp09_integration_20Dec2026/STATUS.md)

## Paper-Impact Ranking of All 17 Experiments (Sorted High → Low for ICML 2027)

Use this ranked guide when deciding which studies deserve scarce 8-page ICML 2027 main-body space vs. Appendix vs. archival support. Rankings reflect marginal acceptance / Spotlight impact verified across multi-family QA (Antigravity + Codex).

| Rank | Experiment | Paper Tier | ICML Section | Headline Verified Result | Honest Rationale (Why Include or Defer) |
|---:|---|---|---|---|---|
| **1** | [11 · Multi-class DT & dual-witness recovery](experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/results.md) | **CORE / MUST-INCLUDE** | Sec. 3, 4, 5 (Figs. 1–2, Tables 3–5) | A4 (`6.25%` vs `100%` within Opus), A5 (`25%–91.7%` FPR on `P7`), A6 ($\hat{\rho} \le 0.83$); dual-witness achieves `0/94` unique clean FP (`0/282` evals) and `31.5x–47.6x` query savings. | **Backbone of the entire paper:** simultaneously falsifies A4/A5/A6 across 7 Lean-verified panels (`n=826`) and proves constructive dual-witness recovery on the exact same `P7/P8` tasks. |
| **2** | [17 · Identity-aware $r=5$ repeat denoising vs. persistent FP](experiments/17_identity_aware_repeat_denoising_vs_persistent_fp_start_27Dec2026/results.md) | **CORE / MUST-INCLUDE** | Sec. 2 (Thm 4iii), Sec. 3, App. I (Fig. 7) | Idealized $r=5$ unanimity predicts `0.032%` FPR (`2,290` with-replacement calls), yet Gemini 4 pins at `4/24 (16.7%)` (ICC `0.875`; `110,435` with-replacement calls = `3.03x` worse than $r=1$ `36,461`, `322.9x` above pooled `P8` `342`, `281.0x` above matched wrong-program `P8` `393`); GPT-6 Astra pins at `21/24 (87.5%)` (ICC `0.776`, infeasible). | **Highest theoretical-empirical punch:** directly kills the #1 sharp reviewer objection (*"why not just repeat-query each item $r=5$ times to beat $\Omega(1/\varepsilon^2)$?"*) alongside Lean Module 13 (`IdentityAwareLimits.lean`). |
| **3** | [15 · Blinded live `Prospective-30` (`P12`) & measured cost Pareto](experiments/15_live_prospective_witness_audit_and_measured_costs_start_25Dec2026/results.md) | **CORE / MUST-INCLUDE** | Sec. 5 (Table 5), App. G (Fig. 5) | Measured per-item wall-clock `1.04x–1.42x` (`1.89x–7.22x` char proxy); blinded `P12` hits `0/10` FP & `20/20` sensitivity on Gemini 4 & GPT-6 Astra, yielding `23.2x–26.9x` wall-clock & `4.38x–4.44x` token-proxy savings at $N=10^4, \varepsilon=1\%$. | **Closes the "frozen-only / hypothetical cost" attack:** proves real end-to-end cost savings on unseen live specs with hardened `#exit`-safe Lean verification (`18/18` attacks blocked). |
| **4** | [13 · Modern statistical baselines under shift (RCPS / t-Test / E-Values)](experiments/13_conformal_ppi_evalue_baselines_under_shift_start_25Dec2026/results.md) | **CORE / MUST-INCLUDE** | Sec. 4 (Table 4), App. E (Fig. 3) | $\delta$-split Task RCPS abstains `90/90` ID; Sequential E-Values pass `12/12` decided ID (`0` FP fails); **all 5 black-box baselines still fail `18.8%–61.8%` of decided cross-class shifts**. | **Essential for ICML statistics reviewers:** shows tested black-box conformal/e-value/rectifier baselines fail under unseen semantic shift without mechanical $\alpha_{\mathrm{cert}}=0$ (certified by Lean Module 12 Ville theorem). |
| **5** | [14 · `Lean.Environment` interconnected `Init`+`Std` scaling](experiments/14_lean_env_interconnected_library_scaling_start_25Dec2026/results.md) | **CORE / MUST-INCLUDE** | Sec. 3, App. F (Fig. 4) | `117,002` raw $\to$ `64,250` user decls (`996` active modules, `50` Kahn linearizations): $r=\infty$ hub growth (`-0.3259`, cached `q=30` `88.8x`) vs. bounded Parnas–Ron decay (`-0.7443` at $r=1$, `293.8x`); match-aware VeriBench confirms `-0.9888`. | **Closes the "toy modular files / regex parser" attack:** proves exact kernel graph footprints on Lean's real interconnected standard library. |
| **6** | [16 · Lean-grounded wild multi-theorem audit (`P11`)](experiments/16_wild_multitheorem_multiprobe_and_spec_consistent_audit_start_26Dec2026/results.md) | **CORE / MUST-INCLUDE** | Sec. 5 (Table 5), Sec. 7, App. H (Fig. 6) | `0/20` empirical clean FP (CP95 `13.9%`, blocking `Artifact #94`), `4/20 (20.0%)` recall (`3/3` severe, `1/8` moderate, `0/9` borderline), cutting wild mixture queries `1,967 -> 1,475` (`6.63x`); probes `k=2,3` add `0/20` flags (`3.33x–5.76x` clean wall). | **Credibility & honesty anchor:** prevents overclaiming structured-benchmark results on wild multi-theorem files while cleanly solving the `Artifact #94` false-alarm bug. |
| **7** | [12 · Non-replicated corpus scaling & finite-fleet Pareto](experiments/12_nonreplicated_corpus_scaling_and_cost_pareto_start_25Dec2026/results.md) | **STRONG SUPPORTING** | Sec. 3, 5 (Fig. 2) | Organic `M=16..896` files (`14,373` decls): `-0.9935` slope, `140.1` cached vs `14,373` census; 1-pass noisy scalar **fails 95% detection** on small/medium fleets (`23.4%–89.9%`). | **High visual payoff (Fig. 2):** clearly shows why without-replacement hypergeometric witness auditing is the *only* valid tested 95%/5% sublinear auditor on small/medium fleets. |
| **8** | [09 · Human-rated `P0` fold transfer failure & rare grouping](experiments/09_real_defect_judge_dt_and_dependency_aware_rare_defect_audit_start_20Dec2026/results.md) | **STRONG SUPPORTING** | Sec. 3, 4 | Pooled `36`-draw rule fails $\ge 1$ task-disjoint fold for every judge (signal reversal $s=0 < a$ in fold 1); grouped rare search stays linear (`29,672` vs `9,912` full scan). | **Motivating human-rating reality check:** establishes signal reversal ($s \le \alpha$) on real human ratings and Regime B linear rare-defect floor. |
| **9** | [10 · Training-only plug-in calibration failure](experiments/10_judge_aware_calibrated_audit_after_heldout_transfer_failure_start_20Dec2026/results.md) | **STRONG SUPPORTING** | Sec. 4 (Table 4) | `0/5` joint accuracy+cost passes across 6 plug-in calibrated policies on `P0` (Opus clean FPR jumps `3/80 -> 4/16`, `86.47%` false alarm). | **Clean bridge from Exp 09 to Exp 11B/13:** shows why naive plug-in calibration fails on small human-rated cohorts. |
| **10** | [06 · Cross-domain RL allocation (`Anarres`)](experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/results.md) | **STRONG SUPPORTING** | Sec. 6, App. D | `48/256` prompt groups keep `9,840/10,000` test panels within `1 pp` of best (`0.312 ± 0.232 pp` mean regret; fixed HL tied full probing at `0.288`), whereas winner certification requires `254/256`. | **Breadth proof:** demonstrates the exact same sublinear-screening vs. linear-certification dichotomy outside formal specifications. |
| **11** | [08 · RL composition transfer & sequential certification](experiments/08_anarres_composition_transfer_diagnosis_and_cheaper_certification_start_14Dec2026/results.md) | **APPENDIX / CONTEXT** | Sec. 6 (2 sentences), App. D | Coupled/5% sequential bounds only reduce RL certification from `254` to `244/256` or `240/256`; composition transfer is `NOT_SUPPORTED` across all 5 blend predictors and new-run generalization remains `NOT_ESTABLISHED`. | **Keep concise in Sec. 6 + App. D:** strengthens honest negative reporting without eating main-body space from Lean oversight. |
| **12** | [05 · Inter-judge correlation (`DEFF=2.55`) & spreading calls](experiments/05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026/results.md) | **APPENDIX / CONTEXT** | Sec. 3 (1 sentence) | `DEFF=2.55`, `M_eff=1.18` on `P0`; spreading `90` calls across distinct specs beats 3-judge majority vote for Argon and Opus (`Correlated.lean`). | **Mostly superseded by Exp 11 + Exp 17:** keep the 1-sentence corroboration and Lean theorem `spread_calls_beats_correlated_ensemble`. |
| **13** | [02 · Early empirical DT (`TTJ28`, `VB200`, `TwoSided.lean`)](experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results.md) | **APPENDIX / CONTEXT** | Sec. 3 (1 sentence) | GPT-6 Astra catches `38/38` vacuous probes vs `3/37` semantic bugs; motivated `TwoSided.lean`. | **Early pilot superseded by Exp 11:** keep only the `3/37` semantic-bug contrast and `TwoSided.lean` module. |
| **14** | [03 · Early within-file Parnas–Ron radius (`LocalBall.lean`)](experiments/03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/results.md) | **APPENDIX / CONTEXT** | Table 1, Sec. 3 (1 sentence) | `4,071/4,532` gold & `517/524` agent theorems reach `>10%` of local file defs (`LocalBall.lean`). | **Superseded at corpus scale by Exp 12 & Exp 14:** retain 1-sentence within-file hub fact. |
| **15** | [04 · Delegated pointer-table witness prototype](experiments/04_delegated_spec_witness_amplification_start_14Dec2026/results.md) | **ARCHIVE / SUPERSEDED** | Table 1 (brief mention) | `4,611/5,000` detection on short lists with pointer-table amplification (`62.5%` on 16 Python tasks). | **Pilot only:** superseded by real Lean dual-witness recovery in Exps 11, 15, and 16; do not spend main-body space on it. |
| **16** | [07 · Synthetic scaling `N=100..1M` & pooled `36`-draw budget](experiments/07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026/results.md) | **ARCHIVE / SUPERSEDED** | Sec. 4 (context for Exp 09) | Pooled `36`-draw budget across `100..1M` synthetic items; superseded by non-replicated Exp 12 & `Init`+`Std` Exp 14. | **Keep only as the in-sample baseline that Exp 09 falsifies:** synthetic replication was replaced by organic Exps 12 & 14. |
| **17** | [01 · Rubinfeld taxonomy & synthetic pilot (`Core.lean`)](experiments/01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/results.md) | **ARCHIVE / SUPERSEDED** | Sec. 2 (`Core.lean` only) | 10-family Rubinfeld taxonomy (`42/42` notes) and synthetic pilot simulator (`Core.lean`). | **Foundation only:** cite `Core.lean` theorems and Rubinfeld course notes; keep simulator plots out of the ICML paper. |

**Vacation Decision Guide (If Trimming Main Body):** Keep **Ranks 1–6** (`Exps 11, 17, 15, 13, 14, 16`) + **Lean Modules 1–13 (`136/136` decls)** as the non-negotiable 8-page core; keep **Ranks 7–10** (`Exps 12, 09, 10, 06`) tightly summarized; leave **Ranks 11–17** in the Appendix or tech report only.

## Results for Experiments 01–17

Each link gives the study design, denominators, uncertainty and limitations. Simulation intervals describe audit randomness on fixed inputs. The Anarres replays use released training outcomes.

| Study | Finding |
|---|---|
| [01 · Sampling](experiments/01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/results.md) | With 91 draws from 10,000 statements, the simulator missed 4/5,000 batches at 10% defects and 80% sensitivity. It missed 4,947/5,000 with one defect even with perfect recognition. Blind spots and contiguous sampling produced 2,535 and 4,458 misses per 5,000 trials. |
| [02 · Stored judges](experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results.md) | GPT-6 Astra flagged 3/37 semantic bugs and 38/38 vacuous probes. The protocol flagged uneven sensitivity, false alarms and correlated errors. At 91 majority votes the midpoint reduced clean rejections from 966 to 1 per 5,000. False acceptances rose from 116 to 1,029 per 5,000, above a pooled theoretical reference that assumes fixed rates. |
| [03 · Dependencies](experiments/03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/results.md) | 4,071/4,532 reference statements and 517/524 agent statements reached over 10% of local definitions. Every measured statement plus its dependencies used under 1% of its corpus. |
| [04 · Omissions](experiments/04_delegated_spec_witness_amplification_start_14Dec2026/results.md) | Ten four-way checks found 4,611/5,000 planted omissions on short lists. Direct checks were blind by construction. On the pooled list of 4,532 statements the indexed check detected only 89/10,000 in Study 07. |
| [05 · Parallel judges](experiments/05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026/results.md) | At 90 calls, spreading calls gave lower balanced error for Argon and Opus than a majority on fewer draws. The majority beat Astra. The shift test detected a change in VeriBench solver outcomes in just 1,203/5,000 trials at 40 draws. |
| [06 · Anarres allocation](experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/results.md) | At 48/256 groups per environment, 9,840/10,000 test panels stayed within one percentage point of the observed best at every budget. Fixed HL (high reward variation, low admission) tied full probing. The original certificate first passed at 254/256. |
| [07 · Scaling](experiments/07_sublinear_query_scaling_vs_output_size_N_start_14Dec2026/results.md) | At 30% defects the numerical minimum was 36 draws at every tested size from 100 to one million. Only 19/25 primary validation choices passed both test targets. One hidden defect stayed linear. Uncached reads failed the local slope criterion starting in the 10,000–100,000 interval under imposed hub growth. |
| [08 · Transfer and certification](experiments/08_anarres_composition_transfer_diagnosis_and_cheaper_certification_start_14Dec2026/results.md) | **Composition transfer and half-cost certification were NOT_SUPPORTED.** Five predictors missed the sole blend. At 128/256 groups every eligible rule abstained. Independent sampling first passed at 244/256 for coupled worst-case bounds, or 240/256 with a 5% sequential error allowance. A raw interval missed coverage on one independent test panel without a wrong certificate. **New-run generalization remains NOT_ESTABLISHED.** |
| [09 · Human ratings and dependency groups](experiments/09_real_defect_judge_dt_and_dependency_aware_rare_defect_audit_start_20Dec2026/results.md) | **Transfer NOT_SUPPORTED.** At 36 draws Argon passed 3/5 task folds, Opus 2/5 and Astra 1/5. In fold 1 all three judges missed the four low-rated files. Grouping cut single-target reads with replacement from 53,380 to 29,672, but growth stayed linear and a deterministic grouped scan cost 9,912 reads. |
| [10 · Calibrated audit](experiments/10_judge_aware_calibrated_audit_after_heldout_transfer_failure_start_20Dec2026/results.md) | Training-only plug-in calibration passed `0/5` folds on accuracy + clean-list cost; selective abstention missed fold 1 (`49.1%` balanced error) and deferred folds 2–4. |
| [11 · Multi-class DT & witness recovery](experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/results.md) | Across 7 Lean-verified panels ($n=826$ unique items on Opus), A4 (`6.25%` vs `100%` on `TTJ68`), A5 (`25%–91.7%` FPR on `TTJ79`), and A6 ($\hat{\rho} \le 0.83$) are decisively falsified. Conservative CP raises ID CV to `85/90` (vs `82/90`, tying `3/90` FP fails) but fails `19/76` cross-class shifts. Dual-witness judges achieve **`0/94` unique clean FP (`0/282` evals)** across 3 families and `31.5x–47.6x` query savings (`15.0%` recall on wild `TTJ86`). |
| [12 · Non-replicated scaling & cost Pareto](experiments/12_nonreplicated_corpus_scaling_and_cost_pareto_start_25Dec2026/results.md) | Across 16–896 distinct gold VeriBench files (`14,373` decls, 50-draw averages), per-query read fraction scales as $O(1/M)$ (slope `-0.9935`; `140.1` cached reads vs `14,373` census). One-shot index build (`14,513.1`) exceeds census. Exact 1-pass noisy scalar scans fail 95% detection on small/medium fleets (`23.4%–89.9%`); hypergeometric witness auditing beats noisy scalar `6.4x` at $N=10{,}000, \varepsilon=1\%, w=5\times$. |
| [13 · Modern statistical baselines](experiments/13_conformal_ppi_evalue_baselines_under_shift_start_25Dec2026/results.md) | Under $\delta$-split calibration, Task-Clustered RCPS/LTT + Bonferroni abstains `90/90` ID, Sequential E-Values pass `12/12` decided ID (`0` FP fails), and all 5 black-box baselines still fail `18.8%–61.8%` of decided cross-class shifts. |
| [14 · `Lean.Environment` library scaling](experiments/14_lean_env_interconnected_library_scaling_start_25Dec2026/results.md) | Kernel-elaborated `Init`+`Std` (`117,002` raw $\to$ `64,250` user decls, `996` active modules, `50` Kahn linearizations) exhibits hub growth at $r=\infty$ (`-0.3259`, cached `q=30` `88.8x`) vs. steeper bounded-ball decay (`-0.7443` at $r=1$, `293.8x`); match-aware VeriBench confirms `-0.9888`. |
| [15 · Blinded live audit & measured costs](experiments/15_live_prospective_witness_audit_and_measured_costs_start_25Dec2026/results.md) | Per-unique-item `P10` wall-clock overhead `1.146x–1.416x` (median `1.249x`, max `7.22x` chars); blinded `Prospective-30` (`P12`) achieves `0/10` clean FP & `20/20` sensitivity on Gemini 4 (`1.038x`) & GPT-6 Astra (`1.061x`), yielding `23.2x–26.9x` wall-clock and `4.38x–4.44x` worst-case token savings. |
| [16 · Lean-grounded wild multi-probe audit](experiments/16_wild_multitheorem_multiprobe_and_spec_consistent_audit_start_26Dec2026/results.md) | On `40` wild multi-theorem files (`1,126` stored theorems), Lean-grounded AST screening yields **`0/20` empirical clean FP** (CP95 `13.9%`, blocking `Artifact #94`), raises verified recall to `4/20 (20.0%)` (`3/3` severe, `1/8` moderate, `0/9` borderline; `1,475` exact mixture queries at $N=10^4, \varepsilon=1\%$, `6.63x` below noisy scalar), and shows probes `k=2,3` add `0/20` flags (`3.33x–5.76x` clean wall-clock). |
| [17 · Identity-aware $r=5$ repeat denoising vs. persistent FP](experiments/17_identity_aware_repeat_denoising_vs_persistent_fp_start_27Dec2026/results.md) | Across `480` blinded fresh-session calls on `P7` (`24` clean + `24` defective items, `r=5` repeats), homogeneous independent $r=5$ unanimity predicts `0.032%` clean FPR (`2,290` with-replacement calls at $\varepsilon=1\%$), yet Gemini 4 pins at `4/24 (16.7%)` (ICC `0.875`; `110,435` with-replacement calls = `3.03x` worse than $r=1$ `36,461`, `322.9x` above pooled `P8` `342`, `281.0x` above matched wrong-program `P8` `393`) and GPT-6 Astra pins at `21/24 (87.5%)` (ICC `0.776`, infeasible at all $r \le 5$). |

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
├── lean/                     # Lean 4.36.0 formalization (13 modules, 136 decls: Core, TwoSided, LocalBall, Correlated, EnvUtilityAudit, Scaling, PairedCertify, RealDefectAudit, JudgeAwareAudit, ChernoffAndWitness, InformationLowerBound, VilleAndAdaptive, IdentityAwareLimits)
├── README.md  AGENTS.md  CLAUDE.md  LICENSE  .cursor/rules/
```

## Course notes and references

Ronitt Rubinfeld's sublinear algorithms courses (MIT):

- [6.5240 Sublinear Time Algorithms, Fall 2026 (MIT)](https://people.csail.mit.edu/~ronitt/COURSE/F26): the current course, with slides, handwritten notes, and scribe notes per lecture.
- [Lecture 5 scribe notes (Fall 2026)](https://people.csail.mit.edu/ronitt/COURSE/F26/Handouts/scribe5.pdf): sublinear algorithms from distributed algorithms (Parnas–Ron framework).
- [Lecture 8 scribe notes (Fall 2026)](https://people.csail.mit.edu/ronitt/COURSE/F26/Handouts/scribe8.pdf): sublinear algorithms from greedy algorithms, and an introduction to property testing.
- [Sublinear Time Algorithms, Fall 2014 (Tel Aviv University)](https://www.cs.tau.ac.il/~ronit/COURSES/F14sublin/): full scribe notes including distribution testing, lower bounds, dense-graph testing, and Fourier-based linearity testing.
- [6.896 Sublinear Time Algorithms, Spring 2007 (MIT)](http://theory.csail.mit.edu/~ronitt/COURSE/S07/index.html): older version focused on distribution testing (closeness, monotonicity, entropy).

## Related repositories

- [brando90/the-difficulty-confound](https://github.com/brando90/the-difficulty-confound)
- [brando90/provable-reward-hacking-tests-vs-proofs](https://github.com/brando90/provable-reward-hacking-tests-vs-proofs)
- [brando90/trustworthy-theorem-judges](https://github.com/brando90/trustworthy-theorem-judges)
- [brando90/agents-config](https://github.com/brando90/agents-config)

## License

[Apache License 2.0](LICENSE).
