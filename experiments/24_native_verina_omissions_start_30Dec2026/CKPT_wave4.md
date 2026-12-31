# Wave 4 native omission checkpoint · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/24_native_verina_omissions_start_30Dec2026/CKPT_wave4.md>

**TLDR:** 32/50 certified omissions, 0/50 clean flags and 12/50 clean abstentions.

Created: 12-30-2026 22:08 PST

Last updated: 12-30-2026 22:35 PST

## Goal
Test whether native satisfaction and independent disagreement hold on at least 40/50 omissions with zero clean flags.

## What ran
Codex (personal-codex / codexd), sole writer and notifier. Local CPU, no cluster jobs, no model inference for data, zero paid budget. All controls and 50 paired runs finished. Source and receipt checks passed.

## Results
H24 NOT_SUPPORTED. 32/50 certified omissions, 0/50 clean flags and 12/50 clean abstentions. See [results](results.md).

## Stuck / blocked
No active jobs on a cluster.

## Next steps
1. Reproduce the stored counts with `python3 experiments/24_native_verina_omissions_start_30Dec2026/scripts/verify_numbers.py`. No job remains to harvest.

## Brando to-do
None.

## Log
12-30-2026 22:08 PST -- Recorded Wave 3 baseline 2646c40 and fixed the design.
12-30-2026 22:09 PST -- Frozen 50 distinct VERINA IDs and signatures. No candidate generation.
12-30-2026 22:15 PST -- Fixed indentation on toy controls, repeated controls before any measured row and launched the fixed panel.
12-30-2026 22:21 PST -- Checkpointed 22 pairs and recorded technical failures without replacing them.
12-30-2026 22:35 PST -- Completed 50 pairs and verified the aggregate against the pinned source.
