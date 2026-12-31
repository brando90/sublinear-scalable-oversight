# Can a checker find a witness after an entire requirement disappears? · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/27_global_conjunct_search_start_30Dec2026/PREREG.md>

**TLDR:** Search public inputs and fixed type-specific constants without test answers. Check each witness against all retained requirements.

## Prior information and question

The 12-30-2026 results of [Study 26](../26_shared_import_native_replay_start_30Dec2026/results.md) are known. A supplied input and wrong answer sufficed for 40/50 point omissions on the replay. For a different intervention, dropping the left member of an outer conjunction everywhere, the same supplied pair yielded five certificates among the 34 confirmed conjunctions in the 50-task panel. We inspected those counts, the names of the five tasks, the return types and earlier diagnostics. This motivated the design. This is a within-panel engineering test. There is no independent holdout. No inputs or candidates have been generated or scored for this search.

Can a generic finite search both recover most of those five certificates and add at least five others without receiving test answers? The hypothesis is deliberately about the number of certificates. We cannot tell in advance which conjuncts are redundant. Neither sensitivity to genuine defects nor prevalence can be inferred.

## Panel and observations

Use the exact [Study 24 inventory](../24_native_verina_omissions_start_30Dec2026/inventory.json), VERINA Git revision 75c46698739ae00e81c46e973971e1bc61eaf461. Use one test split and no train or validation split. Attempt exactly those tasks with outer = True in the [frozen paired ledger](../26_shared_import_native_replay_start_30Dec2026/results/pairs.csv) at f9ab835. Keep all 50 for the panel yield, the 34 eligible tasks for search yield, and five previously witnessed and 29 other eligible tasks for recovery and new certificates. No task substitution. Do not mark ineligible controls as evaluated. Keep all unproved, malformed, missing, timed out or unsupported cases as zero yield. No API, LLM, prompts, model variants, decoding settings, human labels, training or sampling.

For Q = L ∧ R at the outermost definitional reduction, remove L globally. The candidate generator may use **only** the signature and the first three public input dictionaries in order (fewer if unavailable). Strip the expected and unexpected fields before generation. No output from the reference, name-specific edits, alternate points, feedback or retrieved answer may guide the proposal list. The checker may see all original Lean definitions and available source satisfaction proofs. For each input try the following constants in order, using exactly the declared return type.

| Type | Alternatives |
|---|---|
| Bool | false, true |
| Nat | 0, 1, 2, 3 |
| Int | −1, 0, 1, 2 |
| String | empty string, a, 0, single space |
| Array Int | #[], #[0], #[1], #[0,1] |
| List Nat | [], [0], [1], [0,1] |
| Int × Int, with or without parentheses | (0,0), (0,1), (1,0), (1,1) |
| Option Nat | none, some 0, some 1, some 2 |

Run the entire Cartesian product per task, including any duplicates. Record the first success by the stated order. The program returns that constant at the proposed point and calls the native reference elsewhere. The original contract and implementation are available for certification. One program does not have to work across different tasks.

## Certificate and controls

Use the Study 26 isolated Lean 4.18.0 driver, the same generator and generic tactics. Use typed decimal conversion for input fields as in Study 26. Remove the expected-value check completely. A certificate requires a kernel proof of R for **all** in-domain inputs and proof of the outer conjunction. Require independent proofs of the domain at the proposed point, disagreement with the reference and violation of Q there without using the satisfaction theorem. Recheck the exact same candidate against intact Q. A flag requires full intact satisfaction and the independent point proofs. A rejection requires a proof refuting intact satisfaction, otherwise abstain. For an eligible task, aggregate each indicator by any candidate, with flag taking priority over rejection. Zero flags is structural. No admitted proofs, custom axioms, native_decide, per-task repairs or changing tactics. Credit only clean replays under the three standard axioms. Before data, check that changing the stripped fields leaves the proposal list unchanged and test successful deletion, violation of a retained requirement and two distinct legal outputs on toys. Use the same environment isolation control. Disclose any implementation fixes.

## Decisions

H27a requires ≥3/5 previously witnessed deletions and zero flags among 34 intact contracts. H27b requires ≥5/29 additional certified deletions and zero flags. SUPPORTED on reaching the stated threshold, NOT_SUPPORTED on missing it and NOT_ESTABLISHED on a failed control or interruption. Report both, counts for 34 and 50, total attempted candidate slots, task-level abstentions, and first successful input index (1 to 3) among successes. Higher yield and lower flag and abstention counts are better. Exact counts only. No population inference, p-values, multiplicity adjustments or resampling. No assumption that every deletion changes semantics.

Local CPU only, serial one-thread compiler, 300 seconds per invocation group with at most 18 minutes total, no cluster or paid compute ($0.00). Retain partial receipts on interruption.

## ICML 2027 form

**Yes.** The paper analyzes new judgments and synthetic data. This follow-up on known tasks uses fixed descriptive criteria, with no new statistical tests. Git registration precedes this search but follows the five supplied witnesses. Registration is partial across the paper. No anonymous external registration is claimed.
