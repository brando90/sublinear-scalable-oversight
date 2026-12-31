# Native verification with shared imports · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/26_shared_import_native_replay_start_30Dec2026/README.md>

**TLDR:** Does the same verifier recover most technical misses when Lean loads each import group once and the parser accepts decimal strings?

As of 12-30-2026 the [protocol](PROTOCOL.md), [results](results.md) and [checkpoint](CKPT_replay.md) remain live dependencies of the paper and report.

On 12-30-2026 the replay certified 40/50 omissions, with 0/50 flags and 4/50 abstentions on intact contracts. From this directory the first command checks the committed logs. Supply the same VERINA and BUILD paths as in [Study 24](../24_native_verina_omissions_start_30Dec2026/README.md#reproduction). Use a separate empty OUT directory for a new run.

~~~sh
python3 scripts/verify_replay.py
python3 scripts/verify_replay.py --repo "$VERINA"
python3 scripts/replay.py "$VERINA" "$BUILD" "$OUT"
python3 scripts/verify_replay.py --repo "$VERINA" --out "$OUT" --write
~~~

[Read the worked example](RESULTS_replay.md)
