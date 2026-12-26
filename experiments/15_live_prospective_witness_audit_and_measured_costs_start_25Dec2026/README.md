# Experiment 15: Live Prospective Witness-Auditing Benchmark & Measured Wall-Clock Cost Pareto

**Date:** 12-25-2026
**Status:** Pre-registered (`PROTOCOL.md` frozen before execution)
**Spend:** `$0.00` paid API spend (Part A extracts real paired latencies from frozen `TTJ80/81/85`; Part B runs live paired evaluation via locally signed-in `agy` and `codex` CLI subscriptions + local `lean` 4.36.0 kernel verification with all paid API keys unset).

## Question

1. What is the **real measured wall-clock and character/token overhead ratio** $\hat{w}_{\mathrm{wall}} = (\bar{t}_{\mathrm{LLM,wit}} + \bar{t}_{\mathrm{Lean}}) / \bar{t}_{\mathrm{LLM,scalar}}$ of constructive dual-witness auditing relative to scalar LLM judging—both in existing paired logs (`TTJ81`, `TTJ85`) and in a **brand-new, live prospective audit** on unseen Lean 4 specifications (`Prospective-30`, `P12`)?
2. On `Prospective-30` (30 unseen, Lean-4-certified specification items across 10 fresh algorithmic tasks never used in earlier studies), does live constructive dual-witness auditing preserve **0/10 clean false positives** while achieving high verified sensitivity and dominating the finite-fleet cost Pareto frontier at the **measured** real cost ratio $\hat{w}_{\mathrm{live}}$?

## Hypotheses

- **H15A (Measured overhead well below $w = 5\times$):** Across paired `TTJ81`/`TTJ85` logs and live `Prospective-30` runs, measured witness-to-scalar wall-clock overhead $\hat{w}_{\mathrm{wall}}$ is substantially smaller than Experiment 12's conservative $w = 5\times$ assumption (making real-world witness cost savings even larger than reported in Exp 12).
- **H15B (Zero clean FP on live unseen specs):** Live Lean-4.36.0-verified dual-witness auditing achieves `0/10` clean false positives on `Prospective-30` for every frontier judge family, strictly outperforming or matching unverified scalar judging while eliminating finite-sample $\alpha$-uncertainty.
- **H15C (Measured-cost Pareto dominance):** Replacing Experiment 12's hypothetical $w = 5\times$ with measured $\hat{w}_{\mathrm{wall}}$ widens witness-certified auditing's cost advantage over noisy scalar judging on large fleets ($N = 10{,}000, \varepsilon = 1\%$).
