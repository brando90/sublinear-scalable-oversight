# Experiment 22 checkpoint (12-30-2026)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/22_mathlib_statement_only_recovery_start_30Dec2026/CKPT_headers.md>

Created: 12-30-2026 17:22 CST
Last updated: 12-30-2026 18:01 CST

## Goal
Test statement-only recovery on the original files Experiment 21 could not process.
## What ran
Plan frozen at 79bcd6b. Streaming completed original failures. Same local Codex run, notification owner and $0.00 budget as Experiment 21.
## Results
Controls passed after the scoped-command correction. The initial five rows remain separate.
## Stuck / blocked
Nothing.
## Next steps
After both ledgers close, run the script with --combine-only and verify the pairing.
## Brando to-do
None.
## Log
12-30-2026 17:22 CST -- Recorded failure selection and the recovery protocol.
12-30-2026 17:29 CST -- Preserved the initial implementation diff and five rows. The corrected single worker is running locally.
12-30-2026 17:36 CST -- The corrected method recovered 9 of the 25 failures among the first 50 originals. All timeouts remain in the recovery denominator.
12-30-2026 18:01 CST -- The corrected pass recovered 16/40 originals, bringing combined coverage to 76/100. The six additional candidate attempts are complete. Awaiting the other type checks.
