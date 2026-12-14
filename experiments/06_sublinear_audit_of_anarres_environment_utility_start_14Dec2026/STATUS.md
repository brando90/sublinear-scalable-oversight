# Experiment 06 run status • 12-14-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/STATUS.md>

**TLDR:** Complete. All 27 tests passed, Lean built successfully and the single Gemini review led to four corrections. The pre-registered results stayed unchanged.

## Run record

| Item | Verified details |
|---|---|
| Start and end of experiment checks | 12-14-2026 13:11:35 to 13:32:45 PST, America/Los_Angeles (21 min 10 s) |
| Dispatch | Account `personal-codex`, CLI `codexd`, tmux `sso_exp06_codex` per launcher. Worker effort was not independently metered. |
| Local worker transcript | `experiments/06_sublinear_audit_of_anarres_environment_utility_start_14Dec2026/logs/codexd_exp06.log` (outside Git) |
| Source | Read-only Anarres at `67e10457d40edca9efaaf5673f31fb3a83523ce0`. [Input checksums](results/input_provenance.json) cover 68 Anarres and 10 local files. |
| History | [Pre-registration](https://github.com/brando90/sublinear-scalable-oversight/commit/90a2d705bc3999e3b863820d883ae9c2d0034a68) before measurement, then [initial results](https://github.com/brando90/sublinear-scalable-oversight/commit/ea44eacf19aa13524823839ee79a12bb53633945) before review. |
| Compute | Local Apple silicon CPU, $0.00 paid API spend. No training or new model grading. |

The release inspector, split checks, 10,000 validation and 10,000 test permutations, whole-environment enumeration, Vero checks, dependency and judge scenarios, figure and six-study report completed. [All 27 tests](logs/pytest.txt) for Experiments 01–06 passed after corrections. `lake build` succeeded. [Four new declarations](results/lean_check.json) passed the axiom check.

## Light QA

**1 model, 1 stage.** One [agy review](logs/light_qa_agy.txt) ran from 13:21:10 to 13:29:15 PST on 12-14-2026 and exited successfully. The requested model was `gemini-4-neon-xhigh`. The CLI did not independently attest the backend. All four findings were addressed in the [results](results.md). We quantified prompt reuse, distinguished the uniform-mixture refit, checked both Vero gates including the integrity failure, and limited the certificate claim to the forecast winner. The initial manifest had 63 upstream files (the raw review says 62). Five more support the added diagnostics. Three regression tests were added. Both CSV files match the initial results byte for byte.

## Resume

No work remains queued. To reproduce, follow the [commands](README.md#reproduction) from the repository root with the pinned read-only checkout. The runner verifies hashes before replay. Compare the regenerated files with the committed results and rerun the tests and Lean build. The one requested model review is complete.
