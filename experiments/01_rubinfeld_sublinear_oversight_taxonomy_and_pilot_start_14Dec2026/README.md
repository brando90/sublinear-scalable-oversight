# Experiment 01: Rubinfeld Sublinear-Time Taxonomy, Lean 4 Vertical Slice, and Differential Testing Pilot

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/README.md>
**Date:** 12-14-2026 (started `14Dec2026`, `America/Los_Angeles`)
**Status:** Active (`$0.00` paid API spend)

## Research Question

Can a human or Large Language Model (LLM) judge obtain provably higher confidence in an AI agent's massive output of size $N$ by examining only a sublinear $o(N)$ portion of it?

This first study addresses four concrete sub-questions from [`../../README.md`](../../README.md):

1. **Regime separation (feasibility vs. impossibility):** When does sublinear auditing succeed (Regime A: $\varepsilon$-far aggregate/fleet oversight) versus provably fail (Regime B: single hidden bug / adversarial sabotage requiring $\Omega(N)$ queries without agent-side error amplification)?
2. **Parallelism and dependency bottlenecks:** Which sublinear algorithms execute in $O(1)$ non-adaptive parallel rounds, and what dependencies (graph degree $\Delta$, radius $r$, adaptive query chains) limit wall-clock oversight speedup?
3. **Course-note taxonomy:** What techniques in Professor Ronitt Rubinfeld's Massachusetts Institute of Technology (MIT) 6.5240 (*Sublinear Time Algorithms*, Fall 2026), Tel Aviv University (TAU) Fall 2014, and MIT 6.896 Spring 2006/2007 courses transfer to scalable oversight, and where do their assumptions break?
4. **Lean 4 + Differential Testing (DT) vertical slice:** Can we machine-check exact finite-sample sublinear guarantees and lower bounds in Lean 4 (`v4.36.0`) and register every formal hypothesis for empirical DT against real agent outputs and LLM/human judges in Experiment 02?

## Deliverables & Navigation

- Pre-registered protocol: [`PROTOCOL.md`](PROTOCOL.md)
- Reproducible Rubinfeld course fetcher & manifest: [`sources/fetch_rubinfeld_manifest.py`](sources/fetch_rubinfeld_manifest.py), [`sources/course_manifest.json`](sources/course_manifest.json), [`sources/extracted_lecture_index.md`](sources/extracted_lecture_index.md)
- Canonical 10-family Rubinfeld-to-oversight synthesis: [`../../paper_latex_and_notes/rubinfeld_sublinear_oversight_map.md`](../../paper_latex_and_notes/rubinfeld_sublinear_oversight_map.md)
- Machine-checked Lean 4 vertical slice: [`../../lean/SublinearOversight/Core.lean`](../../lean/SublinearOversight/Core.lean) and axiom receipt [`results/lean_check_receipt.json`](results/lean_check_receipt.json)
- Exact rational check, seeded Monte Carlo simulation, and figure: [`scripts/run_numeric_and_sim.py`](scripts/run_numeric_and_sim.py), [`figures/sublinear_oversight_regimes.png`](figures/sublinear_oversight_regimes.png), [`results/numeric_check_receipt.json`](results/numeric_check_receipt.json), [`results/simulation_summary.json`](results/simulation_summary.json)
- Deterministic unit tests: [`tests/test_sublinear_oversight.py`](tests/test_sublinear_oversight.py)
- Formal assumption registry for Experiment 02 DT: [`dt_assumption_registry.md`](dt_assumption_registry.md)
- Live results & verification report: [`results.md`](results.md)
