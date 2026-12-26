# Experiment 12 Protocol: Non-Replicated Multi-Scale Real Corpus Dependency Scaling & Asymmetric Cost-Model Pareto Frontier

**Doc link:** <https://github.com/brandomiranda/sublinear-scalable-oversight/blob/main/experiments/12_nonreplicated_corpus_scaling_and_cost_pareto_start_25Dec2026/PROTOCOL.md>
**Date:** 12-25-2026 (`America/Los_Angeles`)
**Status:** Frozen before measurement (`$0.00` paid API spend; local CPU only; seed `20261225`).

## 1. Motivation and Open Gates Addressed

Prior studies (`03`, `07`, `09`, `10`) left two structural gaps highlighted in `limits.tex` and the Experiment 10 Claude review:
1. **Non-replicated scaling & full index/context cost accounting (`A1`):** Experiments 07 and 09 scaled corpus size $N$ by *replicating* a fixed list up to 32x, and excluded index build/authentication cost $C_{\text{idx}}$ and wall-clock parsing time.
2. **Finite-fleet without-replacement savings & asymmetric cost units:** Experiments 09 and 10 sampled with replacement on small folds (exceeding $N$) and summed LLM-judge reads with human-review reads at 1:1 unit weight.

## 2. Frozen Inputs (Zero Paid Spend)

- **Real Lean 4 specification corpora (non-replicated):**
  - `896` gold VeriBench Lean 4 files (`/Users/brandomiranda/veribench/veribench_dataset/lean_src/veribench`)
  - `368` generated agent VeriBench Lean 4 files (`/Users/brandomiranda/veribench/veribench_dataset/generated_agents`)
- **Real measured judge profiles from Experiment 11** (`experiments/11_.../results/witness_recovery.csv` and `multiclass_dt.csv`).

## 3. Pre-Registered Gates and Metrics

- **Seed:** `20261225`.
- **Gate 12A — Non-Replicated Multi-Scale Corpus Scaling (`M in {16, 32, 64, 128, 256, 512, 896}` distinct real gold files):**
  - Average over `50` random module orderings (95% percentile intervals across permutations) with **zero file replication**.
  - Extract proof-body-stripped theorem/lemma statements and local `def`/`structure`/`inductive`/`abbrev` dependencies per file.
  - Measure:
    1. Total declarations $N(M)$, total statements $S(M)$, mean read-cone size $\bar{B}(v)$ (declarations, lines, approximate tokens), max out-degree $\Delta$, and fraction of corpus read per query $\bar{B}(v)/N(M)$.
    2. End-to-end read cost for a fixed 95%/5% dense-defect audit ($\varepsilon = 10\%$, $q = 30$ witness-certified draws) comparing: (a) uncached statement draws, (b) deduplicated/cached statement draws, (c) hierarchical module-level draws without replacement, (d) indexed dependency-group audit **charging full index build + authentication cost $C_{\text{idx}} = N(M)$**, and (e) deterministic full census.
    3. Separate wall-clock parse and dependency-graph construction time (milliseconds).
  - **SUPPORTED** if per-query corpus read fraction $\bar{B}(v)/N(M)$ strictly decreases as $O(1/M)$ (log-log slope $\le -0.90$) across all 7 non-replicated corpus scales while module-level and cached statement audits stay strictly below full census once $M \ge 64$.

- **Gate 12B — Finite-Fleet Hypergeometric Savings & Asymmetric Cost Pareto Frontier:**
  - Compare exact **without-replacement hypergeometric** vs. **with-replacement binomial** vs. **deterministic full census** across fleet sizes $N \in \{25, 50, 100, 250, 500, 1000, 5000, 10000, 100000\}$ and prevalence $\varepsilon \in \{0.01, 0.05, 0.10, 0.30\}$.
  - Evaluate four real auditor profiles from Experiment 11 in explicit separate cost units ($c_{\text{judge}} = 1$, witness cost ratio $w = c_{\text{witness}}/c_{\text{judge}} \in \{1, 2, 5, 10\}$, human-to-judge cost ratio $h = c_{\text{human}}/c_{\text{judge}} \in \{1, 10, 100, 1000\}$):
    1. **Witness-certified structured** (`TTJ81` Opus CP95: $\alpha_{\text{cert}} = 0$, $s_{\text{lo}} = 0.9632$)
    2. **Witness-certified wild** (`TTJ86` Opus executable oracle: $\alpha_{\text{cert}} = 0$, $s = 0.15$)
    3. **Conservative noisy scalar** ($\alpha = 0.05$, $s = 0.80$, two-sided exact binomial)
    4. **Selective scalar + human census fallback** (abstention rate $p_{\text{abs}} = 14/90 = 15.6\%$ from Exp 11 cross-class shift, paying $h \cdot N$ on abstentions)
  - Report exact break-even fleet size $N^*(\varepsilon, w)$ and Pareto-optimal winner across the full $(N, \varepsilon, w, h)$ grid.
