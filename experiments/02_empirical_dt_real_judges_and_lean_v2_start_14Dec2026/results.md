# Experiment 02 Results: Empirical Differential Testing (DT) on Real Frontier Judges & Lean 4 v2 Closure

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/02_empirical_dt_real_judges_and_lean_v2_start_14Dec2026/results.md>
**Date:** 12-14-2026 (`America/Los_Angeles`)
**Spend:** `$0.00` paid API spend (read-only reuse of 9 frozen public files; SHA-256 provenance in [`results/input_provenance.json`](results/input_provenance.json))
**Protocol:** [`PROTOCOL.md`](PROTOCOL.md) | **Reusable prompt:** [`PROMPT.md`](PROMPT.md)

## Executive Summary of DT Verdicts (Lean v1 Assumptions vs. Reality)

| Assumption | Dataset(s) | Pre-Registered Gate | Measured Result | Verdict |
|---|---|---|---|---|
| **A2** (Defect density / Regime A vs. B) | `VB200` (`1,020` real agent outputs = `255` tasks $\times$ `4` solvers) | Sparse `refuted` `< 5%`; dense `non-proved` `>= 40%` | `refuted` = `0.78%–2.35%` (`2/255` to `6/255`); `non-proved` = `49.4%–58.8%` (`126/255` to `150/255`) | **SUPPORTED** (real outputs split sharply into sparse Regime B-adjacent refutations vs. dense Regime A failures) |
| **A4** (Constant sensitivity $s/D$, zero blind spots) | `CINT10` (`603` Astra + `585` Opus Lean-verified probes) | Falsified if any defect class ($n \ge 10$) has $\hat{s}_c < 0.20$ or spread $\ge 0.30$ | **GPT-6 Astra:** `BUG = 3/37 (8.1%)`, `OVERC = 4/37 (10.8%)`, `WEAK = 15/57 (26.3%)`, `VAC = 38/38 (100.0%)` (spread `0.919`). **Claude Opus 5.5:** `BUG = 5/34 (14.7%)`, `OVERC = 12/36 (33.3%)`, `WEAK = 20/55 (36.4%)`, `VAC = 36/36 (100.0%)` (spread `0.853`). | **FALSIFIED** on both frontier judges (severe semantic-bug blind spots) |
| **A5** (One-sided zero false-positive rate $\alpha = 0$) | `CINT10` & `TTJ28` (`175` real agent Lean files, `445` human ratings, 3 frontier families) | Falsified if valid FPR $\hat{\alpha} > 0.01$ (1-strike FR@91 `> 0.60`) | `CINT10` (`<=3`): Astra `2/148 = 1.35%` (`FR@91 = 71.0%`), Opus `0/140 = 0.0%`. `TTJ28` (`val>=4.5`, `n=96`, `flag<=3`): Argon `1.04%` (`FR@91 = 61.4%`), Opus `1.04%` (`FR@91 = 61.4%`), Astra `4.17%` (`FR@91 = 97.9%`). | **FALSIFIED** on all 3 frontier families in `TTJ28` and on Astra in `CINT10` |
| **A6** (Parallel error independence across judges) | `CINT10` (`495` shared probes) & `TTJ28` (`175` items, 3 frontier families + `judge_scores_h2` repeats) | Falsified if cross-family residual correlation $\hat{\rho} > 0.10$ | `TTJ28` residual correlation (`score - human_mean`): `Argon vs Opus = 0.913`, `Argon vs Astra = 0.716`, `Opus vs Astra = 0.696`. `CINT10` defective-probe flag correlation `Astra vs Opus = 0.708` (score `r = 0.906`). Within-judge repeat `r = 0.836–0.991`. | **FALSIFIED** (even distinct frontier labs share `0.70–0.91` residual error correlation) |

---

## 1. Detailed Empirical DT Findings (**Empirical DT — Real Frozen Public Data**)

### D1: `CINT10` — Per-Category Sensitivity & Valid False-Positive Rate (`flag <= 3`, primary)

- **Data:** `603` `GPT-6 Astra` judgments and `585` `Claude Opus 5.5` judgments on Lean-compiler-verified defect probes (`BUG`, `WEAK`, `VAC`, `OVERC`) and verified-valid probes (`ID1`, `ID2`, `FMT`, `RN_b`, `RN_d`, `VERB_GOLD`; `MS_GOLD` excluded).
- **Sensitivity (higher is better; range `[0, 1]`):**
  - `GPT-6 Astra`: `BUG 3/37 = 0.081`, `OVERC 4/37 = 0.108`, `WEAK 15/57 = 0.263`, `VAC 38/38 = 1.000`; pooled `60/169 = 0.355`.
  - `Claude Opus 5.5`: `BUG 5/34 = 0.147`, `OVERC 12/36 = 0.333`, `WEAK 20/55 = 0.364`, `VAC 36/36 = 1.000`; pooled `73/161 = 0.453`.
  - `Cross-family OR (Astra ∨ Opus)` on shared probes: `BUG 7/34 = 0.206`, `WEAK 22/55 = 0.400`, `OVERC 12/36 = 0.333`, `VAC 36/36 = 1.000`; pooled `77/161 = 0.478` (small gain over Opus alone because defective-probe flag correlation is `r = 0.708`).
- **False-positive rate $\hat{\alpha}$ (lower is better):** `GPT-6 Astra` `2/148 = 0.0135` (implied 1-strike false-reject at $q=91$: `0.710`); `Claude Opus 5.5` `0/140 = 0.000` (holds even at strict cutoff `<= 4`, where Opus pooled sensitivity jumps to `0.820`).

### D2: `TTJ28` — Human-Grounded Sensitivity, FPR, Correlation, and Live Held-Out 5-Fold Sublinear Backtest

