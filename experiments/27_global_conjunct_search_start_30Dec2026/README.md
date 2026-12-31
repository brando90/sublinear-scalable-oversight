# Witness search without supplied test answers · 12-30-2026

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/27_global_conjunct_search_start_30Dec2026/README.md>

**TLDR:** Study 27 removes a whole requirement across all inputs, then searches for a violating program. The [plan](PREREG.md) and [protocol](PROTOCOL.md) freeze the proposals and decision rules. See [results](results.md) and [checkpoint](CKPT_search.md).

## Reproduction on 12-30-2026

From this directory, run the first command on the saved evidence or the second with the [pinned source tree](../24_native_verina_omissions_start_30Dec2026/README.md#reproduction). The third starts a new run in an empty OUT directory and never overwrites published receipts. Group timeouts depend on local load.

~~~sh
python3 scripts/verify_search.py
python3 scripts/verify_search.py --repo "$VERINA"
python3 scripts/search.py "$VERINA" "$BUILD" "$OUT"
python3 scripts/verify_search.py --out "$OUT" --repo "$VERINA" --write
~~~

[The search order](results/proposals.json) uses one-based input and constant indices. The [per-candidate logs](results/logs.json.gz) are gzip-compressed JSON keyed by those IDs. The original, partial snapshot contains probe diagnostics only. No probe by itself counts as evidence.

[Why the deadline matters](RESULTS_deadlines.md)
