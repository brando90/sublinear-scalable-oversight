# Blinded proposer results · 12-31-2026

**As of 12-31-2026.** Offline implementation verified. Held-out experiment WIP and NOT_ESTABLISHED.

## Implementation checks

The standard-library suite passed **31/31 tests** on local CPU with Python 3.11.6. The command-line round trip validated 50 synthetic pairs and produced 100 packets, one case per packet. Synthetic diff, hidden-witness, reused-family and answer markers each blocked export. Known family reuse also blocked export through the metadata gate. The suite checked duplicate records, stale receipts, incomplete flag certificates and separate abstention accounting.

The hand-counted threshold fixture returned 40/50 discoveries, 0/50 false flags, 1/50 omission abstentions and 5/50 intact abstentions. Ten omissions were misses, including the one abstention. Individually substituting 39 discoveries, one false flag, or six intact abstentions failed the joint threshold. These are deterministic assertions on synthetic decisions, with no model, Lean execution, sampling interval, or scientific inference. See the [fixture and tests](test_blinded_proposer.py).

## Scientific outcome

**NOT_ESTABLISHED.** Zero held-out cases ran. The [12-30-2026 replay receipt](../26_shared_import_native_replay_start_30Dec2026/results.md) describes 40/50 certificates, 0/50 intact flags and 4/50 intact abstentions on the earlier inspected panel with supplied witnesses. The [dated Wave 4 review](../../paper_latex_and_notes/icml2027_paper/qa_logs/wave4_light_qa_12-30-2026.md) documents the proof reuse and what the earlier search saw. At source `af0ba9a2ecd16fc151ad7d1b16e31abaa6b9146f`, the [project README](../../README.md) still lists the fresh panel as proposed. The source tree and these dated receipts supplied no frozen fresh panel, cross-exposure family inventory or independent eligibility receipts for this experiment. The inspected panel is ineligible.

The remaining gate requires the coordinator to freeze 50 independently established nonredundant omissions with 50 matched intact controls, their family-history and eligibility receipts, and the independent verification settings and pre-existing evidence. After that, the next offline command checks the manifest's structure and declared eligibility.

```sh
python3 -B experiments/29_blinded_proposer_start_31Dec2026/blinded_proposer.py preflight wave5_eligible_panel.json
```
