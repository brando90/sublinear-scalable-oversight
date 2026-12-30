# Automatic Lean contract extraction from wild files (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/21_mathlib_contract_extraction_start_30Dec2026/PREREG.md>

**TLDR:** Freeze the following plan before running the extractor or scoring outputs. Can we substitute a proposed implementation into named theorem statements without writing a task-specific predicate? Does the implementation supplied in Experiment 19 even have the required type?

## Design and prior knowledge

This is a prospective analysis plan on existing test data. It is neither a new human study nor a fresh holdout. We know Experiments 16–20, their aggregate scores and the source formats. Before registration we inspected the first strict export (power with an exception wrapper) and the start of the first original (sum of digits with aliases). Keep both. No training, validation, human labels, model calls or sampling of files. No prompts, decoding, temperature, token caps, model variants, retries on outcomes or learned judge. The only intervention is deterministic Lean metaprogramming. Earlier prompts, models and decoding remain as recorded in Experiment 19's PREREG.md. No benchmark references change.

Use these fixed inputs, read only.

* The 100 original candidate files in brando90/trustworthy-theorem-judges at 1e4c77cf166c5833db630064b93c7ac84a45e6f5, selected by Experiment 86's stage1_wild100_untruncated.json (SHA-256 72999e91dc03d622d5edab7c2370d773b550be4d4125aad56a8f7b5c1549767b). Resolve candidate_file inside Experiment 09's main_rating_task packet. Use py_file only for the Python function name. Report the overlapping P11 subset using wild_slice40.json (a6426f95bb3228613e06f2d4f0401ea6ee6670756ac7f6de402145b9ba09b60c).
* Separately evaluate the 26 existing P13b signature exports (Experiment 18, wild_multithm_26_strict.json, SHA-256 74082a452035b5accb8db793557951241a762b85ec33d839689f0c16dcaa089e). These are derived from 26 of the originals, with 13 intentional omissions. Do not pool the panels. Use only lean_signatures, the theorem inventory, source linkage and the Python entry name for extraction. Never read a manual predicate, gold mutant, rating, defect label or model response to choose a target or construct a predicate.
* For the interface check only, after target selection, use the three frozen live19_p13b_contract_witness JSONL files at 3a83746895659fff312eb3163f6406877a8a2624, linked by item_id. Use the accepted defective cases from Gemini 4 Neon Medium, GPT-6 Astra and Claude Opus 5.5, 13 per family. No resynthesis or repairs.

## Frozen algorithm

1. Use the source packet's Lean and Mathlib 4.22.0 on local CPU. The oversight theorem library stays on Lean 4.36.0. Elaborate originals directly, preserving their imports. For the secondary export stress test prepend import Mathlib to the stored signatures, with no manual repairs. Exclude proof bodies as evidence. Provided proof placeholders are not defects. No example, anonymous declaration or theorem outside the frozen named inventory enters the contract. Require every listed theorem name to resolve uniquely to a local theorem, by full or unique suffix name. A source error, unresolved name, timeout or unsupported abstraction counts as failure. Record reasons, including absent constraints. Do not drop failures.
2. Take Experiment 16's identify_source_entry on the corresponding Python. Normalize by removing underscores, hyphens and spaces and lowercasing. Prioritize an exact local function name, then addition/removal of the benchmark prefix, then prog, then Experiment 16 suffix matches. Resolve ties by shortest normalized name then lexical full name. Follow simple local function aliases (constant or eta alias) to the underlying definition. No task overrides or choice by coverage.
3. Traverse elaborated statement types and local definition bodies, never theorem proofs. Replace the chosen constant by a fresh variable of the very same type, expanding dependent local definitions transitively. Imported declarations are fixed. Reject unsupported dependencies, residual target paths through unfolded definitions and malformed abstractions. Require a well-typed predicate on the variable and at least one syntactically dependent statement. Retain every named statement in a conjunction, including target-independent ones. Ask the kernel to accept reflexivity equating the predicate applied to the original with the original conjunction. Count a success only with clean compilation and no extra axioms beyond propext, Classical.choice and Quot.sound on this equality. This checks reconstruction at the original implementation. It cannot validate target choice, semantic relevance, completeness, Python equivalence or satisfaction by another implementation.
4. Ablate unfolding on the same resolved statements. Count a direct occurrence only when the chosen constant appears in the unexpanded type. A gain means at least one more linked statement after closure in a successful file. Keep counts for both definitions. This is an inclusion diagnostic, not an accuracy comparison.
5. Check zero-adaptation type compatibility by applying the reconstructed predicate to each frozen f_bug_lean as written (isolated names allowed, no adapters). Use the corresponding **original** file as primary interface, independent of export damage. Repeat on exports as a diagnostic. A type-correct application is a prerequisite, never a proof of satisfaction. Partition unsuccessful attempts into extraction failure and candidate-stage failure. Report separately any failure to elaborate the candidate itself. No new witness-recall claim.

## Decisions, statistics and cost

All gates concern this fixed census, higher is better. Suggested engineering thresholds test whether a large majority can avoid manual translation and whether indirect references matter. They are not deployment error guarantees.

| Gate | SUPPORTED exactly when |
|---|---|
| H21a, source coverage | At least 80/100 original files pass the kernel round trip |
| H21b, indirect references | At least 25/100 originals gain a linked statement under closure |
| H21c, interface portability | At least 11/13 original interfaces accept all three corresponding mutants |
| H21d, export fidelity | At least 21/26 signature exports pass the same round trip |

Otherwise report NOT_SUPPORTED, or NOT_ESTABLISHED if the run is interrupted or controls fail. No p-values, null tests or multiple-testing corrections. Report descriptive 95% percentile intervals for the four proportions from 10,000 task-cluster bootstrap draws, sorted task IDs, NumPy default_rng(20261230) reset per metric, whole tasks with replacement, file-weighted ratio, linear quantiles. These measure task mix sensitivity only. Family outcomes on one task are paired. No inference to independent corpora. Report compiler wall time as a single run, distinct from model inference and fleet costs.

Before the census validate on toy controls covering indirect references, unrelated statements, aliasing, incompatible types and a changed function that violates a recovered requirement. Keep the same decision rules if fixing implementation errors and document corrections in results.md. Maximum four simultaneous local processes, 120 seconds per Lean invocation. No GPU, remote scheduler, paid calls or new spend ($0.00). Preserve all completed rows if interrupted. Pin the analysis plan by Git commit, without post-hoc additions.

## ICML 2027 form answer on statistical analysis and p-hacking

**Yes for the paper.** The paper includes tests on newly collected model outputs, including paired Experiment 19 comparisons with Holm correction, and simulations. Experiment 21 reuses fixed files and model receipts with new deterministic compiler measurements and descriptive task resampling. Experiments 19 and 21 have pre-run Git plans. Experiment 18 includes a disclosed post-run revision and Experiment 20 is retrospective. We do not claim blanket prospective registration. No anonymous external registration URL is claimed. Keep author-identifying Git links out of the anonymous form.
