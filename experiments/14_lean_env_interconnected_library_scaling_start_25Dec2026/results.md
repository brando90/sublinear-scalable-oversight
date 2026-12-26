# Experiment 14 Results: Exact `Lean.Environment` Interconnected Library Scaling (`Init` + `Std`) vs. Fixed-Parser Modular VeriBench

**Date:** 12-25-2026 | **Seed:** `20261225` | **Spend:** `$0.00` (local Lean 4.36.0 + CPU)
**Scripts:** [extract_lean_env_graph.lean](scripts/extract_lean_env_graph.lean), [run_exp14.py](scripts/run_exp14.py) | **Tests:** [test_exp14.py](tests/test_exp14.py)
**Figure:** [exp14_interconnected_vs_modular.pdf](figures/exp14_interconnected_vs_modular.pdf) | **Summary receipt:** [summary.json](results/summary.json)

## Main Findings

1. **H14A (`SUPPORTED`) — Unbounded transitive closure (`r = inf`) exhibits interconnected hub growth on `Init` + `Std`:**
   Extracting the exact kernel-level `Expr.getUsedConstants` dependency graph of Lean 4.36.0 `Init` + `Std` (`117,002` raw constants $\to$ `64,250` retained user declarations: `47,840` theorems and `16,410` definitions across `996` active modules, with zero regex parsing and zero proof-body leakage) reveals that unbounded transitive cones (`rinf_all`) grow to **`78.43` declarations per query** (`16.6×` larger than modular VeriBench's `4.73`), flattening the per-query corpus-fraction log-log slope from `-0.9971` to **`-0.3099`** (and **`-0.0550`** on `rinf_nonprelude`!).
   However, because shared hubs are **cached across queries**, a `q = 30` cached audit of the full `64,250`-declaration library still reads only **`701.8` unique declarations (`1.09%`, `91.56×` below census)**.
2. **H14B (`SUPPORTED`) — Bounded Parnas–Ron local balls restore steep sublinear decay:**
   Restricting audit cones to radius `r = 1` (`11.64` decls/query, slope **`-0.7825`**, cached `q=30` = `215.7`, **`297.9×` below census**) or `r = 2` (`22.57` decls/query, slope **`-0.6978`**, cached `q=30` = `382.1`, **`168.2×` below census**) empirically validates `LocalBall.parnas_ron_total_reads_sublinear` on a production interconnected Lean 4 library.
3. **H14C (`SUPPORTED`) — Zero-truncation VeriBench parser preserves modular $O(1/M)$ scaling:**
   Fixing all depth-0 `let`/`have` statement truncations (`30` gold + `18` agent preserved after string/comment stripping), equation-style proof bodies (`17` gold + `15` agent stripped), and namespace-qualified names yields `14,363` gold declarations (`6,195` theorem/lemma statements), log-log slope **`-0.9971`** (vs `-0.9935` in Exp 12A), mean read cone `4.73` decls (`199.9` tokens), and cached `q = 30` reads `140.2` (`102.43×` below census).

## Full-Library Comparison (`Init` + `Std` vs. VeriBench Modular)

| Corpus & Cone Mode | Modules $M$ | Total Decls $N$ | Mean Cone (decls) | Per-Query Frac | Cached $q=30$ (decls) | Census Ratio | Log-Log Slope |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Init`+`Std` direct ($r=1$) | 996 | 64,250 | 11.64 | 0.018% | 215.7 | **297.9×** | -0.7825 |
| `Init`+`Std` local ball ($r=2$) | 996 | 64,250 | 22.57 | 0.035% | 382.1 | **168.2×** | -0.6978 |
| `Init`+`Std` local ball ($r=3$) | 996 | 64,250 | 33.21 | 0.052% | 491.3 | 130.8× | -0.5993 |
| `Init`+`Std` $r=\infty$ (non-prelude) | 996 | 64,250 | 26.93 | 0.042% | 451.2 | 142.4× | **-0.0550** |
| `Init`+`Std` $r=\infty$ (all defs) | 996 | 64,250 | **78.43** | 0.122% | 701.8 | 91.6× | **-0.3099** |
| VeriBench modular (fixed parser) | 896 | 14,363 | 4.73 | 0.033% | 140.2 | 102.4× | **-0.9971** |
