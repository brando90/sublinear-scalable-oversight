# Experiment 22 · Statement-only recovery (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/22_mathlib_statement_only_recovery_start_30Dec2026/results.md>

**Status:** RUNNING (started 12-30-2026 17:22 CST)
**Last updated:** 12-30-2026 18:01 CST

| Phase | Status |
|---|---|
| Pre-registration and implementation | DONE |
| Controls and recovery | IN PROGRESS |
| Verification | PENDING |

The [plan](PREREG.md) uses the failures of Experiment 21, whose original results remain fixed.

The plan landed at 79bcd6b. A first implementation did not descend into scoped commands and rejected references to generated lemmas even when they were unrelated to rewritten declarations. We interrupted it after [five provisional rows](results/initial/recovery.jsonl). The [correction](results/initial/fix.patch) handles scoped declarations and conservatively rejects dependencies on local reflexive equivalences. We added a scoped theorem to the fixture. The [controls](results/census/controls.txt) now show the full conjunction for arbitrary implementations and reject a missing name. Only the corrected implementation contributes to the follow-up census.

**Interim check after 50 originals.** The corrected method recovered 9 of the 25 failures among the first 50 originals. All timeouts remain in the recovery denominator. Final decisions await all files and type checks.

The corrected pass recovered 16/40 originals, bringing combined coverage to 76/100. The six additional candidate attempts are complete. Awaiting the other type checks.

**TLDR-end:** [sublinear-scalable-oversight: Wave 3] Recovery is running on completed failures.
