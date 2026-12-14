# Sublinear Algorithms for Scalable Oversight

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/README.md>

**TLDR:** Can a human or LLM judge get higher confidence in an AI agent's output by examining only a sublinear part of it, with provable guarantees? This repository applies sublinear-time algorithms, property testing, and local computation algorithms (inspired by Ronitt Rubinfeld's MIT 6.5240 *Sublinear Time Algorithms*, Fall 2026) to scalable oversight, and plans to formalize the guarantees in Lean while checking their assumptions against reality with differential testing (DT).

**Status:** early-stage. No experiments have been run and no results exist yet. Everything below is motivation, questions, and a plan.

**Author:** Brando Miranda

## Motivation

As AI agents produce longer outputs, longer reasoning traces, and more actions, a human or LLM judge cannot realistically review everything. Scalable oversight asks how a weaker overseer can reliably evaluate a stronger system. Sublinear algorithms offer a complementary angle: algorithms that answer a question about a large object by querying only a small, carefully chosen part of it, with guarantees on the error probability and on how far the answer can be from the truth.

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
├── lean/                     # planned: Lean 4 formalization of the guarantees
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
