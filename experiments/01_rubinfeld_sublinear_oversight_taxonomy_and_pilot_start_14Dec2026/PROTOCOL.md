# Pre-Registered Protocol: Experiment 01 (`01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026`)

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/experiments/01_rubinfeld_sublinear_oversight_taxonomy_and_pilot_start_14Dec2026/PROTOCOL.md>
**Frozen date:** 12-14-2026 (`America/Los_Angeles`) — written prior to running course ingestion, Lean verification, or numerical simulations.
**Budget:** `$0.00` paid API spend (pure CPU, local Lean 4 toolchain, public course HTTP fetches).

## 1. Research Questions & Hypotheses

Let an agent output consist of $N \ge 1$ atomic checkable units, of which $B \in \{0, 1, \dots, N\}$ are defective. An overseer (human or Large Language Model [LLM] judge) issues $q$ queries; on each queried defective unit, the judge detects the defect with sensitivity $s / D \in [0, 1]$ (where $s, D \in \mathbb{N}, 0 \le s \le D, D > 0$, so false-negative rate is $\beta = 1 - s/D$).

- **H1 (Regime A — Sublinear $\varepsilon$-far detection under noisy judges):** When the output is $\varepsilon$-far from valid ($B / N \ge 1 / E$) and judge sensitivity is bounded below by $s / D > 0$, a non-adaptive (1-parallel-round) uniform random audit of $q = t \cdot m$ queries with $m \cdot s \cdot B \ge D \cdot N$ achieves miss probability $\le 2^{-t}$, completely independent of $N$ ($O(1)$ in $N$).
- **H2 (Regime B — $\Omega(N)$ impossibility for a single hidden bug):** When $B = 1$ (one hidden backdoor or invalid proof step), even a noiseless judge ($s = D$) inspecting $q \le N/2$ uniform random units misses the bug with probability $\ge 1/2$. Sublinear $o(N)$ black-box inspection cannot achieve high confidence on brittle single-bug outputs.
- **H3 (Error amplification bridges Regime B to Regime A):** If a locally checkable encoding maps any defective output (even with 1 root defect) to an encoded representation of size $N'$ with $B' \ge N'/E$ local check violations, then $q = t \cdot m$ ($O(1)$ in $N'$) non-adaptive queries restore miss probability $\le 2^{-t}$.
- **H4 (Assumption violations break the idealized guarantee):**
  - **H4a (Blind spot):** If a judge has zero sensitivity ($s = 0$) on a defect subclass, miss probability remains $1$ for all $q \ge 0$.
  - **H4b (Noise degradation):** Lower sensitivity ($s_2 < s_1$) strictly increases miss probability for any fixed $B > 0, q > 0$.
  - **H4c (Correlated/block defects + contiguous sampling):** Violating uniform i.i.d. sampling (e.g., inspecting contiguous blocks when defects are clustered, or facing a 50% judge blind-spot subclass) causes empirical miss rates to exceed the Lean i.i.d. upper bound.

## 2. Course Ingestion Protocol (Rubinfeld Notes)

- **Target sources (all publicly linked in `README.md`):**
  1. MIT 6.5240 *Sublinear Time Algorithms*, Fall 2026 (`https://people.csail.mit.edu/~ronitt/COURSE/F26/`).
  2. TAU 0368.416701 *Sublinear Time Algorithms*, Fall 2014 (`https://www.cs.tau.ac.il/~ronit/COURSES/F14sublin/`).
  3. MIT 6.896 *Sublinear Time Algorithms*, Spring 2006/2007 (`http://theory.csail.mit.edu/~ronitt/COURSE/S07/index.html`).
- **Provenance & anti-fabrication rule:** Cache raw downloaded PDFs/TeX files outside Git (`/tmp/rubinfeld_sublinear_cache/`). Record every URL, HTTP status, byte size, SHA-256 hash, access date (`12-14-2026`), and `pdftotext` extraction status in `sources/course_manifest.json`. If a handwritten PDF yields no extractable text, label it `image_only_scan` and never invent its contents.
- **Mapping criterion:** Categorize all verified lecture topics into 10 algorithm families in `paper_latex_and_notes/rubinfeld_sublinear_oversight_map.md`, recording query model, query complexity, parallel depth / dependency bottleneck, oversight translation, Regime A vs. Regime B status, and failure-prone assumptions.

