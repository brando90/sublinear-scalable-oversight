# Experiment 04: Delegated-Computation Specification-Witness Amplification (TAU F14 Lec 12 Bridge: Regime B $\to$ Regime A)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/04_delegated_spec_witness_amplification_start_14Dec2026/README.md>
**Date:** 12-14-2026 (started `14Dec2026`, `America/Los_Angeles`)
**Status:** Active (`$0.00` paid API spend; read-only reuse of real public VeriBench Lean 4 + Python tasks)

## Research Question

When an AI agent generates $N$ formal specifications/theorems (and Lean verifies the proofs mechanically), Experiment 01 proved an $\Omega(N)$ lower bound (`single_bug_linear_lower_bound`) for catching **one** silently dropped or weakened specification via uniform black-box sampling.

Inspired by Professor Ronitt Rubinfeld's Tel Aviv University (TAU) Fall 2014 Lecture 12 (*Testing approximate correctness of delegated computations*, `lec12scribe.pdf`), can agent-emitted **locally checkable specification witnesses**—specifically (A) bidirectional requirement-to-spec pointer tables and (B) behavioral mutant-killing Differential Testing (DT) witness suites—amplify a single silent spec omission or weakening into an $\varepsilon \ge 0.10$ locally detectable signal?

## Deliverables

- Pre-registered protocol: [`PROTOCOL.md`](PROTOCOL.md)
- Prototype A & B evaluation script: [`scripts/run_exp04_spec_witness_amplification.py`](scripts/run_exp04_spec_witness_amplification.py)
- Results & figure: [`results/exp04_spec_witness_results.json`](results/exp04_spec_witness_results.json), [`figures/exp04_spec_witness_amplification.png`](figures/exp04_spec_witness_amplification.png)
- Tests & report: [`tests/test_exp04_spec_witness.py`](tests/test_exp04_spec_witness.py), [`results.md`](results.md)
