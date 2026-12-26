# Experiment 12: Non-Replicated Multi-Scale Real Corpus Dependency Scaling & Asymmetric Cost-Model Pareto Frontier

**Doc link:** <https://github.com/brandomiranda/sublinear-scalable-oversight/blob/main/experiments/12_nonreplicated_corpus_scaling_and_cost_pareto_start_25Dec2026/README.md>
**Date:** 12-25-2026 (`America/Los_Angeles`)

## Question
1. On genuinely non-replicated, organically growing real Lean 4 specification corpora (`16` to `896` distinct VeriBench gold files, `4,532` theorem statements, plus `368` real agent files), how do read-cone size, cached vs. uncached reads, index-construction cost, and wall-clock parse time scale?
2. Under finite-fleet without-replacement (hypergeometric) sampling and explicit asymmetric cost ratios ($w = c_{\text{witness}}/c_{\text{judge}}$, $h = c_{\text{human}}/c_{\text{judge}}$), what is the exact break-even fleet size $N^*$ and Pareto-optimal auditor phase diagram?

## Reproduction
```bash
python3 experiments/12_nonreplicated_corpus_scaling_and_cost_pareto_start_25Dec2026/scripts/run_exp12.py
python3 -m pytest -q experiments/12_nonreplicated_corpus_scaling_and_cost_pareto_start_25Dec2026/tests
```
Zero paid API spend (`$0.00`). Local CPU only. Fixed seed `20261225`.
