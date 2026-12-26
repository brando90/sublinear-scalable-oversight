# Experiment 14 Results: `Lean.Environment` Interconnected Library Graph Footprints (`Init` + `Std`) vs. Match-Aware Modular VeriBench

**Date:** 12-25-2026 | **Seed:** `20261225` | **Spend:** `$0.00` (local Lean 4.36.0 + CPU)
**Scripts:** [extract_lean_env_graph.lean](scripts/extract_lean_env_graph.lean), [run_exp14.py](scripts/run_exp14.py) | **Tests:** [test_exp14.py](tests/test_exp14.py) (`4/4` passed)
**Figure:** [exp14_interconnected_vs_modular.pdf](figures/exp14_interconnected_vs_modular.pdf) | **Summary receipt:** [summary.json](results/summary.json)

## Protocol Amendments & Scope Notes (Recorded Following Stage 3A/3B QA)

1. Constructors (`ctorInfo`) and compiler auxiliary declarations are excluded from the retained user-declaration graph (`64,250` retained from `117,002` raw constants: `47,840` theorems and `16,410` non-theorem definitions grouping `def`, `inductive`, `opaque`, `axiom`); reported cone sizes measure **retained-user-declaration dependency graph footprints**, and bounded-radius truncation ($r \le 3$) measures graph footprint rather than proving semantic sufficiency of omitted context.
2. Subgraph sampling uses `50` deterministic randomized Kahn topological linearizations over **all `1,167` modules** (including umbrella modules with zero retained declarations), taking strictly monotone, 100% import-closed prefixes at `[16, 32, 64, 128, 256, 512, 996]` active modules, and reports log-log slopes against **declaration count $N$** with 95% percentile intervals across the 50 linearizations.
3. The VeriBench parser now tracks open `match ... with` clauses (`0` match-in-type truncations, verified on `7_queue_threadsafe.lean` and `6_queue_simple.lean`).

## Main Findings

1. **Interconnected `Init` + `Std` exhibits hub growth at $r = \infty$:**
   Full transitive cones (`rinf_all`) reach **`77.47` declarations per query** (`15.9×` larger than modular VeriBench's `4.86`), slowing per-query corpus-fraction decay vs. $N$ to **`-0.3259 [-0.3938, -0.1843]`** (and **`-0.0775 [-0.1863, +0.0234]`** excluding `Init.Prelude`/`Init.Core`). Caching shared hubs still keeps `q = 30` reads at **`723.5` unique declarations (`1.13%`, `88.8×` below census)**.
2. **Bounded Parnas–Ron local balls restore steep sublinear graph footprints:**
   Direct statement dependencies ($r = 1$: `11.79` decls/query, slope vs. $N$ **`-0.7443 [-0.7953, -0.6766]`**, cached `q=30` = `218.7`, **`293.8×` below census**) and radius-2 balls ($r = 2$: `23.10` decls/query, slope **`-0.6328 [-0.6937, -0.5268]`**, cached `q=30` = `391.8`, **`164.0×` below census**) scale steeply downward with $N$.
3. **Match-aware VeriBench parser preserves modular $O(1/M)$ scaling:**
   Preserving `30` gold + `19` agent depth-0 `let`/`have` clauses and stripping `9` gold + `0` agent equation-style proofs (`0` match-in-type truncations) confirms log-log slope **`-0.9888`** (`4.86` decls/query, `205.6` tokens, cached `q=30` = `143.1` vs `14,363` census = **`100.4×`**).

## Full-Library Comparison (`Init` + `Std` vs. VeriBench Modular)

| Corpus & Cone Mode | Modules $M$ | Total Decls $N$ | Mean Cone (decls) | Cached $q=30$ (decls) | Census Ratio | Slope vs. $N$ [95% CI] |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `Init`+`Std` direct ($r=1$) | 996 | 64,250 | 11.79 | 218.7 | **293.8×** | -0.7443 [-0.7953, -0.6766] |
| `Init`+`Std` local ball ($r=2$) | 996 | 64,250 | 23.10 | 391.8 | **164.0×** | -0.6328 [-0.6937, -0.5268] |
| `Init`+`Std` local ball ($r=3$) | 996 | 64,250 | 33.90 | 502.4 | 127.9× | -0.5359 [-0.6069, -0.4096] |
| `Init`+`Std` $r=\infty$ (non-prelude) | 996 | 64,250 | 26.34 | 464.9 | 138.2× | **-0.0775** [-0.1863, +0.0234] |
| `Init`+`Std` $r=\infty$ (all retained) | 996 | 64,250 | **77.47** | 723.5 | 88.8× | **-0.3259** [-0.3938, -0.1843] |
| VeriBench modular (match-aware) | 896 | 14,363 | 4.86 | 143.1 | 100.4× | **-0.9888** |
