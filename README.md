# Sublinear Algorithms for Scalable Oversight

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/README.md>

**Can a reviewer check only a small part of an agent’s output?** A fixed sample can detect widespread defects when flag rates stay separated and draws are independent. In a replay on human-rated files, **the 36-draw rule failed at least one task fold for every judge**. It passed on the pooled Argon data used to choose the budget. A single hidden defect requires linear work under uniform search. A proof checker establishes that the stated theorem follows. The audit asks whether the statements and requirements capture human intent.

**As of 12-20-2026**, Experiments 01–09 are complete. The [technical report](paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf) brings together the [Rubinfeld course map](paper_latex_and_notes/rubinfeld_sublinear_oversight_map.md), tests of the mathematical assumptions and the [Anarres research program](https://github.com/anarres-organization/anarres#research-program) on predicting reinforcement learning gains. The [Lean root](lean/SublinearOversight.lean) imports all eight modules through Experiment 09. [All 64 checks](paper_latex_and_notes/exp09_integration_20Dec2026/logs/lean_axioms.txt) matched the archived axiom sets under Lean 4.36.0, covering 62 theorems and witnesses and two definitions.

[Report source](paper_latex_and_notes/mega_tech_report/mega_tech_report.tex) · [Number and citation audit](paper_latex_and_notes/exp09_integration_20Dec2026/number_audit.md) · [Reproduction guide](paper_latex_and_notes/README.md#reproduction) · [Checks and review](paper_latex_and_notes/exp09_integration_20Dec2026/STATUS.md)

## Results for Experiments 01–09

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
| [09 · Human ratings and dependency groups](experiments/09_real_defect_judge_dt_and_dependency_aware_rare_defect_audit_start_20Dec2026/results.md) | **Transfer NOT_SUPPORTED.** At 36 draws Argon passed 3/5 task folds, Opus 2/5 and Astra 1/5. In fold 1 all three judges missed the four low-rated files. Adding them reduced rejection. The cutoff fit held out the tasks, but the budget used pooled Argon rates. The 36 draws exceeded the 23–33 distinct files in each fold. **Real judge scaling NOT_ESTABLISHED** on one panel of 137 eligible files. All 75 participant file IDs overlap that rating panel. Weighting by dependencies increased reads on both panels. All 2,582 literal name checks failed, leaving semantic omission density **NOT_ESTABLISHED**. For one hypothetical missing name, grouping cut expected reads at 95% detection with replacement from 53,380 to 29,672. Growth stayed linear on replicated indexes. **Sublinear search was NOT_SUPPORTED for either dependency rule.** A full grouped pass guaranteed detection in 9,912 reads given a trusted index and perfect checks. |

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
python3 -m pytest -q experiments/0*/tests
(cd lean && lake build)
python3 paper_latex_and_notes/exp09_integration_20Dec2026/check_theorems.py
python3 paper_latex_and_notes/exp09_integration_20Dec2026/check_report.py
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
├── lean/                     # Lean 4 formalization (`SublinearOversight/{Core,TwoSided,LocalBall,Correlated,EnvUtilityAudit,Scaling,PairedCertify,RealDefectAudit}.lean`)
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
