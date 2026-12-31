# Checking an omission against the original Lean contract · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/24_native_verina_omissions_start_30Dec2026/README.md>

**TLDR:** A program can have exactly the required type and still violate a retained requirement. Experiment 24 tests whether Lean can certify 40 of 50 supplied witnesses to missing input cases while flagging none of 50 intact contracts.

As of 12-30-2026, the [plan](PREREG.md) fixes the native task source, rule for choosing tasks, checks and thresholds. See the [protocol](PROTOCOL.md), [ledger](results.md) and [checkpoint](CKPT_wave4.md). The paper and technical report depend on this live evidence directory.

## Reproduction

First pass on 12-30-2026. The gate failed at 32/50 certificates, with 0/50 flags and 12/50 abstentions on intact contracts. For a recount from committed logs run the following from this directory.

~~~sh
python3 scripts/verify_numbers.py
~~~

For source verification, set VERINA to a clean [VERINA checkout](https://github.com/sunblaze-ucb/verina/tree/75c46698739ae00e81c46e973971e1bc61eaf461) at the pinned commit. Use an isolated copy for BUILD with the identical toolchain and manifest. Fetch its dependencies and Mathlib cache with Lake. For a fresh timing run set OUT to an empty existing directory. Keep the published run intact.

~~~sh
python3 scripts/verify_numbers.py --repo "$VERINA"
python3 scripts/run.py "$VERINA" "$BUILD" "$OUT" --controls
python3 scripts/run.py "$VERINA" "$BUILD" "$OUT"
python3 scripts/verify_numbers.py --out "$OUT" --repo "$VERINA" --write
~~~

The [inventory](inventory.json) and [generator](scripts/certificates.py) reproduce the Lean inputs. The run stores the full diagnostics and hashes of all probes and clean replays. Timeouts depend on load. A separate [shared-import replay](../26_shared_import_native_replay_start_30Dec2026/README.md) keeps all 50 pairs.

[Read the worked example](RESULTS_native_checks.md)
