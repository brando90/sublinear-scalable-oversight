# Cost of replaying supplied omission certificates · 01-01-2027

**As of 01-01-2027.** How much recorded verification work and elapsed time accompanied the eight recovered certificates on the exposed 50-task panel? A reviewer needs these quantities to budget selective inspection of specifications.

The [registered protocol](PROTOCOL.md) defines the receipt join, timing bounds and fixed budgets. The criterion for reporting a measured quantity is a complete pair of historical receipts and an identifiable denominator. Where timestamps or costs are missing, report a bound or an unknown. The panel was already exposed and does not qualify for [Study 29](../29_blinded_proposer_start_31Dec2026/README.md).

The retrospective FIFO refinement uses all three workers and the full run ceiling. At two minutes it identifies 11 first-pass certificates (5.50 per minute). The JSON field `budgets` uses this refinement. The original outer bounds remain in `budgets_original_first_upper` and `budgets_prefix_slack`. The timed operation fields cover the complete universal replay, including message formatting. Individual theorem times are unknown. `first_unmet` and `replay_unmet` record overlapping obligations separately from each row's primary reason.

## Reproduce

Run these from the repository root with Python 3.11 or later. The analyzer reads the pinned local Git objects associated with the published Study 24 and 26 receipts, including in a sparse checkout. It needs neither external files nor a Lean installation. The output uses milliseconds and original panel row numbers. Run without `--check` to print the reconstructed machine-readable result.

```sh
python3 -B experiments/30_certificate_replay_cost_start_01Jan2027/analyze.py --check experiments/30_certificate_replay_cost_start_01Jan2027/results.json
python3 -B -m unittest discover -s experiments/30_certificate_replay_cost_start_01Jan2027
```

[Findings and limits](results.md) · [Machine-readable results](results.json)
