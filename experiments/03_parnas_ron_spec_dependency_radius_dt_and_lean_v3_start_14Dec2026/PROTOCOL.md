# Pre-Registered Protocol: Experiment 03 (`03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026`)

**Doc link:** <https://github.com/brandomiranda/sublinear-scalable-oversight/blob/main/experiments/03_parnas_ron_spec_dependency_radius_dt_and_lean_v3_start_14Dec2026/PROTOCOL.md>
**Frozen date:** 12-14-2026 (`America/Los_Angeles`) — written prior to running the parser or Lean v3 checks.
**Budget:** `$0.00` paid API spend (read-only static parsing + CPU + local Lean 4.36.0).

## 1. Frozen Public Data Sources (Read-Only)

1. **VeriBench Gold Specifications (`n = 896` `.lean` files):** `/Users/brandomiranda/veribench/veribench_dataset/lean_src/veribench/` across all 33 public domain splits.
2. **VeriBench Agent-Authored Lean Files (`n = 368` `.lean` files):** `/Users/brandomiranda/veribench/veribench_dataset/generated_agents/`.

## 2. Strict Spec-Only Parsing Rule (Zero Proof-Body Inspection)

1. Strip Lean line comments (`-- ...`) and nested/block comments (`/- ... -/`).
2. Extract top-level declarations:
   - **Definitions/types (`D`):** `def`, `abbrev`, `structure`, `inductive`, `class`, `opaque`, `noncomputable def`, `partial def`.
   - **Specification statements (`S`):** `theorem`, `lemma`.
3. For every `theorem`/`lemma`, **keep ONLY its type signature prior to top-level `:=` and discard its proof body completely**, reflecting that Lean's kernel checks proofs mechanically while scalable oversight reads only the theorem statement and the definitions it references.
4. Also measure **spec-surface characters/lines** (definitions + theorem signatures) vs. **proof-body characters/lines** (stripped `:= ...` bodies of theorems/lemmas) to quantify how much text Lean's kernel already removes from human/LLM oversight.
5. Build the directed **Specification–Definition Dependency Graph** per file: edge $u \to v$ exists if declaration $u$'s spec/definition text contains local identifier $v \in D$ (whole-word token match, $v \neq u$).

## 3. Metrics & Pre-Registered DT-A1 Falsification Gate

For every theorem statement $v \in S$ in files with $N_{\text{def}} = |D| \ge 1$:
- Out-degree $\Delta_{\text{out}}(v)$, transitive read-cone size $|B(v)|$, causal depth $r(v)$, within-file read-cone fraction $f_{\text{file}}(v) = |B(v)| / N_{\text{def}} \in [0, 1]$, corpus-level read-cone fraction $f_{\text{corpus}}(v) = (1 + |B(v)|) / N_{\text{corpus\_decls}}$, and hub fan-in $\Delta_{\text{in}}(d)$.
- **DT-A1 (Within-file atomic access):** **FALSIFIED** if $f_{\text{file}}(v) > 0.10$ on $\ge 20\%$ of theorem statements.
- **DT-A1-Hierarchical (Cross-file / module-level sublinearity):** **SUPPORTED** if p95 $f_{\text{corpus}}(v) < 0.01$.

## 4. Lean 4 v3 Acceptance Criteria (`lean/SublinearOversight/LocalBall.lean`)

Pure Lean 4 (`leanprover/lean4:v4.36.0`), zero `sorry`/`admit`, zero unnamed `example`, `lake build` + `lean_check.py` exit `0` with `"outcome": "passed"` and axioms within `{propext, Classical.choice, Quot.sound}`.
