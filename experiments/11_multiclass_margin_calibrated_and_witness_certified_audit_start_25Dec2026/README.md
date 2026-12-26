# Experiment 11: Multi-Class Real Semantic-Defect Audit, Conservative Margin Calibration, and Constructive Witness-Certified Recovery

**Doc link:** <https://github.com/brandomiranda/sublinear-scalable-oversight/blob/main/experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/README.md>
**Date:** 12-25-2026 (`America/Los_Angeles`)

## Question
1. Across 7+ independent Lean-verified multi-class specification panels (`TTJ54/60/62/63/68/70/79`, $n > 800$ items, 10+ semantic defect classes, 3+ frontier judge families), do real LLM judges violate Assumptions `A4` (multi-class sensitivity), `A5` ($\alpha = 0$), and `A6` (cross-family independence)?
2. Does conservative Clopper–Pearson UCB/LCB margin calibration fix Experiment 10's plug-in failure on in-distribution task-disjoint folds, and where does it still break under cross-defect-class shift?
3. Do constructive dual-witness certified judges (`TTJ80`, `TTJ81`, `TTJ85`, wild `TTJ86`) mechanically restore Assumption `A5` ($\alpha_{\text{cert}} = 0$), recover $O(1/\varepsilon)$ 1-strike sublinear auditing without threshold tuning, and what is the honest recall boundary on wild multi-theorem artifacts?

## Reproduction
```bash
python3 experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/scripts/run_exp11.py
python3 -m pytest -q experiments/11_multiclass_margin_calibrated_and_witness_certified_audit_start_25Dec2026/tests
```
Zero paid API spend (`$0.00`). Local CPU only. Fixed seed `20261225`.
