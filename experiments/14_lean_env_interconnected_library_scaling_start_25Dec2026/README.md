# Experiment 14: Exact `Lean.Environment` Interconnected Library Scaling (`Init` + `Std`) vs. Fixed-Parser Modular VeriBench

**Date:** 12-25-2026
**Status:** Pre-registered (`PROTOCOL.md` frozen before execution)
**Spend:** `$0.00` (local Lean 4.36.0 + CPU only; fixed seed `20261225`)

## Question

1. Does Assumption A1's $O(1/M)$ per-query read-cone decay—observed in Experiment 12 across self-contained modular VeriBench files—still hold on a **genuinely interconnected production Lean 4 library** (`Init` + `Std`, `117,002` kernel-elaborated constants extracted directly from `Lean.Environment` via `Expr.getUsedConstants`, with zero regex parsing), or does global hub connectivity force read-cone blowup under unbounded transitive closure ($r = \infty$) while bounded Parnas–Ron local balls ($r \in \{1, 2, 3\}$) restore sublinearity?
2. After fixing all three Experiment 12A lexical-parser defects (depth-0 `let`/`have` statement truncations, equation-style theorem proofs without `:=`, and namespace-blind duplicate declaration names across 9 files), do Experiment 12's VeriBench $O(1/M)$ scaling conclusions remain unchanged?

## Hypotheses

- **H14A (Interconnected hub blowup at $r = \infty$):** On Lean 4.36.0 `Init` + `Std`, unbounded transitive definition cones ($r = \infty$) grow substantially with library size $M$ (violating flat $O(1)$ cones), empirically validating `LocalBall.hub_cone_linear_blowup` on a real interconnected theorem library.
- **H14B (Bounded-depth local ball recovery):** Truncating audit cones to bounded Parnas–Ron radius $r \in \{1, 2\}$ (or excluding `Init.Prelude` core primitives) restores flat or sublinear per-query corpus fractions as $M$ grows, empirically validating `LocalBall.parnas_ron_total_reads_sublinear`.
- **H14C (VeriBench fixed-parser invariance):** Eliminating all 54 depth-0 `let`/`have` truncations, 8 equation-style proof leaks, and 55 duplicate-name collisions in VeriBench (`896` gold + `368` agent files) preserves the $O(1/M)$ modular scaling slope ($\approx -1.0$) and flat read cones.

## Decision Criterion

Report exact kernel-extracted declaration counts, module counts, read-cone sizes (declarations), per-query corpus fractions, cached $q=30$ reads, and log-log scaling slopes across import-closed `Init` + `Std` module subgraphs ($M \in \{16, 32, 64, 128, 256, M_{\mathrm{all}}\}$, 50 draws per scale) for $r \in \{1, 2, 3, \infty\}$ (both all definitions and non-prelude definitions), alongside the zero-truncation VeriBench re-audit.
