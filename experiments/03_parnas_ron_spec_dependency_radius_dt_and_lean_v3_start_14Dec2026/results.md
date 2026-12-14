# Experiment 03 Results: Parnas–Ron Specification & Definition Dependency-Radius Audit (DT of `A1`) & Lean 4 v3

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/results.md>
**Date:** 12-14-2026 (`America/Los_Angeles`)
**Spend:** `$0.00` paid API spend (read-only static parsing of `1,264` public VeriBench Lean 4 files; provenance in [`results/input_provenance.json`](results/input_provenance.json))
**Protocol:** [`PROTOCOL.md`](PROTOCOL.md)

## Executive Verdicts (Spec-Only Parsing — Proof Bodies Stripped)

- **DT-A1 (Within-file atomic zero-context access): `FALSIFIED`** on both gold (`89.8%` = `4,071/4,532` theorem statements require `> 10%` of file definitions) and agent-authored (`98.7%` = `517/524` require `> 10%` of file definitions) Lean 4 files.
- **DT-A1-Hierarchical (Cross-file / module-level sublinear spec auditing): `SUPPORTED`** at `100.0%` (`4,532/4,532` gold and `524/524` agent theorem statements read `< 1%` of corpus declarations; p95 = `0.079%` gold, `0.266%` agent).

## 1. Empirical Dependency-Radius Measurements (**Empirical DT — Real Public VeriBench Lean 4 Corpus**)

| Corpus | Files | Defs | Theorem Statements | Mean Read-Cone $\|B(v)\|$ | p95 Depth $r$ | Within-File $>10\%$ Defs | Within-File $>50\%$ Defs | Corpus-Level p95 Read Fraction | Proof Chars Removed by Lean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Public Gold (`lean_src/veribench`) | 896 | 8,134 | 4,532 | `3.996` | `4.0` | `89.8%` (`4,071/4,532`) | `21.1%` | `0.079%` (`100.0% < 1%`) | `34.1%` |
| Real Agent (`generated_agents`) | 368 | 1,732 | 524 | `2.874` | `3.0` | `98.7%` (`517/524`) | `62.2%` | `0.266%` (`100.0% < 1%`) | `5.5%` |

- **Figure:** [`figures/exp03_spec_dependency_radius.png`](figures/exp03_spec_dependency_radius.png) (`ax.grid(True)` on both panels).
- **Key architectural implication:** Sublinear specification auditing **cannot** treat individual theorem statements inside one file as zero-context atomic units (shared core definitions act as within-file hubs), **but** it scales cleanly as **hierarchical module-level sublinear auditing** across an $M$-module codebase ($M = 896$ here).

## 2. DT $\to$ Lean 4 v3 Loop Closure (**Lean-checked — Passed**)

- **Module:** [`../../lean/SublinearOversight/LocalBall.lean`](../../lean/SublinearOversight/LocalBall.lean) (`leanprover/lean4:v4.36.0`, `9/9` theorem declarations passed `lean_check.py`, `0` `sorry`, axioms within `{propext, Classical.choice, Quot.sound}`; receipt [`results/lean_v3_check_receipt.json`](results/lean_v3_check_receipt.json)).
- **Proved declarations:** `ballBound_deg_one`, `ballBound_geom_identity`, `parnas_ron_total_reads_sublinear`, `hub_cone_linear_blowup`, `hierarchical_module_sublinear`, plus 4 concrete satisfiability witnesses (`witness_ballBound_d3_r2`, `witness_parnas_ron_sublinear`, `witness_hub_blowup`, `witness_hierarchical_module`).