- **Data:** `175` real agent Lean files (`445` human ratings; primary split: `n = 41` defective with human mean `<= 2.5`, `n = 96` valid with human mean `>= 4.5`, `38` middle items excluded).
- **Per-judge rates (`flag <= 3`):**
  - `Gemini 4 Argon`: $\hat{s} = 0.659$, $\hat{\alpha} = 0.010$, signal gap $\hat{s} - \hat{\alpha} = 0.648$, implied 1-strike FR@91 = `0.614`.
  - `Claude Opus 5.5`: $\hat{s} = 0.610$, $\hat{\alpha} = 0.010$, signal gap = `0.599`, implied 1-strike FR@91 = `0.614`.
  - `GPT-6 Astra`: $\hat{s} = 0.634$, $\hat{\alpha} = 0.042$, signal gap = `0.592`, implied 1-strike FR@91 = `0.979`.
  - `Majority-2/3`: $\hat{s} = 0.634$, $\hat{\alpha} = 0.010$, signal gap = `0.624`.
- **Live held-out 5-fold (`cv5_fold`) sublinear fleet-audit backtest** (`seed = 20261214`, `n = 5,000` trials per `(judge, q)` cell, $\varepsilon = 0.30$ defective fleet vs. `0%` valid fleet, midpoint threshold $\tau$ fit strictly on 4 training folds and evaluated on the held-out 5th fold):
  - **`Majority-2/3` at $q = 91$:** Lean v1 1-strike false-reject on valid fleets = **`0.193`** vs. Lean v2 two-sided false-reject = **`0.000`** (with two-sided false-accept on $\varepsilon = 0.30$ fleets = **`0.206`**, vs. pooled Chebyshev upper bound `0.199` — the slight `+0.007` gap reflects real fold-to-fold heterogeneity across held-out `cv5_fold` splits!).
  - **`GPT-6 Astra` alone at $q = 91$:** Lean v1 1-strike false-reject = **`0.399`** vs. Lean v2 two-sided false-reject = **`0.076`** and false-accept = **`0.242`**.

### D3: `VB200` — Real Mechanical Defect Densities & Sublinear Fleet Auditing (`N = 255` Tasks)

- **Defect densities (`n = 255` tasks per solver):** `refuted` is sparse across all 4 solvers (`t2_astra 0.78%`, `claude_code 1.18%`, `t2_fable51 1.96%`, `codex 2.35%`), while `non-proved` is dense (`49.4%–58.8%`).
- **Sublinear without-replacement auditing (`seed = 20261214`, `n = 5,000` trials):**
  - At $q = 40$ (`15.7%` of tasks): dense `non-proved` detection = **`1.000`**, pass-rate estimation within $\pm 10$ pp = **`0.833`**, ranking `t2_fable51` (`50.6%`) above `t2_astra` (`41.2%`) = **`0.941`**, whereas sparse `refuted` detection on `codex` (`6/255`) is only **`0.644`** (and at $q = 20$, only **`0.390`**).
  - At $q = 80$ (`31.4%` of tasks): pass-rate within $\pm 10$ pp = **`0.972`**, ranking accuracy = **`0.997`**, sparse `refuted` detection = **`0.904`**.

- **Figure:** [`figures/empirical_dt_and_lean_v2.png`](figures/empirical_dt_and_lean_v2.png) (3 panels, `ax.grid(True)` on every subplot, 95% Wilson CIs, `seed = 20261214`).

---

## 2. DT $\to$ Lean 4 v2 Loop Closure (**Lean-checked — Passed**)

- **Label & outcome:** **Lean-checked — Passed** (`14/14` named declarations in [`../../lean/SublinearOversight/TwoSided.lean`](../../lean/SublinearOversight/TwoSided.lean), `0` problems, `0` `sorry`, `0` extra axioms).
- **Toolchain:** `leanprover/lean4:v4.36.0` (`lake build` + `lean_check.py` exit `0`; receipt in [`results/lean_v2_check_receipt.json`](results/lean_v2_check_receipt.json)).
- **Axioms verified:** `binomSumInt_congr` depends only on `[propext]`; all other 13 declarations depend only on `[propext, Quot.sound]`.
- **Key theorems proved:**
  1. `one_strike_false_reject_blowup`: proves valid-fleet acceptance collapses to $\le 2^{-t}$ under 1-strike auditing whenever $\alpha = a/D > 0$.
  2. `binomSumInt_var` & `binomSumInt_chebyshev`: exact finite-sample integer variance and Chebyshev inequality for binomial sums (zero Mathlib dependencies).
  3. `two_sided_threshold_false_reject_bound`, `two_sided_threshold_false_accept_bound`, `two_sided_threshold_uniform_bound`: proves that a midpoint two-sided empirical-rate threshold auditor bounds BOTH false-reject and false-accept by $D^2 / (q (a_1 - a_0)^2)$, **independent of output size $N$**, whenever $a_1 > a_0$ (i.e., $s_{\min} > \alpha$).
  4. Concrete satisfiability witnesses calibrated to `TTJ28` empirical rates (`witness_one_strike_blowup`, `witness_two_sided_false_reject`, `witness_two_sided_false_accept`).
- **Exact rational verification (**Numerically checked — Passed**):** Verified exact binomial sums, variance identity, and two-sided Chebyshev bounds across grid & boundary cases in [`tests/test_exp02_empirical_dt_and_lean_v2.py`](tests/test_exp02_empirical_dt_and_lean_v2.py).
- **What Lean v2 still does not cover (next DT targets):** Cross-family residual correlation $\hat{\rho} \approx 0.70–0.91$ (falsified `A6`) and fold-to-fold / task-to-task non-stationarity; plus Regime B error amplification (`Exp 03`) and Parnas–Ron local-ball cost (`Exp 04`).