## 3. Lean 4 Formalization Acceptance Criteria

- **Pinned toolchain:** `leanprover/lean4:v4.36.0` in `lean/lean-toolchain` (pure Lean 4, zero external dependencies).
- **Zero-`sorry` & axiom gate:** Every theorem and every named concrete satisfiability witness in `lean/SublinearOversight/Core.lean` must compile via `lake build` and pass `~/agents-config/skills/proof-lean-numeric/scripts/lean_check.py` with `"outcome": "passed"`, exit code `0`, zero `sorry`/`admit`, no unnamed `example`, and axioms restricted to `{propext, Classical.choice, Quot.sound}`.
- **Evidence label:** Results verified by `lean_check.py` are labeled **Lean-checked**.

## 4. Numerical Verification & Seeded Simulation Protocol

- **Exact rational check (`fractions.Fraction`):**
  - Domain: `N in {1, 2, 10, 100, 1000, 10000}`, `B in {0, 1, N//10, N//2, N}`, `D in {1, 10, 100}`, `s in {0, 1, 5, 8, D}`, `t in {0, 1, 3, 7}`, plus adversarial near-ties (`m * s * B == D * N` and `2 * q == N`).
  - Acceptance criterion: `0` failed cases, `0` invalid cases, exact `Fraction` inequalities match all Lean statements.
- **Seeded Monte Carlo simulation:**
  - Seed: `20261214` (Python `random.Random(20261214)`), `n_trials = 5000` independent trials per `(regime, N, q)` cell.
  - Grid: `N in {1000, 10000}`, `q in {1, 5, 10, 20, 40, 60, 91, 120}`.
  - Metric: **Empirical miss rate** (fraction of trials in which the auditor fails to detect any defect; range `[0, 1]`, lower is better for defective outputs), reported with **95% Wilson score confidence intervals** (`z = 1.959963984540054`, resampling unit = independent audit trial, `n = 5000`).
  - Regimes compared:
    1. `regime_a_ideal`: $\varepsilon = 0.10$, noiseless judge ($s/D = 1.0$).
    2. `regime_a_noisy_80`: $\varepsilon = 0.10$, noisy judge ($s/D = 0.8$).
    3. `regime_a_noisy_50`: $\varepsilon = 0.10$, noisy judge ($s/D = 0.5$).
    4. `regime_a_blindspot_50`: $\varepsilon = 0.10$, 50% of defects are in a judge blind-spot subclass ($s = 0$ on half of defects, $s/D = 0.8$ on the other half, or all defects in a blind-spot instance with 50% instance probability — we test the **instance-level blind-spot mixture**: 50% of faulty outputs use a defect class where $s = 0$, breaking the uniform lower bound on $s > 0$ and creating an irreducible 0.50 miss-rate floor!).
    5. `regime_a_clustered_contiguous`: $\varepsilon = 0.10$ defects placed in a single contiguous block, audited by sampling 1 random contiguous window of size $q$ instead of $q$ independent uniform indices (violating i.i.d. uniform sampling; miss rate stays near $1 - \varepsilon - q/N$ instead of decaying exponentially!).
    6. `regime_b_single_bug`: $B = 1$, noiseless judge ($s/D = 1.0$), uniform queries.
    7. `regime_b_amplified`: $1$ root bug amplified via locally checkable encoding to $\varepsilon = 0.10$ local check violations, noisy judge ($s/D = 0.8$).
  - Acceptance criterion: All i.i.d. regimes stay within statistical tolerance of exact analytical probabilities and below the Lean upper bound (or above the Lean lower bound for Regime B); both assumption-violated regimes (`regime_a_blindspot_50` and `regime_a_clustered_contiguous`) strictly violate the Lean i.i.d. upper bound at `q = 91`.

## 5. Differential Testing (DT) Assumption Registry Criteria

- Enumerate every formal assumption `A1`–`A6` in `lean/SublinearOversight/Core.lean`, define the exact empirical DT test for Experiment 02, check read-only whether existing local repos (`~/veribench`, `~/trustworthy-theorem-judges`, `~/correlation-is-not-trust`) contain zero-cost artifacts reusable for Experiment 02, and record the exact Lean hypothesis revision triggered if an assumption fails.
