# Experiment 03: Parnas–Ron Specification & Definition Dependency-Radius Audit (DT of `A1`) and Lean 4 v3 (`LocalBall.lean`)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/README.md>
**Date:** 12-14-2026 (started `14Dec2026`, `America/Los_Angeles`)
**Status:** Active (`$0.00` paid API spend; read-only analysis of `1,264` public VeriBench Lean 4 files)

## Research Question

Lean 4 verifies **proofs** mechanically and perfectly ($P$), so a human or Large Language Model (LLM) judge only needs to audit **theorem statements and formal specifications** ($C$). However, auditing a single theorem statement $v$ requires also reading the local definitions (`def`, `abbrev`, `structure`, `inductive`, `class`) that $v$'s *signature* transitively depends on—its **definition read-cone** $B(v)$.

Does Assumption `A1` (atomic zero-context uniform access to each specification unit) hold on real public VeriBench Lean 4 formalizations (`896` gold + `368` agent-authored files), or do high-fan-in hub definitions force within-file read-cones to blow up while cross-file/module-level auditing remains strictly sublinear?

## Deliverables

- Pre-registered protocol: [`PROTOCOL.md`](PROTOCOL.md)
- Spec-only dependency-graph extractor & figure script: [`scripts/run_exp03_spec_dependency_dt.py`](scripts/run_exp03_spec_dependency_dt.py)
- Provenance & empirical receipts: [`results/input_provenance.json`](results/input_provenance.json), [`results/exp03_spec_dependency_results.json`](results/exp03_spec_dependency_results.json)
- 2-panel figure: [`figures/exp03_spec_dependency_radius.png`](figures/exp03_spec_dependency_radius.png)
- Lean 4 v3 local-ball cost & hub-blowup proofs: [`../../lean/SublinearOversight/LocalBall.lean`](../../lean/SublinearOversight/LocalBall.lean), axiom receipt [`results/lean_v3_check_receipt.json`](results/lean_v3_check_receipt.json)
- Deterministic unit tests & report: [`tests/test_exp03_spec_dependency.py`](tests/test_exp03_spec_dependency.py), [`results.md`](results.md)
