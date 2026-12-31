# Checking the timed-out proofs in smaller groups · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/28_partitioned_search_replay_start_30Dec2026/README.md>

**TLDR:** This follow-up replays the fixed universal obligations lost to one group timeout. See the [plan](PREREG.md), [protocol](PROTOCOL.md), [results](results.md) and [checkpoint](CKPT_partition.md).

[How the search exposed a missing array length requirement](RESULTS_empty_array.md)

## Reproduction on 12-30-2026

The offline recount first checks Study 27, then replaces only the specified proof sides. To verify exact source hashes or reproduce the replay, use the [VERINA and BUILD paths from Study 24](../24_native_verina_omissions_start_30Dec2026/README.md#reproduction) and start with an empty OUT directory. Run these commands from this study folder.

~~~sh
python3 scripts/verify_partition.py
python3 scripts/verify_partition.py --repo "$VERINA"
python3 scripts/partition.py "$VERINA" "$BUILD" "$OUT"
python3 scripts/verify_partition.py --out "$OUT" --repo "$VERINA" --write
~~~

[Replayed proof receipts](results/universal.json.gz) contain only the replaced half, in the same order as the [frozen proposals](../27_global_conjunct_search_start_30Dec2026/results/proposals.json). The original points and untouched cases remain in Study 27.
