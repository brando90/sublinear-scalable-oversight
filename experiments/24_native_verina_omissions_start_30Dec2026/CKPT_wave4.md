# Wave 4 native omission checkpoint · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/24_native_verina_omissions_start_30Dec2026/CKPT_wave4.md>

**TLDR:** The manifest is fixed before generation.

Created: 12-30-2026 22:08 PST

Last updated: 12-30-2026 22:09 PST

## Goal
Test whether native satisfaction and independent disagreement hold on at least 40/50 omissions with zero clean flags.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Selected 50 tasks from 189 at the pinned Git tree 708c1461. Registration fd1a748.

## Results
42/50 have a supplied proof block under the lexical rule. No Lean outcomes yet.

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Recheck the frozen panel with `python3 experiments/24_native_verina_omissions_start_30Dec2026/scripts/inventory.py ~/pass-tests-fail-proofs-/verina`. Run controls first.

## Brando to-do
None.

## Log
12-30-2026 22:08 PST -- Recorded Wave 3 baseline 2646c40 and fixed the design.
12-30-2026 22:09 PST -- Frozen 50 distinct VERINA IDs and signatures. No candidate generation.
