# Experiment 22 · Reconstructing failed files from headers · Evidence (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/22_mathlib_statement_only_recovery_start_30Dec2026/RESULTS_headers.md>

**TLDR:** The second route recovered 16/40 failures, bringing coverage to 76/100 files. On 9/13 tasks all three unchanged programs fit the native interface.

[Results ledger](results.md) · [Companion document](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit)

## Recovery conditional on the original failure

| Initial reason | Files | Recovered | Outcomes on the second pass |
|---|---:|---:|---|
| `inventory` | 1 | 0 | 1 `inventory` |
| `no_link` | 1 | 0 | 1 `wrapper` |
| `no_target` | 2 | 0 | 2 `no_target` |
| `residual` | 1 | 0 | 1 `residual` |
| `source_error` | 11 | 3 | 3 `pass`, 2 `inventory`, 2 `parse`, 1 `axioms`, 1 `no_target`, 1 `polymorphic_target`, 1 `timeout` |
| `timeout` | 12 | 6 | 6 `pass`, 2 `inventory`, 2 `wrapper`, 1 `axioms`, 1 `header_error` |
| `universes` | 12 | 7 | 7 `pass`, 2 `wrapper`, 1 `axioms`, 1 `header_error`, 1 `polymorphic_target` |

The second route recovered 501 additional named statements. Of these, 213 reached the chosen implementation, including 89 directly. Across both routes, 965 of 1,892 named statements in successful files reached the chosen function through direct or indirect references. Direct search found 307. The full panel lists 2,731 statements.

The [parser](scripts/Headers22.lean) keeps definitions, scopes and binders. It checks each proposition T inside a reflexive equivalence, then removes the wrapper and permits fresh theorem universe parameters. The [control](tests/Control.lean) checks the intended conjunction for arbitrary functions. In the corpus this method checks the re-elaborated headers. It cannot show that every original environment gives the same proposition. Dependencies on rewritten local theorems, unsupported targets, missing inventory entries and timeouts still count as failures. Recovered timeouts could reflect machine load. Several changes happened together, so their individual effects are unknown.

## Three-way compatibility after both routes

| Panel | Archived model | Fits | Type mismatch | Candidate error | Type timeout | No contract |
|---|---|---:|---:|---:|---:|---:|
| combined | Gemini 4 Neon Medium | 9 | 2 | 1 | 0 | 1 |
| combined | GPT-6 Astra | 9 | 2 | 1 | 0 | 1 |
| combined | Claude Opus 5.5 | 10 | 2 | 0 | 0 | 1 |

Two [compiler diagnostics](results/census/candidate_errors.jsonl) illustrate why compilation and type mismatch are separate outcomes. On `item010` the Gemini and Astra programs use `String.ofList`, which was unknown in this Lean 4.22.0 environment. Even though the checker printed a compatible type after error recovery, the runner discarded that signal because compilation failed. On `item006` all three programs compiled but their integer signatures did not match the selected input and exception types.

There are 13 omissions and 39 archived programs. No fitting or proof search took place. We took the first successful extraction for each task and required all three programs to type-check unmodified. We carried unrecovered files as misses. Passing this step does not establish satisfaction of the contract.

## Reproduction

Lean 4.22.0 with Mathlib `79e94a093aff4a60fb1b1f92d9681e407124c2ca`, Python 3.11.6, NumPy 2.2.6, local arm64 CPU, one Lean thread per invocation, 120 seconds each. The theorem library stays on Lean 4.36.0. No model inference, training, scheduler or GPU use. New paid spend was $0.00. Summed invocation wall time was 422.962 seconds for corrected recovery and 22.195 seconds for additional type checks. This excludes setup, controls, provisional attempts and time waiting for the first ledger.

Run `python3 experiments/22_mathlib_statement_only_recovery_start_30Dec2026/scripts/run_exp22.py --out NEW_DIRECTORY` against the first archived ledger with the same external packet as [Experiment 21](../21_mathlib_contract_extraction_start_30Dec2026/RESULTS_extraction.md). The run used one additional worker with `--stream` as the first ledger grew. The pairing check requires its final failure list in order. Run `python3 experiments/22_mathlib_statement_only_recovery_start_30Dec2026/scripts/verify_numbers.py` to check the committed results offline. [The verifier](scripts/verify_numbers.py) independently computes all seven decisions, intervals and accounting identities.

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] The second route recovered 16/40 failures, bringing coverage to 76/100 files. On 9/13 tasks all three unchanged programs fit the native interface.
