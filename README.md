# Sublinear Algorithms for Scalable Oversight

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/README.md>

**TLDR:** Lean 4's kernel already checks proofs mechanically and perfectly, so proofs do **not** need scalable oversight. The real scalable-oversight bottleneck as AI agents produce massive verified code and mathematics is auditing the **formal theorems, specifications (specs), and unproven claims**: can a human or Large Language Model (LLM) judge gain higher confidence that an agent's $N$ formal specs match human intent by examining only a sublinear $o(N)$ part of them, with provable guarantees? Inspired by Ronitt Rubinfeld's MIT 6.5240 *Sublinear Time Algorithms* (Fall 2026), this repository formalizes sublinear oversight guarantees in Lean 4 and tests their assumptions against reality via Differential Testing (DT).

**Status:** Active (`12-14-2026`). Six zero-spend studies and **`46/46` Lean 4.36.0 declarations** (`0` `sorry`, core axioms only) are live on `main` (see the [six-experiment report](paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf)):
- **Experiment 01** ([`results.md`](experiments/01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/results.md)): Indexed `42/42` Rubinfeld course files into a 10-family spec-oversight map ([`rubinfeld_sublinear_oversight_map.md`](paper_latex_and_notes/rubinfeld_sublinear_oversight_map.md)) + Lean 4 v1 [`Core.lean`](lean/SublinearOversight/Core.lean) (`12/12` decls).
- **Experiment 02** ([`results.md`](experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results.md)): Empirical DT on `CINT10`/`TTJ28`/`VB200` falsified `A4`, `A5`, `A6` and confirmed `A2` + Lean 4 v2 [`TwoSided.lean`](lean/SublinearOversight/TwoSided.lean) (`14/14` decls).
- **Experiment 03** ([`results.md`](experiments/03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/results.md)): Spec-only dependency-radius DT on `1,264` public VeriBench Lean 4 files falsified within-file `A1` (`89.8%` gold / `98.7%` agent need `>10%` of file defs) while confirming hierarchical corpus sublinearity (`100.0% < 1%`) + Lean 4 v3 [`LocalBall.lean`](lean/SublinearOversight/LocalBall.lean) (`9/9` decls).
- **Experiment 04** ([`results.md`](experiments/04_delegated_spec_witness_amplification_start_14Dec2026/results.md)): TAU F14 Lec 12 spec-witness prototypes (`50` Lean files: `0.0% -> 92.2%` detection of 1 dropped spec at $q=10$; `16` real VeriBench Python tasks / `160` mutants: `62.5%` amplification on 1 dropped clause $\Rightarrow$ `q=14` for `>=99.2%` detection).
- **Experiment 05** ([`results.md`](experiments/05_correlated_judges_and_distribution_shift_lean_v4_start_14Dec2026/results.md)): Equal-budget correlated spec-judge allocation (`mean_rho=0.775`, `DEFF=2.55`, `M_eff=1.18`; spreading calls beats ensembling for low-FPR judges) + Rubinfeld Family 5 distribution-shift audit + Lean 4 v4 [`Correlated.lean`](lean/SublinearOversight/Correlated.lean) (`7/7` decls).
- **[Experiment 06](experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/results.md)** tested the Anarres training allocation. At 48 of 256 prompts per environment, 9,840/10,000 draws stayed within one percentage point of the observed best at all three budgets. The interval certificate first passed at 254. Always choosing high reward variation and low admission (HL) tied the full forecast. [Lean](lean/SublinearOversight/EnvUtilityAudit.lean) checked four declarations on whole-environment sampling.

**Author:** Brando Miranda

## Motivation

As AI agents produce massive formal libraries, specifications, and verified codebases, a human or LLM judge cannot realistically review every theorem statement or interface contract. Scalable oversight asks how a weaker overseer can reliably evaluate a stronger system. Sublinear algorithms offer a complementary angle: algorithms that answer a question about a large object by querying only a small, carefully chosen part of it, with guarantees on the error probability and on how far the answer can be from the truth.

### Scope: Theorems and Specifications, Not Lean Proofs

Following the Proof Completion ($P$) vs. Formal Specification Coverage ($C$) separation from Brando Miranda's Stanford CS PhD defense (`12-10-2026`):
- **Proofs ($P$) do NOT need scalable oversight:** Once a Lean 4 proof compiles (zero `sorry`, core axioms only), the Lean kernel verifies the proof mechanically and perfectly.
- **Theorems, formal specifications, and unproven claims ($C$) DO need scalable oversight:** When an agent generates $N$ formal specifications, interface contracts, or theorem statements (and proves 96–100% of them in Lean), Lean cannot tell whether those specs actually capture human intent—or whether the agent proved weakened, vacuous, or incomplete specs (e.g., proving `sort` returns a sorted list while dropping elements). Sublinear scalable oversight audits $o(N)$ of those specs/theorems with stated confidence guarantees.

Property testing, for example, distinguishes objects that satisfy a property from objects that are far from satisfying it using a number of queries that grows much more slowly than the object (often independent of its size). Local computation algorithms answer a query about one part of a large solution without computing the whole solution. The research bet is that auditing an agent's output can be cast in these terms: instead of checking every step, the overseer samples and tests, and gets a stated confidence level in return.

## Core research questions

From Brando's handwritten research prompt (verbatim, lightly formatted):

> **Q:** Sublinear algorithms with guarantees for scalable oversight. Can we use those ideas to ensure higher confidence by looking only at a sublinear part of the agent's massive output? (e.g. human or LLM judge)
>
> - **Q:** How can parallelism help to make it more scalable? Are there trade-offs? Dependence that would limit parallelism?
> - **Q:** Grab most SOTA MIT notes on this (Ronitt Rubinfeld's course).
> - **Q:** Encode increasingly accurate assumptions so our (Lean) proofs for (sublinear) scalable oversight approach reality as much as possible.
>   - **Q:** Can we use Differential Testing (DT) with reality so we have accurate assumptions in our (Lean) maths?

### Planned directions (early, subject to change)

- **Formalize the audit problem.** Define what an "output" is (a sequence of steps, a reasoning trace, a judge's verdicts, a set of tool calls), what queries an overseer may make, and what property is being tested (for example, correctness, consistency between steps, or faithfulness of a trace).
- **Import sublinear techniques.** Sampling-based estimation, property testers, and testers/correctors; the Parnas–Ron framework for turning distributed algorithms into sublinear ones; local computation algorithms.
- **Guarantees.** State completeness/soundness-style guarantees (accept outputs with the property; reject outputs far from it, with high probability) and the query complexity needed.
- **Parallelism.** Study whether independent samples or distributed checks reduce wall-clock oversight cost, and what dependencies (between steps, between samples, or in adaptive queries) limit the speedup.
- **Lean formalization.** Prove the guarantees in Lean 4, starting from idealized assumptions and making them progressively more realistic.
- **Differential testing of assumptions.** Compare what the formal model assumes with what real models, judges, and tasks do, and use the mismatches (DT) to revise the assumptions encoded in the Lean statements.

## Planned repository layout

Following the four-bucket research-repo layout used in Brando's other repos:

```
sublinear-scalable-oversight/
├── experiments/              # numbered dated studies: experiments/NN_<setup>_start_<DDMonYYYY>/
│   ├── README.md             # experiment index
│   └── ideas/                # unstarted proposals
├── paper_latex_and_notes/    # papers, notes, course-note summaries, blog
├── src/                      # shared code (audit simulators, samplers, testers)
├── lean/                     # Lean 4 formalization (`SublinearOversight/{Core,TwoSided,LocalBall,Correlated,EnvUtilityAudit}.lean`)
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
