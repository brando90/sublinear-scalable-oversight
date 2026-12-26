# Frozen Protocol — Experiment 14 (`14_lean_env_interconnected_library_scaling_start_25Dec2026`)

- **Frozen on:** 12-25-2026 (committed to `origin/main` before running `extract_lean_env_graph.lean` and `run_exp14.py`)
- **Toolchain:** `leanprover/lean4:v4.36.0` (built-in precompiled `Init` + `Std` `.olean` libraries; `0` extra downloads)
- **Seed:** `20261225`
- **Paid API budget:** `$0.00`

## Part A — Exact `Lean.Environment` Kernel Extraction on `Init` + `Std`

1. Run `scripts/extract_lean_env_graph.lean` via `(cd lean && lake env lean --run ...)` to load `Init` and `Std` directly into `Lean.Environment`.
2. Record total raw constants and retain user-facing declarations (filtering out compiler-generated internal helpers: `_private`, `._`, `.rec`, `.recOn`, `.casesOn`, `.noConfusion`, `.brecOn`, `.below`, `.ibelow`, `.sizeOf_spec`, `.inj`, `.injEq`, `.ctorIdx`, `.toCtorIdx`, `.match_`, `.proof_`).
3. Classify `ConstantInfo.thmInfo` as `theorem` and `defnInfo`/`inductInfo`/`ctorInfo`/`opaqueInfo`/`axiomInfo` as `def_like`.
4. Extract exact kernel-level `Expr.getUsedConstants` dependencies:
   - For `theorem`: from `cinfo.type` ONLY (strictly statement-only, zero proof-body leakage).
   - For `def_like`: from `cinfo.type` union `cinfo.value?` (if present).
5. Build the real module import DAG from `env.header.moduleData` and sample `50` random **import-closed module subgraphs** (BFS/topological closures of random seed modules) at target sizes $M \in \{16, 32, 64, 128, 256, M_{\mathrm{all}}\}$.
6. At each scale $M$ and draw, sample `q = 30` theorems uniformly without replacement and measure:
   - Mean per-query read-cone size (declarations) and per-query corpus fraction (`cone / N_decls`),
   - Cached `q = 30` unique declarations read vs full census `N_decls`,
   - Log-log scaling slope of per-query corpus fraction vs $M$,
   across four cone definitions:
   - `r=1` (direct statement dependencies),
   - `r=2` (radius-2 Parnas–Ron local ball),
   - `r=3` (radius-3 local ball),
   - `r=inf_all` (full transitive closure over all retained definitions),
   - `r=inf_nonprelude` (full transitive closure excluding `Init.Prelude` and `Init.Core` core primitives).

## Part B — Zero-Truncation Lean-Syntax-Aware VeriBench Audit (Fixing Stage 2 QA M2)

1. Audit all `896` gold + `368` agent VeriBench Lean 4 files (`1,264` files total).
2. Fix all three Experiment 12A parser issues:
   - Track `namespace ... end` scopes to emit fully qualified declaration names (`0` duplicate-name collisions).
   - Track depth-0 `let`/`have` clauses inside theorem types so statement extraction does NOT truncate at local `let ... :=` or `have ... :=` binders (`0` truncations on the 54 previously affected theorems).
   - Strip equation-style pattern-matching proof bodies (`| ... =>`) on theorems lacking `:=`.
3. Re-run the exact non-replicated scaling curve ($M \in \{16, 32, 64, 128, 256, 512, 896\}$, 50 draws per scale, seed `20261225`) and compare against Experiment 12A and `Init` + `Std`.
