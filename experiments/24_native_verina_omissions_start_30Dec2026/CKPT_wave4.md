# Wave 4 native omission checkpoint · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/24_native_verina_omissions_start_30Dec2026/CKPT_wave4.md>

**TLDR:** 17 of the first 22 completed pairs passed. Five failures remain in the denominator.

Created: 12-30-2026 22:08 PST

Last updated: 12-30-2026 22:21 PST

## Goal
Test whether native satisfaction and independent disagreement hold on at least 40/50 omissions with zero clean flags.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Arm64 Mac, Lean 4.18.0. Plan fd1a748, manifest 17bc2a7, controls 67cd0e3. Study 25 registered at aa1ee28.

## Results
17/22 completed certificates, three tasks timed out, one quoted integer failed extraction and one violation was unresolved. Eight tasks without a proof are still in the denominator of 50.

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Finish the census and run `python3 experiments/24_native_verina_omissions_start_30Dec2026/scripts/verify_numbers.py --repo ~/pass-tests-fail-proofs-/verina --write`.

## Brando to-do
None.

## Log
12-30-2026 22:08 PST -- Recorded Wave 3 baseline 2646c40 and fixed the design.
12-30-2026 22:09 PST -- Frozen 50 distinct VERINA IDs and signatures. No candidate generation.
12-30-2026 22:15 PST -- Fixed indentation on toy controls, repeated controls before any measured row and launched the fixed panel.
12-30-2026 22:21 PST -- Checkpointed 22 pairs and recorded technical failures without replacing them.
