# Blinded requirement-omission proposer protocol · 12-31-2026

**As of 12-31-2026.** This preregistration covers the interface prerequisite for the fresh test proposed in the [project README](../../README.md). The scientific outcome is pending.

## Question and split

Can the proposer identify a real gap in a formal specification when it sees only the public task brief and the contract under review? The published [40/50 replay](../26_shared_import_native_replay_start_30Dec2026/results.md) used supplied witnesses on the already inspected panel. It provides historical context and is ineligible for this test.

Use a held-out test of 50 fresh, independently established nonredundant requirement omissions and 50 matched intact controls. Use 50 distinct task families with one pair per family, including one single-requirement deletion and one independently checked intact contract. Match the pair on source, task and public brief. Before evaluation, the coordinator records the canonical task family mapping, screens it against all prior exposures including train, validation and earlier tests, freezes the complete panel and checks the pairing, integrity and nonredundancy receipts. The coordinator freezes the verification settings, reference witnesses and proposer settings before any proposals. Synthetic validation fixtures remain outside this test.

## Proposal and verification

- Present one version per fresh proposer session. Give it an opaque case identifier, the public brief and the candidate contract. Keep the paired version, family mapping, labels, reference, diff, verification receipts, witnesses and test answers outside the proposer session. Use a fixed instruction and one final submission per case.
- Before exporting any packet, check all entries for eligibility, reused families, restricted fields, diff syntax and planted leak canaries. Independently inspect the content and source provenance for leaks and aliases the automatic checks cannot recognize.
- Record a proposed missing requirement and an independently constructed candidate witness, a completed attempt with no candidate, or an abstention. Freeze the responses before adjudication.
- Independently adjudicate each case. Count a flag only when the candidate is associated with the submitted proposal and the Lean kernel confirms all retained obligations, admissibility of the input, and violation of the independently specified withheld requirement. The verifier applies the corresponding check to the intact contracts and reports a decision on each. Use trusted verifier receipts. Fixed-input interface tests exercise receipt handling without running Lean.
- Report discoveries and omissions missed out of 50, false flags out of 50 intact controls, and abstentions separately for each arm. Abstentions include unsupported cases, timeouts, missing responses or missing receipts. An omission abstention is also a miss. An intact abstention never becomes a clear case. A checked no-flag decision requires a completed attempt and adjudication. Include all eligible cases in the denominator.
- The scientific gate requires at least 40/50 discoveries, 0/50 false flags and at most 5/50 intact abstentions, jointly. These are fixed panel counts. Higher discoveries and lower false flags and abstentions are better. No sampling interval or significance test is specified. An unavailable or ineligible panel leaves the scientific outcome NOT_ESTABLISHED.

## Local implementation checks

Use a deterministic 100-case synthetic fixture with synthetic diff, witness, family-reuse and answer canaries. Check that contamination prevents export, paired items are delivered individually, malformed or mismatched receipts are rejected, and counters and fixed thresholds agree with hand-counted expectations. Pass the interface check only if all deterministic tests pass. This wave uses local Python on CPU and no proposer model, judge, paid compute or new real outcomes. The live budget and model pins are for the coordinator to freeze under existing authorization before any real evaluation.
