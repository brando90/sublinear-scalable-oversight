# Experiment 21 · Automatic Mathlib contracts · Evidence (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/21_mathlib_contract_extraction_start_30Dec2026/RESULTS_extraction.md>

**TLDR:** The full-file pass reconstructed 60/100 files. Unfolding linked more statements to the target in 56/100. All three earlier programs fit on 9/13 original interfaces.

[Results ledger](results.md) · [Companion document](https://docs.google.com/document/d/1wLJ41ROTbR4VeWjqYK3FSEDhF7QTF9ZZ-LT_8yrcHIc/edit)

## Which statements were recovered?

The full-file method looks up a fixed inventory of names, chooses an entry by spelling and aliases, then transforms elaborated statement types. It retains independent statements. Lean accepts the equality between the recovered predicate at the chosen original implementation and the original conjunction by reflexivity. This verifies reconstruction at one point. It cannot establish that a different implementation satisfies the requirements, that every intended constraint is listed or that the target is right.

* Originals had 60 `pass`, 12 `timeout`, 12 `universes`, 11 `source_error`, 2 `no_target`, 1 `inventory`, 1 `no_link`, 1 `residual`. 752 of 1,391 named statements in successful files reached the chosen function through direct or indirect references. Direct search found 218. The full panel lists 2,731 statements.
* P13b signature exports had 13 `source_error`, 12 `pass`, 1 `universes`. 76 of 106 named statements in successful files reached the chosen function through direct or indirect references. Direct search found 7. The full panel lists 461 statements.

Counts use the terminal compiler classification. Earlier source errors can mask later problems. Unfolding is compared with direct references on the same successes. Gains are counted over all 100 files. A link measures syntactic dependence, which can include irrelevant occurrences.

## Do the old programs fit?

| Panel | Archived model | Fits | Type mismatch | Candidate error | Type timeout | No contract |
|---|---|---:|---:|---:|---:|---:|
| original | Gemini 4 Neon Medium | 9 | 1 | 0 | 0 | 3 |
| original | GPT-6 Astra | 9 | 1 | 0 | 0 | 3 |
| original | Claude Opus 5.5 | 9 | 1 | 0 | 0 | 3 |
| export | Gemini 4 Neon Medium | 6 | 2 | 0 | 0 | 5 |
| export | GPT-6 Astra | 6 | 2 | 0 | 0 | 5 |
| export | Claude Opus 5.5 | 6 | 2 | 0 | 0 | 5 |

Each row has 13 tasks. The three families share tasks. 9/13 original and 6/13 export interfaces accept the whole trio. The original source predates the intentional omission. The export represents the edited signature list and can lose supporting declarations. This comparison measures portability of archived programs as written, without adapters or new searches. On `item028`, the selected function has type `ℤ → ℤ → Except MyPower.PowerError ℤ`. The program from Claude Opus 5.5 has type `ℤ → ℤ → ℤ`. An adapter would change the test.

The three [Experiment 19](../19_contract_aligned_3family_synthesis_and_soundness_closure_start_29Dec2026/PREREG.md) families each achieved 13/13 recall on hand-written contracts. These checks address a prerequisite for using the programs on the original files. Their results cannot estimate native recall.

## Reproduction

Lean 4.22.0 with Mathlib `79e94a093aff4a60fb1b1f92d9681e407124c2ca`, Python 3.11.6, NumPy 2.2.6, local arm64 CPU, one Lean thread per invocation, 120 seconds each. The theorem library stays on Lean 4.36.0. No model inference, training, scheduler or GPU use. New paid spend was $0.00. The recorder sums to 3116.081 seconds across completed original attempts, 108.838 across export attempts and 218.555 across candidate checks. These are sums of invocation wall times, excluding setup, controls and interrupted attempts. The summary's 2938.826 seconds cover only the resumed phase. There are no repeated timing trials.

Use the [pinned source packet](https://github.com/brando90/trustworthy-theorem-judges/tree/1e4c77cf166c5833db630064b93c7ac84a45e6f5) with its cached Lake dependencies. The [compiler](scripts/Extract21.lean) processes trusted Lean source and imports. Use an isolated environment for unfamiliar files. In the repository root, `python3 experiments/21_mathlib_contract_extraction_start_30Dec2026/scripts/run_exp21.py --workers 1 --out NEW_DIRECTORY` runs the controls and a new serial census. Timing-sensitive observations may differ. For an exact analysis of the archived run, use `python3 experiments/22_mathlib_statement_only_recovery_start_30Dec2026/scripts/verify_numbers.py` with optional `--ttj PATH` for input verification. The [protocol](PREREG.md) defines all pins and thresholds.

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] The full-file pass reconstructed 60/100 files. Unfolding linked more statements to the target in 56/100. All three earlier programs fit on 9/13 original interfaces.
