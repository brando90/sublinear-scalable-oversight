# Wave 4 native omission checkpoint · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/24_native_verina_omissions_start_30Dec2026/CKPT_wave4.md>

**TLDR:** All five toy controls passed. The paired panel is running.

Created: 12-30-2026 22:08 PST

Last updated: 12-30-2026 22:15 PST

## Goal
Test whether native satisfaction and independent disagreement hold on at least 40/50 omissions with zero clean flags.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. Preregistered at fd1a748 and froze 50 IDs at 17bc2a7. Lean 4.18.0 with pinned Mathlib. Three single-thread processes maximum, 90 s each.

## Results
5/5 controls. No final rates yet.

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Inspect saved task receipts in results/ and verify all 50 distinct IDs before publishing final counts.

## Brando to-do
None.

## Log
12-30-2026 22:08 PST -- Recorded Wave 3 baseline 2646c40 and fixed the design.
12-30-2026 22:09 PST -- Frozen 50 distinct VERINA IDs and signatures. No candidate generation.
12-30-2026 22:15 PST -- Fixed indentation on toy controls, repeated controls before any measured row and launched the fixed panel.
