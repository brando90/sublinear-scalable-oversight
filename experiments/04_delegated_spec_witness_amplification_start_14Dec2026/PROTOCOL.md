# Pre-Registered Protocol: Experiment 04 (`04_delegated_spec_witness_amplification_start_14Dec2026`)

**Doc link:** <https://github.com/brandomiranda/sublinear-scalable-oversight/blob/main/experiments/04_delegated_spec_witness_amplification_start_14Dec2026/PROTOCOL.md>
**Frozen date:** 12-14-2026 (`America/Los_Angeles`) — written prior to running Prototype A or Prototype B.
**Budget:** `$0.00` paid API spend (`seed = 20261214`, `n_trials = 5,000`).

## Prototype A: Bidirectional Requirement-to-Spec Pointer Audit (`n = 50` Real Multi-Theorem VeriBench Lean Files)

- **Data:** First `50` sorted public VeriBench gold Lean 4 files in `/Users/brandomiranda/veribench/veribench_dataset/lean_src/veribench/` containing `>= 6` theorem statements (signatures only, proof bodies stripped).
- **Fault injections ($B = 1$ Regime B defect):**
  1. **Silent omission:** Agent drops 1 required theorem from its emitted theorem list `X` (`|X| = K - 1`).
  2. **Duplicate-alias spoofing** (exact TAU Lec 12 Algorithm 2 *Click-Distinctness* attack): Agent emits `|X| = K` theorems by duplicating an existing theorem in place of the dropped requirement.
- **Auditors compared at `q ∈ {1, 2, 3, 5, 10}` (`n_trials = 5,000`, `seed = 20261214`):**
  1. **Raw uniform sampling of `X`:** Inspects $q$ random agent-emitted theorems (cannot detect a dropped requirement at all: `0.0%` detection!).
  2. **TAU Lec 12 Bidirectional Pointer Table (`T <-> X`):** Agent commits to requirement table `T` (size `K`) with forward pointers `T[i] -> X[j]` and back-pointers `X[j] -> T[i]`; verifier samples $q$ entries from `T` and checks round-trip consistency `back(fwd(i)) == i`.
  3. **Error-Amplified Cross-Check Table (TAU + Pairwise/Block Consistency Witness):** Each requirement entry is additionally paired with a cross-reference hash/invariant check against a random subset of dependent specs (`k_amp = 4` cross-checks per requirement), amplifying 1 missing/spoofed entry into $\varepsilon_{\text{amp}} \ge 0.25$ locally failing witness entries.

## Prototype B: Behavioral Mutant-Killing Spec-Witness Amplification (`n = 16` Real Pure-Python VeriBench Functions)

- **Data:** `16` real pure-Python functions from `/Users/brandomiranda/veribench/veribench_dataset/py_src/{cs_set,easy_set}/` (AST-verified side-effect-free, SHA-256 recorded), paired with explicit multi-clause behavioral specifications (2–3 independent clauses each, e.g., sorting = `is_sorted ∧ is_permutation`, max/min = `in_list ∧ dominates_all`, etc.).
- **Measurement:**
  - For each function, evaluate a deterministic suite of semantic code mutants (`10` distinct behavioral mutants per function = `160` total mutants) across `50` deterministic test inputs (`seed = 20261214`).
  - Measure:
    1. `kill_rate_full`: fraction of semantic mutants killed by the full specification.
    2. `empirical_amplification_1_over_E`: when **1 critical spec clause is silently omitted** (e.g., dropping `is_permutation` while keeping `is_sorted` so Lean still proves 100% of the weakened spec!), the fraction of semantic mutants that **illegally survive** the weakened spec while violating the true program.
  - Plug the empirical $1/E$ directly into Experiment 01's Lean-checked theorem `error_amplification_restores_sublinear` (`Core.lean`) to compute the exact sublinear number of random mutant-witness queries $q$ needed for $\ge 99\%$ detection of a single silent spec weakening.
- **Pre-registered success gate:** Prototype B **SUPPORTED** if mean empirical amplification $1/E \ge 0.10$ across the `16` real VeriBench functions (yielding $O(1)$ sublinear witness query complexity $q \le 70$ for $\ge 99\%$ detection regardless of total spec suite size $N$).
