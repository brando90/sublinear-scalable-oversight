# Experiment 21 · Automatic Mathlib contract extraction (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/21_mathlib_contract_extraction_start_30Dec2026/results.md>

**Status:** RUNNING (started 12-30-2026 17:08 CST)
**Last updated:** 12-30-2026 18:01 CST

| Phase | Status |
|---|---|
| Freeze and implementation | DONE |
| Controls | DONE |
| Census | IN PROGRESS |
| Verification | PENDING |

The [plan](PREREG.md) landed at ceebcfd before measurement. [Toy controls](results/census/controls.txt) recovered the hidden requirement and rejected the wrong function despite its compatible type.

Four local compiler workers hit resource contention. Of the first six completed inputs, two passed and four timed out. We kept all six outcomes, interrupted the unfinished invocations for items 007–010 and resumed at 007 with a single worker. Each compiler invocation retains the 120-second limit. No model inference, GPU job or paid spend.

**Interim check after 50 originals.** The full-file check passed on 25 of the first 50 originals. In 23 of those, unfolding local definitions revealed additional links. Final decisions await all files and type checks.

Full-file reconstruction passed on 60/100 originals. Unfolding added links in 56/100. Separately, 12/26 exports passed. Candidate checks are running.

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] Compiler census in progress.
