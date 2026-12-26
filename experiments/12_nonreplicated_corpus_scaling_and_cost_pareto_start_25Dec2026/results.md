# Non-Replicated Real Corpus Scaling and Asymmetric Cost Pareto Frontier · Experiment 12 · 12-25-2026

**Doc link:** <https://github.com/brandomiranda/sublinear-scalable-oversight/blob/main/experiments/12_nonreplicated_corpus_scaling_and_cost_pareto_start_25Dec2026/results.md>

**Across `16` to `896` distinct, non-replicated real VeriBench Lean 4 files (`14,373` declarations, `6,199` theorem/lemma declarations, 50-draw audit averages at every scale), per-query read-cone size stays flat (`4.48–4.71` declarations, `191–194` tokens) and corpus read fraction scales as $O(1/M)$ (log-log slope `-0.9935`).** At $M = 896$, a 30-query cached statement audit reads `140.1` declarations (`0.97%` of corpus, `102.6x` below census), whereas charging one-shot index construction ($C_{\text{idx}} = N$) makes an indexed audit (`14,513.1` reads) costlier than a full scan. Under exact finite-fleet convolution and asymmetric cost ratios, 1-pass noisy scalar scans **fail the 95% detection gate** on small/medium fleets ($D = 89.85\%$ at $N=100, \varepsilon=10\%$; $D = 23.36\%$ at $N=1{,}000, \varepsilon=1\%$; $D = 75.83\%$ at $N=5{,}000, \varepsilon=1\%$), leaving witness-certified 1-strike auditing both the **only valid sublinear 95%/5% auditor** on medium fleets and `6.4x` cheaper than noisy scalar at $N = 10{,}000, \varepsilon = 1\%$ even at `5x` per-call cost (`1,525` vs. `9,776` scalar-judge units).

