# Blinded requirement-omission proposer · 12-31-2026

**As of 12-31-2026.** The offline interface passed synthetic checks. The held-out experiment is WIP and its scientific outcome is NOT_ESTABLISHED. See the [preregistration](PROTOCOL.md) and [results](results.md).

## Reproduce the local checks

From the repository root, run the standard-library suite. It generates the 100 synthetic cases in a temporary directory inside this experiment and exercises the command-line workflow.

```sh
python3 -B experiments/29_blinded_proposer_start_31Dec2026/test_blinded_proposer.py -v
```

## Coordinator workflow

The commands below expect the coordinator's frozen inputs and an empty destination path. `preflight` checks structure, roster, declared eligibility, family reuse, diff syntax and canaries. Run it only after the coordinator has checked the referenced receipts and reviewed both public texts for inadvertent disclosures. Keep the manifest and the complete prepared directory in the coordinator environment.

```sh
interface=experiments/29_blinded_proposer_start_31Dec2026/blinded_proposer.py
python3 -B "$interface" preflight wave5_eligible_panel.json
python3 -B "$interface" prepare wave5_eligible_panel.json wave5_packets
```

After `prepare` succeeds, render each selected packet using `request`. The example ID below stands for the one opaque case ID selected by the coordinator. Send only the emitted JSON to a fresh proposer session with no access to files, prior conversations, or the other member of the pair. Capture one final response per case. The command renders the request locally.

```sh
python3 -B "$interface" request wave5_packets/case-0123abcd.json
```

Freeze the responses before adjudication. After the independent verifier has returned its receipts and the coordinator has closed the run, tally against the exact prepared packets and frozen responses.

```sh
python3 -B "$interface" tally wave5_eligible_panel.json wave5_packets wave5_responses.json wave5_verdicts.json
```

## Input and output contract

All files use JSON. The shape and values below match the executable [synthetic fixture](test_blinded_proposer.py) and [interface](blinded_proposer.py).

- The coordinator manifest has `panel_id`, `split`, `freeze`, `prior_families`, `canaries` and `pairs`. A held-out manifest uses `heldout_test` and supplies a nonempty prior exposure inventory. Synthetic fixtures use `synthetic_validation` and a panel ID prefixed with `synthetic-`. Use canonical, lowercase hyphenated identifiers for families, source tasks, and opaque receipt references.
- The `freeze` object references four coordinator receipts using the keys `panel`, `family_history`, `content_review` and `settings_and_verifier`. The content review covers public-input provenance and masking. The settings receipt covers proposer and verification settings and the independently frozen reference witnesses. The `canaries` object contains four distinct sentinel strings under `diff`, `witness`, `family_reuse` and `answer`. Use harmless planted markers and keep them coordinator-side.
- Each of the 50 `pairs` has `family_id`, `source_task`, `eligibility`, `omission` and `intact`. The eligibility object has an opaque `receipt` ID and four true attestations under `single_deletion`, `nonredundant`, `intact_verified` and `independent_review`. Both arm entries have `case_id` and a `public` object containing `brief` and `contract`. Use independently assigned opaque case IDs matching `case-` followed by eight lowercase hexadecimal digits. Use identical briefs within each pair and distinct contract texts. Each exported file has only `case_id`, `brief` and `contract`. The manifest input is capped at 5 MiB and each packet at 32 KiB.
- The responses envelope has `panel_id`, `split`, `freeze_receipt` and `responses`. Each response has `case_id` and `status`. A `candidate` also supplies `requirement` and `witness` text. A `no_candidate` marks a completed attempt. An `abstain` requires `reason` from `unsupported`, `timeout` or `unresolved`.
- The verdicts envelope has `panel_id`, `split`, `freeze_receipt` and `receipts`. Each receipt contains `case_id`, the exact public `packet`, the exact frozen `response`, a `check_receipt` reference and a `decision`. A `flag` requires a candidate and true `checks` for `retained_universal`, `in_domain` and `independent_violation`. A `no_flag` requires a completed attempt and completed adjudication. An `abstain` carries one of the abstention reasons above. Missing proposals or receipts count as abstentions.
- The tally reports separate discovery, false-flag and abstention counts, plus checked no-flags, candidate submissions and abstention reasons by arm. Its numeric threshold check is available on synthetic fixtures for debugging. Their scientific verdict is always `NOT_ESTABLISHED`.

The interface checks declared eligibility and receipt consistency. The coordinator must verify the receipt contents and independence, canonicalize family aliases, attest to prior exposure coverage, and review free text for unmarked disclosures. The independent verifier must run the Lean checks. The code performs literal normalized canary matching and recognizes common diff formats. Semantic novelty and disclosures without a marker require independent review. A completed scientific tally depends on the coordinator's receipts and the independent verifier's decisions.
