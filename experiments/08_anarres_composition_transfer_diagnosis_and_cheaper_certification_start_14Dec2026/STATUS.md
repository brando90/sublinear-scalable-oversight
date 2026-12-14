# Experiment 08 • Run record • 12-14-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/08_anarres_composition_transfer_diagnosis_and_cheaper_certification_start_14Dec2026/STATUS.md>

As of 12-14-2026 14:49:39 PST, COMPLETE. Measurements, review and deterministic verification finished.

| Item | Record |
|---|---|
| Clock | [Launch](logs/launch_time.txt) 12-14-2026 14:26:55 PST, end of verification 12-14-2026 14:49:39 PST (America/Los_Angeles) |
| Worker | Assigned personal-codex via codexd. Launch header recorded gpt-6.3-astra at ultra with full access. |
| Logs | Local transcript `experiments/08_anarres_composition_transfer_diagnosis_and_cheaper_certification_start_14Dec2026/logs/codexd_exp08.log` stays untracked. [Replay](logs/replay.txt) · [Tests](logs/pytest.txt) · [Build](logs/lake.txt) |
| Freeze | [0ecb988](https://github.com/brando90/sublinear-scalable-oversight/commit/0ecb988ce1baf5ba5a8d2fa93c5cfb145fb595b0) on origin/main before measurements. Public prior results known. |
| Inputs | Read-only Anarres 67e10457d40edca9efaaf5673f31fb3a83523ce0, 130 manifest files verified. No changes to the clone. |
| Work | Five forecasts, two holdouts, paired power and independent ranking plans, original four-cell certification on six permutation streams and a post hoc counterexample. Local CPU, no new training, $0.00 paid API spend. |
| Checks | After the review, 68/68 tests passed across Experiments 01–08, 18/18 here. Replay and figures regenerated with identical SHA-256 values. Numerical regression checks include the 128-prompt boundary, held-out label corruption, prefix invariance and census. Lean 4.36.0 default and explicit module builds passed, 3/3 declarations use allowed axioms. |
| Review | [One agy invocation](logs/light_qa_agy.txt) with gemini-4-neon-high, 1 model, 1 stage, exit 0, 14:40:17–14:48:59 PST. Signed-in client with provider keys unset. No concrete issues reported. |

During verification I widened the archived sample sizes before arithmetic and made an empty intersection force abstention until census. A fresh replay preserved the measured results. Two further archive consistency tests brought the reviewer's count of 16 tests to 18. The shared index could not fast-forward because local work diverged. Its local instructions and relevant fetched differences were read without modifying the checkout.

## How to resume

Start from main and follow the [reproduction commands](README.md#reproduce-on-cpu). Verify the pinned Anarres checkout before replay. The output folder contains the measured artifacts and [results.md](results.md) gives the decision limits. The requested review is complete. No restart or further review is pending. A study on fresh training runs would require a new protocol and compute budget.