As of 12-25-2026 · [Pre-registered protocol (596cd4c)](https://github.com/brandomiranda/sublinear-scalable-oversight/commit/596cd4c) · [Run instructions](README.md) · [Summary JSON](results/summary.json)

| Registered Gate | Verdict | Decisive Evidence |
|---|---|---|
| **12A · Non-replicated corpus read fraction $O(1/M)$** | **SUPPORTED** | Log-log slope **`-0.9935`** (`≤ -0.90`) from `1.75%` (`M = 16`) to `0.032%` (`M = 896`); cached `q = 30` audit beats census at every scale from `M = 16` (`99.7` vs. `257.2`) through `M = 896` (`140.1` vs. `14,373.0`). |
| **12A · One-shot indexed audit with build cost $C_{\text{idx}}$** | **NOT_SUPPORTED (one-shot)** | Charging $C_{\text{idx}} = N$ yields `14,513.1` reads vs. `14,373.0` full census at $M = 896$; index construction only pays off when amortized over multiple audits or emitted as an agent-supplied witness. |
| **12B · Finite-fleet hypergeometric dominance** | **SUPPORTED** | Exact without-replacement sampling never exceeds $N$ and cuts queries vs. replacement (e.g., `26` vs. `30` at $N=100, \varepsilon=10\%$; `268` vs. `310` at $N=1{,}000, \varepsilon=1\%$), matching Lean theorem `hypergeometric_le_with_replacement`. |
| **12B · Asymmetric cost Pareto ($w = 5\times, h = 100\times$)** | **SUPPORTED** | At $N = 10{,}000, \varepsilon = 1\%$, witness-certified (`w=5`) costs `1,525` scalar-judge units vs. `9,776` for noisy scalar (`6.4x` cheaper) and `163,811` under an illustrative selective scalar + human fallback scenario (`h=100`, `107.4x` cheaper). |

![Non-replicated VeriBench corpus scaling, finite-fleet hypergeometric savings, and asymmetric cost Pareto frontier](figures/exp12_nonreplicated_and_pareto.png)

## Part A · Non-Replicated Multi-Scale Real Lean 4 Corpus (`A1`)

All `896` gold VeriBench Lean 4 files (`14,373` declarations, `6,199` theorem/lemma declarations, SHA-256 `324248fb...`, parse time `4,381.2 ms`) and `368` real generated agent files (`2,360` declarations, `524` statements, mean cone `3.76` declarations, parse time `600.6 ms`) were parsed with depth-tracked comment stripping and top-level `:=` splitting. Each row below averages `50` random draws at every scale including `M = 896`, seed `20261225` ([nonreplicated_scaling.csv](results/nonreplicated_scaling.csv)):

| Distinct Files $M$ | Mean Decls $N$ | Mean Stmts $S$ | Mean Cone (decls / tokens) | Per-Query Frac `[95% CI]` | Cached `q=30` | Module `q=30` | Indexed (incl. $C_{\text{idx}}$) | Full Census |
|---:|---:|---:|---|---:|---:|---:|---:|---:|
| 16 | 257.2 | 110.3 | 4.48 / 190.8 | 1.752% `[1.417, 1.978]` | 99.7 | 257.2 | 356.8 | 257.2 |
| 32 | 518.5 | 225.9 | 4.55 / 192.4 | 0.879% `[0.762, 1.014]` | 113.4 | 487.9 | 631.9 | 518.5 |
| 64 | 1,032.3 | 442.2 | 4.71 / 194.2 | 0.456% `[0.408, 0.508]` | 121.0 | 473.9 | 1,153.3 | 1,032.3 |
| 128 | 2,023.0 | 871.4 | 4.53 / 191.4 | 0.224% `[0.207, 0.243]` | 127.0 | 472.5 | 2,150.0 | 2,023.0 |
| 256 | 4,118.7 | 1,779.4 | 4.61 / 191.6 | 0.112% `[0.106, 0.117]` | 133.4 | 485.5 | 4,252.2 | 4,118.7 |
| 512 | 8,226.5 | 3,540.8 | 4.65 / 193.9 | 0.057% `[0.054, 0.058]` | 136.1 | 489.3 | 8,362.6 | 8,226.5 |
| 896 | 14,373.0 | 6,199.0 | 4.62 / 192.6 | 0.032% `[0.032, 0.032]` | **140.1** | **479.4** | 14,513.1 | 14,373.0 |

**Note on corpus structure:** VeriBench modules are self-contained per-task files with file-local definitions (no cross-file import graph across tasks). In tightly coupled monolithic libraries (e.g., Mathlib with global hub definitions), cross-file transitive cones can grow larger; our measurement establishes true non-replicated sublinear scaling for modular specification suites and explicitly separates local-cone reads from index-build costs.

## Part B · Finite-Fleet Hypergeometric Savings & Asymmetric Cost Pareto

Exact without-replacement hypergeometric budgets ([hypergeometric_finite_fleet.csv](results/hypergeometric_finite_fleet.csv)) and asymmetric cost comparisons in scalar-judge units ([asymmetric_cost_pareto.csv](results/asymmetric_cost_pareto.csv)) using Experiment 11's measured profiles (`witness_struct`: $s_{\text{lo}} = 0.9632, \alpha = 0$; `witness_wild`: $s = 0.15, \alpha = 0$; `noisy_scalar`: $\alpha = 0.05, s = 0.80$; `selective_fallback`: $p_{\text{abs}} = 14/90 = 15.6\%$):

| Fleet $N$ | $\varepsilon$ | Witness Hypergeom $q$ (vs. Repl.) | Noisy Scalar 1-Pass Valid? ($D$) | Witness Cost ($w=5\times$) | Noisy Scalar Cost ($1\times$) | Witness Census ($5N$) | Human Census ($100N$) | Cheapest Valid 95%/5% Auditor |
|---:|---:|---:|---|---:|---:|---:|---:|---|
| 100 | 10% | **26** (vs. 30) | **Infeasible** ($D=89.85\%$) | **130** | Infeasible | 500 | 10,000 | **Witness sublinear** |
| 1,000 | 10% | **30** (vs. 30) | Valid ($q=152$) | **150** | 152 | 5,000 | 100,000 | **Witness sublinear** |
| 1,000 | 1% | **268** (vs. 310) | **Infeasible** ($D=23.36\%$) | **1,340** | Infeasible | 5,000 | 100,000 | **Witness sublinear** |
| 5,000 | 1% | **301** (vs. 310) | **Infeasible** ($D=75.83\%$) | **1,505** | Infeasible | 25,000 | 500,000 | **Witness sublinear** |
| 10,000 | 1% | **305** (vs. 310) | Valid ($q=9{,}776$) | **1,525** | 9,776 | 50,000 | 1,000,000 | **Witness sublinear (`6.4x`)** |
| 100,000 | 1% | **310** (vs. 310) | Valid ($q=9{,}776$) | **1,550** | 9,776 | 500,000 | 10,000,000 | **Witness sublinear (`6.3x`)** |

**Key phase boundaries:**
1. **Small and medium fleets ($N = 100$ at $\varepsilon = 10\%$, or $N \le 5{,}000$ at $\varepsilon = 1\%$):** Exact 1-pass noisy scalar scans **fail the 95% detection gate** ($D = 89.85\%$ at $N=100, \varepsilon=10\%$; $D = 23.36\%$ at $N=1{,}000, \varepsilon=1\%$; $D = 75.83\%$ at $N=5{,}000, \varepsilon=1\%$), making witness-certified hypergeometric auditing the **only valid sublinear 95%/5% auditor**---strictly cheaper than both deterministic witness census ($wN$) and human census ($hN$).
2. **Large fleets ($N \ge 10{,}000$ at $\varepsilon = 1\%$):** Witness-certified 1-strike auditing strictly dominates BOTH noisy scalar auditing (`1,525` vs. `9,776`, `6.4x` cheaper even at $w = 5\times$) and an illustrative selective human fallback scenario (`163,811` at $h = 100\times, p_{\text{abs}} = 14/90$, `107.4x` cheaper) while preserving exact $\alpha_{\text{cert}} = 0$.
3. **Wild recall caveat (`TTJ86`, $s = 15\%$):** At $N = 10{,}000, \varepsilon = 1\%$, wild executable-oracle auditing needs `1,967` draws (breaking even with noisy scalar `9,776` for $w < 4.97\times$), while on fleets $N \le 1{,}000$ at $\varepsilon = 1\%$ even a full wild pass cannot reach 95% detection (`Infeasible`).

**TLDR-end:** [sublinear-scalable-oversight: Experiment 12] Non-replicated VeriBench scaling confirms $O(1/M)$ read fraction (slope `-0.9935`, `140.1` vs. `14,373` reads at $M=896$); one-shot index build exceeds census; exact 1-pass noisy scalar scans fail small/medium fleets, leaving hypergeometric witness auditing the sole valid sublinear 95%/5% auditor and `6.4x` cheaper at $N = 10{,}000, \varepsilon = 1\%, w = 5\times$.
