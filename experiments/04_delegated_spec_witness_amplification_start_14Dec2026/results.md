# Experiment 04 Results: Delegated-Computation Specification-Witness Amplification (Regime B $\to$ Regime A)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/04_delegated_spec_witness_amplification_start_14Dec2026/results.md>
**Date:** 12-14-2026 (`America/Los_Angeles`)
**Spend:** `$0.00` paid API spend (`seed = 20261214`, `n = 5,000` trials per point)
**Protocol:** [`PROTOCOL.md`](PROTOCOL.md) | **Receipt:** [`results/exp04_spec_witness_results.json`](results/exp04_spec_witness_results.json) | **Figure:** [`figures/exp04_spec_witness_amplification.png`](figures/exp04_spec_witness_amplification.png)

## 1. Prototype A: TAU Lec 12 Bidirectional Requirement-to-Spec Pointer Table (`n = 50` Real VeriBench Lean Files)

Across `50` real multi-theorem public VeriBench gold Lean 4 files (mean `K = 17.3` theorem statements/file, range `6–50`; `n = 5,000` trials/point, metric = detection probability in `[0, 1]`, higher is better):

| Queries $q$ | Raw Sampling of `X` (1 Dropped Spec) | Raw Sampling of `X` (1 Duplicate Alias) | TAU Lec 12 Bidirectional Pointer (`T <-> X`) | TAU Pointer + $k=4$ Cross-Check |
|---:|---:|---:|---:|---:|
| 1 | `0.000` | `0.000` | `0.089` | `0.367` |
| 3 | `0.000` | `0.060` | `0.255` | `0.679` |
| 5 | `0.000` | `0.141` | `0.369` | `0.798` |
| 10 | `0.000` | `0.366` | `0.586` | `0.922` |

- **Takeaway:** Sampling only from an agent's emitted theorem list `X` is **blind (`0.0%`)** to silently omitted requirements. Requiring an agent-committed bidirectional requirement table `T <-> X` (TAU Fall 2014 Lecture 12 Algorithm 2) with local cross-checks lifts detection to **`92.2%`** at $q = 10$.

## 2. Prototype B: Behavioral Mutant-Killing Spec-Witness Amplification (`n = 16` Real VeriBench Python Tasks, `160` Mutants)

- **Tasks (`16` AST-verified pure functions from `veribench_dataset/py_src/{cs_set,easy_set}/`):** `7` real sorting algorithms (`bubble_sort`, `insertion_sort`, `merge_sort`, `quick_sort`, `selection_sort`, `heap_sort`, `counting_sort`), `binary_search`, `linear_search`, `1_MyAdd`, `2_MyMax`, `33_MyMinimum`, `16_MyFactorial`, `18_MyFibonacci`, `21_is_palindrome`, `39_triple_all`.
- **Full-spec kill rate:** **`160/160 (100.0%)`** of semantic mutants killed across `50` deterministic inputs/task.
- **Empirical amplification on 1 silently dropped spec clause (`B = 1`, e.g., dropping `is_permutation` while keeping `is_sorted`):** **`100/160 = 62.5%`** of semantic mutants illegally survive the weakened spec (`1/E = 0.625`, `E = 2`) — pre-registered gate (`>= 10%`) **`SUPPORTED`**.
- **Direct connection to Lean 4 v1 (`Core.lean` `error_amplification_restores_sublinear`):** Substituting `E = 2` (noiseless mutant oracle `s/D = 1`, `t = 7`) guarantees **`>= 99.2%` (`1 - 1/128`)** detection of a single silent spec weakening in **`q = 14` random mutant-witness checks**, completely independent of total specification suite size $N$.
