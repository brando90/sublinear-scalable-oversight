# Erik Waingarten UPenn CIS 6770 (Fall 2026) Mapped to Sublinear Scalable Oversight

**Doc link:** <https://github.com/brando90/sublinear-scalable-oversight/blob/main/paper_latex_and_notes/waingarten_cis6770_sublinear_llm_map.md>
**Date:** 12-30-2026 (`America/Los_Angeles`)
**Primary Source:** Erik Waingarten (Instructor) & Nicolas Menand (Head TA), *Trust, but Verify: Property Testing of Large Language Models*, CIS 6770, University of Pennsylvania, Fall 2026 (<https://www.engineering.upenn.edu/~ewaingar/cis6770/>; `syllabus.pdf` 4p, `notes.pdf` 153p dated Dec 21, 2026, and 12 Fall 2026 student final projects).
**Companion Map:** [`rubinfeld_sublinear_oversight_map.md`](rubinfeld_sublinear_oversight_map.md) (MIT 6.5240 / TAU F14 / MIT S07).

---

## 1. Core Architectural Contrast: Testing the LLM vs. Auditing an External Spec Corpus

| Dimension | Waingarten UPenn CIS 6770 (Fall 2026) | `brando90/sublinear-scalable-oversight` (ICML 2027) |
|---|---|---|
| **Enormous object being tested** | The **LLM itself** (token distribution over $\Sigma^n$, pairwise tournament/graph relation, or Boolean prompt-feature function $f:\{0,1\}^n\to\{0,1\}$) | An agent's external corpus of **$N$ formal Lean 4 specifications** (Formal Specification Coverage $C$; Lean 4 already verifies proof completion $P$) |
| **Role of the LLM** | **Target object** queried via sampling, probability-query, prefix-conditioning, or noisy-logit access models (`[Waingarten 2026, PTXZ26]`) | **Noisy, biased, correlated query oracle** (LLM-as-a-judge) whose verdicts have class-dependent sensitivity $s$, clean FPR $\alpha > 0$, and persistent item-level errors ($\alpha_p > 0$) |
| **Primary certificates** | **Label-free structural violations** (e.g., 3-cycle in tournament, violated edge in monotonicity cube, induced $P_3$ in equivalence graph) | **Mechanically verified semantic counterexamples** checked by Lean 4.36.0 (`alpha_cert = 0`) relative to projected `SpecPred` contracts / theorem specifications |
| **Shared core sublinear insight** | **Ch. 4.3 ("Complexity Collapse from Stronger Access"):** upgrading from black-box samples to probability/prefix-conditioning access collapses exponential/high-dimensional complexity (`[CR14, PTXZ26]`) | **Dual-Witness Complexity Collapse (Thms 3–4, Modules 11/13/14):** upgrading from noisy scalar judge access ($\Omega(\alpha_p(1-\alpha_p)/\varepsilon^2)$) to mechanically checkable witness access ($\alpha_{\mathrm{cert}}=0$) collapses vanilla complexity back to $O(1/\varepsilon)$ and reduces tolerant variance whenever $\varepsilon_0 \ll \alpha$ |
| **Shared empirical reality check** | **Intro p. 2 ("Flexibility") & Part II / Student Projects:** real LLM objects almost never satisfy properties with zero distance, pushing theory *"between vanilla property testing and tolerant testing"*; student projects (White & Yao; Phan; Szczepek & Sharma; Leo Zhang) document judge order/transitivity violations and that internal consistency $\neq$ ground-truth accuracy | **Exps 02–20 & Lean Module 14 (`TolerantAudit.lean`):** real judges fail A1–A6, stay `91.7%` 5/5 self-consistent on clean `P7` items while incurring `16.7%–87.5%` persistent FP, and under tolerant auditing ($\varepsilon_0 > 0$) 1-strike blows up as $q\to\infty$ while exact two-sided witness auditing preserves `16.26x–172.76x` fixed-rate query savings at $\varepsilon_1=1\%$ |

---

## 2. Lecture-by-Lecture & Project-by-Project Relevance Audit

### A. Directly Load-Bearing for `sublinear-scalable-oversight` (Integrated into Lean Module 14, Exp 20, and ICML 2027 Paper)

1. **Introduction p. 2 — "Between Vanilla Property Testing and Tolerant Testing" (HIGHEST TECHNICAL IMPACT):**
   - Waingarten notes that real LLM-induced objects almost never have exact distance $0$, making strict yes/no vanilla testing trivially reject while full tolerant testing is expensive; relaxing to **certified distance bounds** bridges the gap.
   - **How we bulletproof our project against this exact reviewer question:** Added Lean 4.36.0 Module 14 (`lean/SublinearOversight/TolerantAudit.lean`, 12 verified declarations) and Experiment 20 (`experiments/20_waingarten_cis6770_tolerant_and_distance_cert_start_30Dec2026/`), proving:
     1. For fixed $\varepsilon_0 \tilde{s}_w > 0$, 1-strike witness acceptance decays exponentially as $q \to \infty$ (`tolerant_one_strike_false_reject_blowup`) and every deterministic 95%/5% fixed-length i.i.d. witness rule faces the exact IT lower bound $q > \frac{3\varepsilon_0(1-\varepsilon_0\tilde{s}_w)}{4(\varepsilon_1-\varepsilon_0)^2\tilde{s}_w}$ (`tolerant_witness_it_lower_bound_95`).
     2. Under the explicit variance-budget and crossover hypotheses (`h_cross`), the 23-block variance-aware tolerant witness construction (`tolerant_witness_unconditional_separation_95`) strictly beats every deterministic 95%/5% fixed-length i.i.d. noisy scalar rule; separately, exact global-minimum single-threshold binomial optimization (Exp 20) gives **`16.26x–18.57x`** fixed-rate (`13.02x–14.87x` wall-adjusted) query savings over the $\alpha=5\%$ reference scalar judge and **`59.87x–172.76x`** over real `P7` scalar judges at $\varepsilon_0 \in \{0.1\%, 0.2\%\}, \varepsilon_1 = 1\%$ (and `1.97x–15.38x` on `6/7` cells with $\varepsilon_0 < \alpha$ even under conservative interval-robust $s_w \in [0.7942, 1.0]$ calibration, flipping to `0.95x` once $\varepsilon_0 = \alpha = 5\%$).
     3. Zero-FP witnesses yield **sensitivity-free Chernoff lower bounds** (`witness_distance_lower_cert_chernoff`) and **FPR-free Chernoff upper bounds** (`witness_distance_upper_cert_chernoff`) on true defect prevalence $\varepsilon$, paired with exact separate one-sided 95% Clopper–Pearson bounds in Exp 20.
2. **Chapter 4.3 & Price, Tian, Xun, & Zhu (2026, `arXiv:2607.19510`) — Stronger Oracle Access Causes Complexity Collapse:**
   - Cited in ICML 2027 Related Work alongside Waingarten (2026). Frames our dual-witness transition ($\alpha > 0$ scalar $\to$ $\alpha_{\mathrm{cert}} = 0$ Lean-checked witness) in the exact vocabulary of 2026 sublinear LLM testing.
3. **Part II (Chapters 5–6: LLM-as-a-Judge Rankings & Equivalences) + Student Projects (Szczepek & Sharma; White & Yao; Phan; Leo Zhang; Meng et al.):**
   - Independently establish that LLM judges exhibit pairwise cycles (`0.2%–5.2%`), order-swap flips (`14%–50%`), equivalence violations, and—crucially—**internal judge consistency does not certify ground-truth accuracy** (e.g., Szczepek & Sharma on semantic entropy; Leo Zhang on constant/vacuously monotone consistency checkers).
   - **Direct link to our Exp 17 receipts:** In Exp 20 Part C, we quantify this exact phenomenon on our frozen `P7` $r=5$ fresh-session data: both Gemini 4 and GPT-6 Astra achieve **91.7% (22/24)** unanimous 5/5 self-consistency on clean items, yet **18.2% (4/22)** of Gemini 4's and **95.5% (21/22)** of GPT-6 Astra's unanimous verdicts are false positives!
4. **Student Project — Ma & Wang (*Testing for Lost-in-the-Middle: Per-Input Property Testing*):**
   - Exact methodological parallel to our **DT $\to$ Lean $\to$ Reality** loop: classic 21-query point quasi-concavity tester falsely rejects jagged real LLM curves, motivating a relaxed binned block-average tester ($B \cdot R$ queries independent of context length).
5. **Student Project — Govind, Mann, & Boyle (*Certified Persona Bias via Sample Splitting + Hoeffding TV Lower Bounds*):**
   - Highlights the exact same **one-sided certification asymmetry** we prove: certifying a violation/gap is cheap ($O(1/\varepsilon)$ or domain-size-independent), whereas certifying cleanliness/fairness requires far more samples in the worst case.

### B. Orthogonal to Formal Specification Coverage $C$ (Do NOT Dilute the ICML 2027 Paper)

- **Part I (Chapters 1–4.1: Entropy estimation, uniformity/identity/equivalence testing of token distributions):** Audits token-level generative distributions rather than formal specification suites.
- **Part III (Chapters 8–12: Monotonicity, juntas, decision trees, Fourier sparse polynomials on $\{0,1\}^n$):** Audits feature-level classifiers/prompts rather than theorem-statement corpora.
- **Student Project — Zhang, Verma, & Bindra (*Entropy Reduction in GRPO: Learning or Distributional Collapse?*):** Highly relevant to Brando's separate RL / GRPO research agenda (`brando90/the-difficulty-confound` / Anarres), but orthogonal to Lean specification coverage $C$.
- **Guest Lecture — Nicolas Rakover (*Verify, then Train: Factoring & Best-of-$n$*):** Adjacent to verification-guided inference scaling, but focused on search/proof generation ($P$) rather than specification coverage ($C$).
